from __future__ import annotations

import json
import threading
import zipfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StrictBool
from starlette.background import BackgroundTask

from app import __version__
from app.config import ROOT, load_config, public_settings
from app.jobs import ACTIVE_STATUSES, JobManager
from app.local_access import LocalAccessMiddleware
from app.model_setup import ModelSetup
from app.pipeline import VocalMidiPipeline
from app.services.waveform import waveform


WEB_ROOT = ROOT / "app" / "web"
ALLOWED_AUDIO_EXTENSIONS = {".wav", ".mp3", ".flac", ".m4a", ".aac", ".ogg"}
ALLOWED_TARGETS = {
    "midi", "utau", "vocaloid", "synthv", "cevio", "ace", "deepvocal", "voisona", "musicxml", "all"
}
ALLOWED_LYRIC_LANGUAGES = {"auto", "zh", "ja", "en"}
MAX_UPLOAD_BYTES = 2 * 1024 * 1024 * 1024

config = load_config()
manager = JobManager(config)
pipeline = VocalMidiPipeline(config, manager)
model_setup = ModelSetup(config)
runtime_lock = threading.RLock()


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    model_setup.shutdown()
    manager.shutdown()


app = FastAPI(title="Midimidi", version=__version__, lifespan=lifespan)
app.add_middleware(LocalAccessMiddleware)
app.mount("/assets", StaticFiles(directory=WEB_ROOT / "assets"), name="assets")


def _job_payload(job_id: str) -> dict[str, Any]:
    try:
        job = manager.require(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="没有找到这个任务。") from exc
    payload = manager.snapshot(job_id)
    payload["download_url"] = f"/api/jobs/{job.id}/download"
    payload["log_url"] = f"/api/jobs/{job.id}/log"
    if job.paths:
        # Rebuild URLs for restored tasks, including snapshots from older versions.
        if payload["status"] not in ACTIVE_STATUSES:
            try:
                published = {item["name"] for item in payload["files"]}
                payload["files"] = [item for item in pipeline._file_manifest(job) if item["name"] in published]
            except OSError:
                payload["files"] = []
            if payload["status"] == "completed" and not any(f["name"] == "project.json" for f in payload["files"]):
                payload["result_unavailable"] = True
                payload["files"] = []
        log_path = job.paths.logs / "pipeline.log"
        try:
            with log_path.open("rb") as log:
                log.seek(max(0, log.seek(0, 2) - 60000))
                payload["log_text"] = log.read().decode("utf-8", errors="replace")[-20000:]
        except OSError:
            payload["log_text"] = ""
    preview = next((item for item in payload["files"] if item.get("name") == "preview_click.wav"), None)
    if preview:
        payload["preview_url"] = preview["url"]
        payload.setdefault("summary", {})["preview_url"] = preview["url"]
    return payload


def _require_job(job_id: str):
    try:
        return manager.require(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="没有找到这个任务。") from exc


def _parse_targets(value: str) -> list[str]:
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        parsed = [item.strip() for item in value.split(",") if item.strip()]
    if not isinstance(parsed, list):
        raise HTTPException(status_code=422, detail="目标格式参数无效。")
    result = []
    for item in parsed:
        name = str(item).lower()
        if name in ALLOWED_TARGETS and name not in result:
            result.append(name)
    if not result:
        raise HTTPException(status_code=422, detail="请至少选择一种目标格式。")
    return result


@app.get("/")
def index() -> FileResponse:
    return FileResponse(WEB_ROOT / "index.html")


@app.get("/license")
def license_text() -> FileResponse:
    return FileResponse(ROOT / "LICENSE", media_type="text/plain; charset=utf-8")


@app.get("/third-party-notices")
def third_party_notices() -> FileResponse:
    return FileResponse(ROOT / "THIRD_PARTY_NOTICES.md", media_type="text/plain; charset=utf-8")


@app.get("/model-terms")
def model_terms() -> FileResponse:
    return FileResponse(ROOT / "MODEL_TERMS.md", media_type="text/plain; charset=utf-8")


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"ok": True, "application": "midimidi", "version": __version__, **settings()}


