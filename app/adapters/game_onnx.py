from __future__ import annotations

import json
import math
import gc
from pathlib import Path
from typing import Any, Mapping

import numpy as np

from app.config import resolve_path
from app.models import NoteEvent, TranscriptionResult, midi_pitch_name
from app.services.runlog import PipelineLog


_MODEL_FILES = (
    "config.json",
    "encoder.onnx",
    "segmenter.onnx",
    "estimator.onnx",
    "bd2dur.onnx",
)


def _model_dir(config: Mapping[str, Any]) -> Path:
    paths = config.get("paths", {})
    path = resolve_path(paths.get("game_onnx_dir") if isinstance(paths, Mapping) else None)
    if not path or not path.is_dir():
        raise RuntimeError("未安装 GAME ONNX 歌声识别模型，请先运行 setup_full.bat。")
    missing = [name for name in _MODEL_FILES if not (path / name).is_file()]
    if missing:
        raise RuntimeError(f"GAME ONNX 模型不完整，缺少：{', '.join(missing)}")
    return path


def game_onnx_available(config: Mapping[str, Any]) -> bool:
    try:
        _model_dir(config)
        return True
    except RuntimeError:
        return False


def _providers(ort: Any) -> list[str]:
    available = set(ort.get_available_providers())
    preferred = [
        "CUDAExecutionProvider",
        "DmlExecutionProvider",
        "CPUExecutionProvider",
    ]
    return [name for name in preferred if name in available] or ["CPUExecutionProvider"]


def _load_audio(path: Path, sample_rate: int) -> np.ndarray:
    import librosa

    waveform, _ = librosa.load(str(path), sr=sample_rate, mono=True)
    waveform = np.asarray(waveform, dtype=np.float32)
    if waveform.size == 0:
        raise RuntimeError("人声音频为空。")
    peak = float(np.max(np.abs(waveform)))
    if not math.isfinite(peak) or peak < 1e-5:
        raise RuntimeError("人声音频几乎无声，无法识别旋律。")
    return waveform


