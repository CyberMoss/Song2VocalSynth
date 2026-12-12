from __future__ import annotations

import json
import logging
import re
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import fields
from datetime import datetime
from pathlib import Path
from typing import Callable

from app.config import output_root
from app.models import JobPaths, JobState


ACTIVE_STATUSES = {"queued", "running", "cancelling"}


class JobCancelled(RuntimeError):
    pass


def _now() -> str:
    return datetime.now().isoformat(timespec="microseconds")


def safe_title(value: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", value).strip(" ._")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned[:48] or "song"


def job_paths(root: Path) -> JobPaths:
    return JobPaths(root, root / "input", root / "stems", root / "analysis", root / "exports", root / "logs")


class JobManager:
    def __init__(self, config: dict, max_workers: int = 1):
        self.config = config
        self.root = output_root(config).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self._jobs: dict[str, JobState] = {}
        self._lock = threading.RLock()
        self._cancel_events: dict[str, threading.Event] = {}
        self._futures: dict[str, Future] = {}
        self.shutdown_event = threading.Event()
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="midimidi-job")
        self._restore()

    def _restore(self) -> None:
        allowed = {item.name for item in fields(JobState)} - {"paths"}
        for path in self.root.glob("*/job.json"):
            if path.parent.resolve().parent != self.root:
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if data.get("id") != path.parent.name:
                    continue
                job = JobState(**{key: value for key, value in data.items() if key in allowed})
                job.paths = job_paths(path.parent)
                # Recover exports if the process stopped between directory renames.
                if not job.paths.exports.exists():
                    backups = sorted(item for item in path.parent.glob(".export-stage-*/previous")
                                     if item.resolve().is_relative_to(path.parent.resolve()))
                    if backups:
                        backups[-1].replace(job.paths.exports)
                if job.status in ACTIVE_STATUSES:
                    has_result = (job.paths.exports / "project.json").is_file()
                    if job.operation == "adjustment" and has_result:
                        job.status, job.stage = "completed", "处理完成"
                        job.progress = 100
                        job.last_operation_error = "上次调整因服务退出中断，已保留可用结果。"
                        project = json.loads((job.paths.exports / "project.json").read_text(encoding="utf-8"))
                        job.summary = project.get("summary", job.summary)
                        job.targets = project.get("targets", job.targets)
                        if project.get("files"):
                            job.files = [item for item in project["files"] if item["name"] != "project.json"]
                            job.files.append({"name": "project.json"})
                    else:
                        job.status, job.stage = "interrupted", "任务已中断"
                        job.error = "服务在处理期间退出，可以重新处理原始歌曲。"
                    job.updated_at = _now()
                    self._persist(job)
                self._jobs[job.id] = job
            except (OSError, ValueError, TypeError, KeyError):
                logging.getLogger(__name__).warning("Skipping unreadable job snapshot: %s", path)

    def create(self, title: str, targets: list[str]) -> JobState:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        clean = safe_title(title)
        job_id = f"{stamp}_{clean}"
        paths = job_paths(self.root / job_id)
        paths.create()
        now = _now()
        job = JobState(id=job_id, title=clean, targets=targets or ["midi"], created_at=now, updated_at=now, paths=paths)
        with self._lock:
            self._jobs[job_id] = job
            self._persist(job)
        return job

    def get(self, job_id: str) -> JobState | None:
        with self._lock:
            return self._jobs.get(job_id)

    def require(self, job_id: str) -> JobState:
        job = self.get(job_id)
        if job is None:
            raise KeyError(job_id)
        return job

    def snapshot(self, job_id: str) -> dict:
        with self._lock:
            return self.require(job_id).to_dict()

    def recent(self, limit: int = 30, *, compact: bool = False) -> list[dict]:
        with self._lock:
            jobs = sorted(self._jobs.values(), key=lambda job: job.updated_at, reverse=True)
            keys = ("id", "title", "status", "stage", "progress", "created_at", "updated_at", "source_name")
            if not compact:
                keys = tuple(f.name for f in fields(JobState) if f.name not in {"paths", "files", "warnings", "options"})
            return [deepcopy({key: getattr(job, key) for key in keys})
                    for job in jobs[:max(1, min(limit, 100))]]

    def has_active_jobs(self) -> bool:
        with self._lock:
            return any(job.status in ACTIVE_STATUSES for job in self._jobs.values())

    def update(self, job_id: str, **values) -> JobState:
        with self._lock:
            job = self.require(job_id)
            if job.status == "cancelling" and values.get("status") == "running":
                values["status"] = "cancelling"
            for name, value in values.items():
                if not hasattr(job, name):
                    raise AttributeError(name)
                setattr(job, name, value)
            job.updated_at = _now()
            self._persist(job)
            return job

    def add_warning(self, job_id: str, warning: str) -> None:
        with self._lock:
            job = self.require(job_id)
            if warning and warning not in job.warnings:
                job.warnings.append(warning)
                job.updated_at = _now()
                self._persist(job)

    def cancel_event(self, job_id: str) -> threading.Event:
        with self._lock:
            return self._cancel_events.setdefault(job_id, threading.Event())

    def checkpoint(self, job_id: str) -> None:
        if self.shutdown_event.is_set() or self.cancel_event(job_id).is_set():
            raise JobCancelled("任务已取消。")

    @contextmanager
    def publication(self, job_id: str):
        with self._lock:
            self.checkpoint(job_id)
            yield

    def submit(self, job_id: str, fn: Callable, *args, preserve_result: bool = False, **kwargs) -> None:
        with self._lock:
            job = self.require(job_id)
            future = self._futures.get(job_id)
            if future is not None and not future.done():
                raise ValueError("任务仍在处理，请稍后再试。")
            if self.shutdown_event.is_set():
                raise ValueError("服务正在关闭，请重新启动后再试。")
            previous = {key: deepcopy(getattr(job, key)) for key in ("summary", "files", "warnings", "targets")}
            event = threading.Event()
            self._cancel_events[job_id] = event
            self.update(job_id, status="queued", stage="等待处理", progress=0, error=None, error_code="", stage_progress={},
                        last_operation_error=None, operation="adjustment" if preserve_result else "conversion",
                        operation_started_at=_now())

            def wrapped() -> None:
                try:
                    self.checkpoint(job_id)
                    self.update(job_id, status="running", stage="正在准备", progress=1)
                    fn(self.require(job_id), *args, **kwargs)
                except Exception as exc:
                    cancelled = event.is_set() or self.shutdown_event.is_set() or isinstance(exc, JobCancelled)
                    if preserve_result:
                        self.update(job_id, **previous, status="completed", stage="处理完成", progress=100,
                                    error=None, last_operation_error="本次调整已取消，保留上次结果。" if cancelled else str(exc),
                                    message="已保留上次成功结果，可以继续调整或下载。")
                    else:
                        self.update(job_id, status="cancelled" if cancelled else "failed",
                                    error_code="" if cancelled else job.error_code,
                                    stage="已取消" if cancelled else "处理失败", error=None if cancelled else str(exc),
                                    message="任务已停止，可以重新处理。" if cancelled else str(exc))

            self._futures[job_id] = self._executor.submit(wrapped)

    def cancel(self, job_id: str) -> None:
        with self._lock:
            job = self.require(job_id)
            if job.status not in ACTIVE_STATUSES:
                raise ValueError("这个任务已结束。")
            self.cancel_event(job_id).set()
            future = self._futures.get(job_id)
            if future is not None and future.cancel():
                if job.operation == "adjustment":
                    self.update(job_id, status="completed", stage="处理完成", progress=100,
                                last_operation_error="本次调整已取消，保留上次结果。")
                else:
                    self.update(job_id, status="cancelled", stage="已取消", message="任务已取消。")
            else:
                self.update(job_id, status="cancelling", stage="正在取消", message="将在当前计算步骤结束后停止。")

    def _persist(self, job: JobState) -> None:
        if job.paths:
            temporary = job.paths.root / "job.json.tmp"
            temporary.write_text(json.dumps(job.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
            temporary.replace(job.paths.root / "job.json")

    def shutdown(self) -> None:
        self.shutdown_event.set()
        with self._lock:
            for event in self._cancel_events.values():
                event.set()
        self._executor.shutdown(wait=False, cancel_futures=False)