@app.get("/api/settings")
def settings() -> dict[str, Any]:
    result = public_settings(config)
    result["restart_required"] = bool(model_setup.snapshot().get("restart_required"))
    if result["restart_required"]:
        result["product_ready"] = False
    return result


class SetupRequest(BaseModel):
    accept_game_license: StrictBool = False
    device: Literal["auto", "cpu", "cuda"] = "auto"


@app.get("/api/model-setup")
def model_setup_status() -> dict[str, Any]:
    return model_setup.snapshot()


@app.post("/api/model-setup", status_code=202)
def prepare_models(request: SetupRequest) -> dict[str, Any]:
    with runtime_lock:
        if manager.has_active_jobs():
            raise HTTPException(status_code=409, detail="请等当前歌曲处理完成后再准备模型。")
        try:
            return model_setup.start(request.accept_game_license, request.device)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/api/model-setup/cancel", status_code=202)
def cancel_model_setup() -> dict[str, Any]:
    return model_setup.cancel()


@app.post("/api/jobs", status_code=202)
async def create_job(
    audio: UploadFile = File(...),
    lyrics: str = Form(""),
    targets: str = Form('["midi"]'),
    lyric_language: str = Form("auto"),
    quantize_grid: str = Form("1/16"),
) -> dict[str, Any]:
    filename = Path(audio.filename or "song").name
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_AUDIO_EXTENSIONS:
        raise HTTPException(status_code=415, detail="不支持这种音频格式。请使用 MP3、WAV、FLAC、M4A、AAC 或 OGG。")
    selected_targets = _parse_targets(targets)
    lyric_language = lyric_language.lower().strip()
    if lyric_language not in ALLOWED_LYRIC_LANGUAGES:
        raise HTTPException(status_code=422, detail="歌词语言参数无效。")
    if quantize_grid not in {"none", "1/8", "1/16", "1/32"}:
        raise HTTPException(status_code=422, detail="量化设置无效。")
    with runtime_lock:
        if model_setup.snapshot()["status"] in {"running", "cancelling"}:
            raise HTTPException(status_code=409, detail="模型正在准备，请完成后再提交歌曲。")
        if not settings().get("product_ready", False):
            raise HTTPException(
                status_code=503,
                detail="AI 模型尚未完整安装或校验。请在首页点击“下载并准备”，完成后即可处理歌曲。",
            )
        job = manager.create(Path(filename).stem, selected_targets)
        manager.update(job.id, source_name=filename, options={"lyric_language": lyric_language, "quantize_grid": quantize_grid})
    assert job.paths
    input_path = job.paths.input / f"original{suffix}"
    size = 0
    try:
        with input_path.open("wb") as handle:
            while chunk := await audio.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise HTTPException(status_code=413, detail="音频文件超过 2 GB，暂时无法处理。")
                handle.write(chunk)
    except Exception:
        input_path.unlink(missing_ok=True)
        manager.update(job.id, status="failed", stage="上传失败", error_code="audio", error="音频未完整上传，请重新选择文件。")
        raise
    finally:
        await audio.close()
    if size == 0:
        input_path.unlink(missing_ok=True)
        manager.update(job.id, status="failed", stage="上传失败", error_code="audio", error="上传的音频文件是空的。")
        raise HTTPException(status_code=422, detail="上传的音频文件是空的。")
    (job.paths.input / "lyrics.txt").write_text(lyrics, encoding="utf-8")
    manager.submit(job.id, pipeline.run, input_path, lyrics, "lyrics.txt", lyric_language)
    return _job_payload(job.id)


@app.get("/api/jobs")
def recent_jobs(limit: int = 30, compact: bool = False) -> dict[str, Any]:
    return {"jobs": manager.recent(limit, compact=compact)}


