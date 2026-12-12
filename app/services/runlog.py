from __future__ import annotations

import json
import queue
import subprocess
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path
from typing import Callable, Sequence


class PipelineLog:
    def __init__(
        self,
        log_dir: Path,
        on_line: Callable[[str], None] | None = None,
        append: bool = False,
        on_progress: Callable[[int, int, str], None] | None = None,
    ):
        self.log_dir = log_dir
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_path = log_dir / "pipeline.log"
        self.commands_path = log_dir / "commands.json"
        self.errors_path = log_dir / "errors.json"
        self._commands: list[dict] = self._load_list(self.commands_path) if append else []
        self._errors: list[dict] = self._load_list(self.errors_path) if append else []
        self._lock = threading.Lock()
        self._on_line = on_line
        self._on_progress = on_progress
        if not append or not self.log_path.exists():
            self.log_path.write_text("", encoding="utf-8")
        self._flush_json()

    def progress(self, done: int, total: int, device: str) -> None:
        if self._on_progress is not None:
            self._on_progress(done, total, device)

    @staticmethod
    def _load_list(path: Path) -> list[dict]:
        if not path.exists():
            return []
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []
        return value if isinstance(value, list) else []

    def line(self, message: str, level: str = "INFO") -> None:
        timestamp = datetime.now().isoformat(timespec="seconds")
        rendered = f"[{timestamp}] [{level}] {message}"
        with self._lock:
            with self.log_path.open("a", encoding="utf-8") as handle:
                handle.write(rendered + "\n")
        if self._on_line:
            self._on_line(rendered)

    def _flush_json(self) -> None:
        self.commands_path.write_text(json.dumps(self._commands, ensure_ascii=False, indent=2), encoding="utf-8")
        self.errors_path.write_text(json.dumps(self._errors, ensure_ascii=False, indent=2), encoding="utf-8")

    def command(
        self,
        step: str,
        args: Sequence[str | Path],
        cwd: Path | None = None,
        timeout: float | None = None,
        env: dict[str, str] | None = None,
        *,
        stream: bool = False,
        heartbeat_seconds: float = 0,
        cancel_event: threading.Event | None = None,
    ) -> subprocess.CompletedProcess[str]:
        command = [str(item) for item in args]
        self.line(f"执行 {step}：{' '.join(command)}")
        started = datetime.now()
        try:
            if stream:
                result = self._stream_command(
                    step,
                    command,
                    cwd,
                    timeout,
                    env,
                    heartbeat_seconds,
                    cancel_event,
                )
            else:
                result = subprocess.run(
                    command,
                    cwd=str(cwd) if cwd else None,
                    env=env,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=timeout,
                    check=False,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
        except (OSError, subprocess.SubprocessError) as exc:
            self._commands.append(
                {
                    "step": step,
                    "cmd": command,
                    "cwd": str(cwd) if cwd else None,
                    "returncode": None,
                    "error": str(exc),
                }
            )
            self._flush_json()
            raise
        elapsed = (datetime.now() - started).total_seconds()
        self._commands.append(
            {
                "step": step,
                "cmd": command,
                "cwd": str(cwd) if cwd else None,
                "returncode": result.returncode,
                "elapsed_sec": round(elapsed, 3),
                "stdout": result.stdout[-8000:],
                "stderr": result.stderr[-8000:],
            }
        )
        self._flush_json()
        if not stream and result.stdout.strip():
            self.line(result.stdout.strip(), "OUTPUT")
        if not stream and result.stderr.strip():
            self.line(result.stderr.strip(), "OUTPUT")
        return result

    def _stream_command(
        self,
        step: str,
        command: list[str],
        cwd: Path | None,
        timeout: float | None,
        env: dict[str, str] | None,
        heartbeat_seconds: float,
        cancel_event: threading.Event | None,
    ) -> subprocess.CompletedProcess[str]:
        """Run a long child process while exposing progress and supporting shutdown."""

        process = subprocess.Popen(
            command,
            cwd=str(cwd) if cwd else None,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        output_queue: queue.Queue[str | None] = queue.Queue()

        def read_output() -> None:
            assert process.stdout is not None
            try:
                for line in process.stdout:
                    output_queue.put(line.rstrip("\r\n"))
            finally:
                output_queue.put(None)

        reader = threading.Thread(target=read_output, name="midimidi-command-output", daemon=True)
        reader.start()
        started = time.monotonic()
        last_heartbeat = started
        finished_output = False
        lines: list[str] = []
        try:
            while process.poll() is None or not finished_output:
                try:
                    item = output_queue.get(timeout=0.2)
                except queue.Empty:
                    item = ""
                if item is None:
                    finished_output = True
                elif item:
                    lines.append(item)
                    self.line(item, "OUTPUT")

                now = time.monotonic()
                if cancel_event is not None and cancel_event.is_set():
                    process.kill()
                    process.wait(timeout=10)
                    raise RuntimeError(f"{step} 已因程序退出而中止。")
                if timeout is not None and now - started > timeout:
                    process.kill()
                    process.wait(timeout=10)
                    raise subprocess.TimeoutExpired(command, timeout, output="\n".join(lines))
                if heartbeat_seconds > 0 and now - last_heartbeat >= heartbeat_seconds:
                    self.line(f"{step} 仍在运行（已用时 {now - started:.0f} 秒）……")
                    last_heartbeat = now
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=10)
            reader.join(timeout=1)
            if process.stdout is not None:
                process.stdout.close()
        return subprocess.CompletedProcess(command, process.returncode, "\n".join(lines), "")

    def exception(self, user_message: str, exc: BaseException) -> None:
        self._errors.append(
            {
                "time": datetime.now().isoformat(timespec="seconds"),
                "message": user_message,
                "exception": repr(exc),
                "traceback": traceback.format_exc(),
            }
        )
        self._flush_json()
        self.line(user_message, "ERROR")