def _slice_on_silence(
    waveform: np.ndarray,
    sample_rate: int,
    threshold_db: float,
    max_seconds: float,
) -> list[tuple[float, np.ndarray]]:
    """Create bounded chunks, preferring quiet cut points and preserving time offsets."""

    max_samples = max(sample_rate * 5, round(max_seconds * sample_rate))
    if waveform.size <= max_samples:
        return [(0.0, waveform)]
    hop = max(1, round(sample_rate * 0.02))
    frame = max(hop, round(sample_rate * 0.08))
    padded = np.pad(waveform, (frame // 2, frame // 2))
    power = np.asarray(padded, dtype=np.float64) ** 2
    cumulative = np.pad(np.cumsum(power), (1, 0))
    starts = np.arange(0, padded.size - frame + 1, hop, dtype=np.int64)
    rms = np.sqrt((cumulative[starts + frame] - cumulative[starts]) / frame + 1e-12)
    quiet = rms <= 10 ** (threshold_db / 20.0)

    chunks: list[tuple[float, np.ndarray]] = []
    start = 0
    search = round(sample_rate * 8.0)
    while waveform.size - start > max_samples:
        ideal = start + max_samples
        left = max(start + round(sample_rate * 10.0), ideal - search)
        right = min(waveform.size, ideal + search)
        left_frame, right_frame = left // hop, min(len(rms), right // hop)
        candidates = np.flatnonzero(quiet[left_frame:right_frame])
        if candidates.size:
            local = candidates[np.argmin(rms[left_frame:right_frame][candidates])]
            cut = (left_frame + int(local)) * hop
        else:
            cut = ideal
        cut = max(start + sample_rate, min(waveform.size, cut))
        chunks.append((start / sample_rate, waveform[start:cut]))
        start = cut
    if start < waveform.size:
        chunks.append((start / sample_rate, waveform[start:]))
    return chunks


def _sessions(model_dir: Path):
    import onnxruntime as ort

    # The separator runs immediately before GAME and PyTorch may still retain a
    # large CUDA cache. Return it to the driver before ONNX Runtime creates its
    # own arena; otherwise an 8 GB card can fail despite having enough total VRAM.
    gc.collect()
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass
    options = ort.SessionOptions()
    options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    options.enable_mem_pattern = False
    # Four sequential graphs need not keep each other's worker pools spinning.
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")
    providers = _providers(ort)
    # GAME's segmenter samples boundaries with RandomUniform. Seed before
    # creating each job's sessions, including retries in the same server.
    ort.set_seed(1234)
    sessions = {
        name: ort.InferenceSession(str(model_dir / f"{name}.onnx"), options, providers=providers)
        for name in ("encoder", "segmenter", "estimator", "bd2dur")
    }
    return sessions, sessions["encoder"].get_providers()


def _is_memory_error(exc: Exception) -> bool:
    text = str(exc).lower()
    return any(
        token in text
        for token in (
            "failed to allocate memory",
            "out of memory",
            "cuda_error_out_of_memory",
            "bfc_arena",
            "allocate raw",
        )
    )


def _quiet_split_index(waveform: np.ndarray, sample_rate: int) -> int:
    midpoint = waveform.size // 2
    radius = min(midpoint - 1, round(sample_rate * 2.0))
    if radius <= 0:
        return midpoint
    hop = max(1, round(sample_rate * 0.02))
    window = max(hop, round(sample_rate * 0.08))
    left = max(window, midpoint - radius)
    right = min(waveform.size - window, midpoint + radius)
    candidates = np.arange(left, right + 1, hop, dtype=np.int64)
    if candidates.size == 0:
        return midpoint
    power = np.asarray(waveform, dtype=np.float64) ** 2
    cumulative = np.pad(np.cumsum(power), (1, 0))
    half = window // 2
    starts = np.maximum(0, candidates - half)
    ends = np.minimum(waveform.size, starts + window)
    energy = (cumulative[ends] - cumulative[starts]) / np.maximum(1, ends - starts)
    return int(candidates[int(np.argmin(energy))])


def _infer_chunk_adaptive(
    waveform: np.ndarray,
    sessions: Mapping[str, Any],
    sample_rate: int,
    language_id: int,
    timestep: float,
    seg_threshold: float,
    seg_radius: int,
    est_threshold: float,
    steps: int,
    minimum_seconds: float,
    log: PipelineLog,
    offset: float = 0.0,
) -> list[tuple[float, float, float]]:
    try:
        return [
            (offset + start, offset + end, pitch)
            for start, end, pitch in _infer_chunk(
                waveform,
                sessions,
                sample_rate,
                language_id,
                timestep,
                seg_threshold,
                seg_radius,
                est_threshold,
                steps,
            )
        ]
    except Exception as exc:
        duration = waveform.size / float(sample_rate)
        if not _is_memory_error(exc) or duration <= max(2.0, minimum_seconds):
            raise
        split = _quiet_split_index(waveform, sample_rate)
        if split <= 0 or split >= waveform.size:
            raise
        log.line(
            f"GAME 显存不足，正在把 {duration:.1f} 秒片段自动拆成更小片段重试。",
            "WARNING",
        )
        try:
            import torch

            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except Exception:
            pass
        left = _infer_chunk_adaptive(
            waveform[:split], sessions, sample_rate, language_id, timestep,
            seg_threshold, seg_radius, est_threshold, steps, minimum_seconds, log, offset,
        )
        right = _infer_chunk_adaptive(
            waveform[split:], sessions, sample_rate, language_id, timestep,
            seg_threshold, seg_radius, est_threshold, steps, minimum_seconds, log,
            offset + split / sample_rate,
        )
        return left + right


def _infer_chunk(
    waveform: np.ndarray,
    sessions: Mapping[str, Any],
    sample_rate: int,
    language_id: int,
    timestep: float,
    seg_threshold: float,
    seg_radius: int,
    est_threshold: float,
    steps: int,
) -> list[tuple[float, float, float]]:
    duration = np.asarray([waveform.size / float(sample_rate)], dtype=np.float32)
    x_seg, x_est, mask_t = sessions["encoder"].run(
        None, {"waveform": waveform[None, :], "duration": duration}
    )
    known = np.zeros_like(mask_t, dtype=np.bool_)
    boundaries = known.copy()
    step_size = 1.0 / max(1, steps)
    for index in range(max(1, steps)):
        boundaries = sessions["segmenter"].run(
            None,
            {
                "x_seg": x_seg,
                "language": np.asarray([language_id], dtype=np.int64),
                "known_boundaries": known,
                "prev_boundaries": boundaries,
                "t": np.asarray([index * step_size], dtype=np.float32),
                "maskT": mask_t,
                "threshold": np.asarray(seg_threshold, dtype=np.float32),
                "radius": np.asarray(seg_radius, dtype=np.int64),
            },
        )[0]
    durations, mask_n = sessions["bd2dur"].run(
        None, {"boundaries": boundaries, "maskT": mask_t}
    )
    presence, scores = sessions["estimator"].run(
        None,
        {
            "x_est": x_est,
            "boundaries": boundaries,
            "maskT": mask_t,
            "maskN": mask_n,
            "threshold": np.asarray(est_threshold, dtype=np.float32),
        },
    )
    notes: list[tuple[float, float, float]] = []
    cursor = 0.0
    length = float(duration[0])
    for note_duration, voiced, pitch, valid in zip(
        durations[0], presence[0], scores[0], mask_n[0]
    ):
        if not valid:
            continue
        start = cursor
        cursor = min(length, cursor + max(0.0, float(note_duration)))
        if voiced and cursor > start and math.isfinite(float(pitch)):
            notes.append((start, cursor, float(pitch)))
    return notes


def transcribe_game_onnx(
    audio_path: Path | str,
    output_dir: Path | str,
    config: Mapping[str, Any],
    log: PipelineLog,
) -> TranscriptionResult:
    from app.adapters.transcription import clean_note_events, _write_note_csv

    model_dir = _model_dir(config)
    model_config = json.loads((model_dir / "config.json").read_text(encoding="utf-8"))
    sample_rate = int(model_config.get("samplerate", 44_100))
    timestep = float(model_config.get("timestep", 0.01))
    languages = model_config.get("languages") or {}
    settings = config.get("transcription", {})
    language = str(settings.get("language", "zh") or "zh").lower()
    language_id = int(languages.get(language, 0))
    waveform = _load_audio(Path(audio_path), sample_rate)
    chunks = _slice_on_silence(
        waveform,
        sample_rate,
        float(settings.get("silence_threshold_db", -40.0)),
        float(settings.get("game_max_segment_seconds", 20.0)),
    )
    sessions, providers = _sessions(model_dir)
    log.line(
        f"使用 GAME ONNX 歌声识别（{model_dir.name}，{providers[0]}，{len(chunks)} 段）。"
    )
    raw: list[NoteEvent] = []
    device = providers[0].removesuffix("ExecutionProvider").upper()
    log.progress(0, len(chunks), device)
    for index, (offset, chunk) in enumerate(chunks, 1):
        log.line(f"GAME 正在识别第 {index}/{len(chunks)} 段……")
        for start, end, pitch in _infer_chunk_adaptive(
            chunk,
            sessions,
            sample_rate,
            language_id,
            timestep,
            float(settings.get("game_boundary_threshold", 0.2)),
            max(1, round(float(settings.get("game_boundary_radius_sec", 0.02)) / timestep)),
            float(settings.get("game_presence_threshold", 0.2)),
            int(settings.get("game_d3pm_steps", 8)),
            float(settings.get("game_min_segment_seconds", 5.0)),
            log,
        ):
            raw.append(
                NoteEvent(
                    0,
                    offset + start,
                    offset + end,
                    pitch,
                    midi_pitch_name(pitch),
                    source="game-onnx",
                )
            )
        log.progress(index, len(chunks), device)
    minimum = float(settings.get("minimum_note_ms", 100))
    notes = clean_note_events(raw, minimum)
    if not notes:
        raise RuntimeError("GAME 没有检测到清晰的演唱旋律。")
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    csv_path = _write_note_csv(destination / "raw_game_onnx.csv", notes)
    log.line(f"GAME ONNX 识别到 {len(notes)} 个有效演唱音符。")
    return TranscriptionResult(notes, "game-onnx", raw_files=[csv_path])