@app.post("/api/jobs/{job_id}/cancel", status_code=202)
def cancel_job(job_id: str) -> dict[str, Any]:
    _require_job(job_id)
    try:
        manager.cancel(job_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return _job_payload(job_id)


@app.post("/api/jobs/{job_id}/retry", status_code=202)
def retry_job(job_id: str) -> dict[str, Any]:
    with runtime_lock:
        if model_setup.snapshot()["status"] in {"running", "cancelling"}:
            raise HTTPException(status_code=409, detail="模型正在准备，请完成后再重试歌曲。")
        job = _require_job(job_id)
        if job.status not in {"failed", "cancelled", "interrupted"}:
            raise HTTPException(status_code=409, detail="只有失败、取消或中断的任务可以重试。")
        if not settings().get("product_ready"):
            raise HTTPException(status_code=503, detail="模型尚未就绪，请在首页点击“下载并准备”。")
        assert job.paths
        source = next(job.paths.input.glob("original.*"), None)
        if not source or not source.stat().st_size:
            raise HTTPException(status_code=409, detail="原始歌曲不可用，请新建任务并重新上传。")
        lyrics_path = job.paths.input / "lyrics.txt"
        lyrics = lyrics_path.read_text(encoding="utf-8") if lyrics_path.exists() else ""
        try:
            manager.submit(job.id, pipeline.run, source, lyrics, "lyrics.txt", job.options.get("lyric_language", "auto"))
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return _job_payload(job.id)


@app.get("/api/jobs/{job_id}/waveform")
def get_waveform(job_id: str) -> dict[str, Any]:
    job = _require_job(job_id)
    assert job.paths
    source = job.paths.stems / "vocals.wav"
    if not source.is_file():
        raise HTTPException(status_code=409, detail="人声尚未生成。")
    return waveform(source)


@app.get("/api/jobs/{job_id}/input-settings")
def input_settings(job_id: str) -> dict[str, Any]:
    job = _require_job(job_id)
    assert job.paths
    try:
        lyrics = (job.paths.input / "lyrics.txt").read_text(encoding="utf-8")
    except FileNotFoundError:
        lyrics = ""
    except OSError as exc:
        raise HTTPException(status_code=409, detail="原歌词文件暂时不可用。") from exc
    return {"lyrics": lyrics, "targets": job.targets, "options": job.options}


@app.get("/api/jobs/{job_id}/notes")
def get_notes(job_id: str, offset: int = 0, limit: int = 40, q: str = "", compact: bool = False) -> dict[str, Any]:
    job = _require_job(job_id)
    assert job.paths
    project_path = job.paths.exports / "project.json"
    try:
        project = json.loads(project_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=409, detail="工程文件暂时不可读，请检查文件或稍后重试。") from exc
    notes = project.get("notes", [])
    if compact:
        # Cache one small index client-side for paging and draft-aware search.
        fields = ("id", "start_sec", "end_sec", "pitch_midi", "pitch_name", "lyric")
        return {"notes": [{key: note.get(key) for key in fields} for note in notes],
                "unmatched_tokens": project.get("lyrics", {}).get("unmatched_tokens", [])}
    if q:
        notes = [note for note in notes if q.casefold() in str(note.get("lyric", "")).casefold()]
    offset, limit = max(0, offset), max(1, min(100, limit))
    return {"notes": notes[offset:offset + limit], "total": len(notes), "offset": offset,
            "unmatched_tokens": project.get("lyrics", {}).get("unmatched_tokens", [])}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str) -> dict[str, Any]:
    return _job_payload(job_id)


@app.get("/api/jobs/{job_id}/files")
def list_files(job_id: str) -> dict[str, Any]:
    payload = _job_payload(job_id)
    return {"files": payload["files"]}


def _check_revision(job, revision: str | None) -> None:
    if job.status in ACTIVE_STATUSES or (revision and revision != job.summary.get("export_revision")):
        raise HTTPException(status_code=409, detail="工程已更新或正在处理，请刷新后重试。")


@app.get("/api/jobs/{job_id}/files/{filename:path}")
def get_file(job_id: str, filename: str, revision: str | None = None) -> FileResponse:
    job = _require_job(job_id)
    _check_revision(job, revision)
    assert job.paths
    try:
        exports = job.paths.exports.resolve()
        candidate = exports / filename
        if (candidate.is_symlink() or candidate.resolve().parent != exports or not candidate.is_file()
                or filename not in {item["name"] for item in job.files}):
            raise HTTPException(status_code=404, detail="没有找到这个导出文件。")
    except OSError as exc:
        raise HTTPException(status_code=409, detail="无法读取导出目录，请检查文件权限。") from exc
    return FileResponse(candidate, filename=candidate.name)


