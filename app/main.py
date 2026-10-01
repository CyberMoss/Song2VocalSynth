from __future__ import annotations

import json
import threading
import zipfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StrictBool
from typing import Literal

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
        if job.status not in ACTIVE_STATUSES:
            payload["files"] = pipeline._file_manifest(job)
        log_path = job.paths.logs / "pipeline.log"
        if log_path.exists():
            payload["log_text"] = log_path.read_text(encoding="utf-8", errors="replace")[-20000:]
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
        manager.update(job.id, status="failed", stage="上传失败", error="音频未完整上传，请重新选择文件。")
        raise
    finally:
        await audio.close()
    if size == 0:
        input_path.unlink(missing_ok=True)
        manager.update(job.id, status="failed", stage="上传失败", error="上传的音频文件是空的。")
        raise HTTPException(status_code=422, detail="上传的音频文件是空的。")
    (job.paths.input / "lyrics.txt").write_text(lyrics, encoding="utf-8")
    manager.submit(job.id, pipeline.run, input_path, lyrics, "lyrics.txt", lyric_language)
    return _job_payload(job.id)


@app.get("/api/jobs")
def recent_jobs(limit: int = 30) -> dict[str, Any]:
    return {"jobs": manager.recent(limit)}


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


@app.get("/api/jobs/{job_id}/notes")
def get_notes(job_id: str, offset: int = 0, limit: int = 40, q: str = "") -> dict[str, Any]:
    job = _require_job(job_id)
    assert job.paths
    project_path = job.paths.exports / "project.json"
    if not project_path.is_file():
        raise HTTPException(status_code=409, detail="工程尚未生成。")
    project = json.loads(project_path.read_text(encoding="utf-8"))
    notes = project.get("notes", [])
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


@app.get("/api/jobs/{job_id}/files/{filename:path}")
def get_file(job_id: str, filename: str) -> FileResponse:
    try:
        job = manager.require(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="没有找到这个任务。") from exc
    assert job.paths
    exports = job.paths.exports.resolve()
    candidate = (exports / filename).resolve()
    if candidate.parent != exports or not candidate.is_file():
        raise HTTPException(status_code=404, detail="没有找到这个导出文件。")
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


@app.get("/api/jobs/{job_id}/download")
def download_job(job_id: str) -> FileResponse:
    try:
        job = manager.require(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="没有找到这个任务。") from exc
    assert job.paths
    files = [path for path in job.paths.exports.iterdir() if path.is_file()]
    if not files:
        raise HTTPException(status_code=409, detail="这个任务还没有可下载的文件。")
    archive = job.paths.root / f"{job.title}_导出.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as bundle:
        for path in files:
            bundle.write(path, arcname=path.name)
        for extra in (job.paths.logs / "pipeline.log", job.paths.logs / "errors.json", job.paths.root / "config.snapshot.json"):
            if extra.exists():
                bundle.write(extra, arcname=f"diagnostics/{extra.name}")
    return FileResponse(archive, filename=archive.name, media_type="application/zip")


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