@app.get("/api/jobs/{job_id}/log")
def get_log(job_id: str) -> PlainTextResponse:
    try:
        job = manager.require(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="没有找到这个任务。") from exc
    assert job.paths
    path = job.paths.logs / "pipeline.log"
    text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else "任务尚未写入日志。"
    return PlainTextResponse(text, media_type="text/plain; charset=utf-8")


@app.get("/api/jobs/{job_id}/diagnostics")
def diagnostics(job_id: str) -> JSONResponse:
    """Allow-list technical values. Raw logs and settings can contain user paths."""
    job = manager.snapshot(_require_job(job_id).id)
    summary = job["summary"]
    payload = {"version": __version__, "status": job["status"], "progress": job["progress"],
               "error_code": job["error_code"], "stage_progress": job["stage_progress"],
               "targets": job["targets"], "warnings": len(job["warnings"]),
               "summary": {key: summary.get(key) for key in ("note_count", "lyric_token_count",
                           "unmatched_lyric_count", "separation_backend", "transcription_backend",
                           "lyric_alignment_backend", "quantize_grid")}}
    return JSONResponse(payload, headers={"Content-Disposition": 'attachment; filename="midimidi-diagnostics.json"'})


@app.get("/api/jobs/{job_id}/download")
def download_job(job_id: str, revision: str | None = None) -> FileResponse:
    job = _require_job(job_id)
    _check_revision(job, revision)
    assert job.paths
    revision = job.summary.get("export_revision")
    archive = job.paths.root / f".download-{uuid4().hex}.zip"
    try:
        published = {item["name"] for item in job.files}
        files = [path for path in job.paths.exports.iterdir()
                 if path.name in published and not path.is_symlink() and path.is_file()]
        if not files or not any(path.name == "project.json" for path in files):
            raise HTTPException(status_code=409, detail="这个任务还没有可下载的文件。")
        with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as bundle:
            for path in files:
                method = zipfile.ZIP_STORED if path.suffix.lower() == ".wav" else zipfile.ZIP_DEFLATED
                bundle.write(path, arcname=path.name, compress_type=method)
        _check_revision(job, revision)
        return FileResponse(archive, filename=f"{job.title}_导出.zip", media_type="application/zip",
                            background=BackgroundTask(archive.unlink, missing_ok=True))
    except Exception as exc:
        archive.unlink(missing_ok=True)
        if isinstance(exc, OSError):
            raise HTTPException(status_code=409, detail="无法打包结果，请检查磁盘空间和目录权限。") from exc
        raise


@app.post("/api/jobs/{job_id}/beat-adjustment", status_code=202)
def adjust_beat(job_id: str, request: dict[str, Any]) -> dict[str, Any]:
    with runtime_lock:
        if model_setup.snapshot()["status"] in {"running", "cancelling"}:
            raise HTTPException(status_code=409, detail="模型正在准备，请完成后再修改歌曲。")
        try:
            job = manager.require(job_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="没有找到这个任务。") from exc
        if job.status != "completed":
            raise HTTPException(status_code=409, detail="任务完成后才能调整节拍。")
        _check_revision(job, request.get("revision"))
        if request.get("action") == "targets":
            # Add formats without removing any of the user's existing exports.
            added = _parse_targets(json.dumps(request.get("targets")))
            request["targets"] = list(dict.fromkeys([*job.targets, *added]))
        try:
            pipeline.validate_adjustment(job, request)
        except (ValueError, TypeError, KeyError, OverflowError) as exc:
            raise HTTPException(status_code=422, detail=str(exc) or "调整参数无效。") from exc
        except OSError as exc:
            raise HTTPException(status_code=409, detail="工程文件暂时不可用。") from exc
        try:
            manager.submit(job.id, pipeline.adjust, request, preserve_result=True)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return _job_payload(job.id)
