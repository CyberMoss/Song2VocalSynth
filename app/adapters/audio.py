from __future__ import annotations

import importlib
import logging
import math
import os
import shutil
import statistics
import sys
import wave
from array import array
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from app.config import ROOT, find_executable, resolve_path
from app.jobs import JobCancelled
from app.models import BeatAnalysisResult, BeatCandidate, SeparationResult
from app.services.runlog import PipelineLog


_DSP_WARNING = (
    "未找到可离线使用的人声分离模型，已启用中置声道 DSP 降级。"
    "该结果只适合应急使用：中置鼓、贝斯等也可能进入人声，混响人声也可能留在伴奏中。"
)


def _paths_config(config: Mapping[str, Any] | None) -> Mapping[str, Any]:
    if not config:
        return {}
    paths = config.get("paths", {})
    return paths if isinstance(paths, Mapping) else {}


def _section(config: Mapping[str, Any] | None, name: str) -> Mapping[str, Any]:
    if not config:
        return {}
    value = config.get(name, {})
    return value if isinstance(value, Mapping) else {}


def discover_ffmpeg(config: Mapping[str, Any] | str | os.PathLike[str] | None = None) -> str | None:
    """Find FFmpeg without importing any optional dependency at module import time."""

    configured = ""
    if isinstance(config, Mapping):
        configured = str(_paths_config(config).get("ffmpeg", "") or "")
    elif config:
        configured = os.fspath(config)

    found = find_executable(configured, ("ffmpeg", "ffmpeg.exe"))
    if found:
        return found

    # imageio-ffmpeg wheels include a local binary. Import lazily because this
    # package is optional, and never try to install/download it from a job.
    try:
        imageio_ffmpeg = importlib.import_module("imageio_ffmpeg")
        candidate = Path(imageio_ffmpeg.get_ffmpeg_exe())
        if candidate.is_file():
            return str(candidate)
    except Exception:
        pass
    return None


find_ffmpeg = discover_ffmpeg


def _prepare_separator_ffmpeg(config: Mapping[str, Any]) -> None:
    """Expose the bundled imageio FFmpeg under the conventional ffmpeg.exe name."""

    source_text = discover_ffmpeg(config)
    if not source_text:
        raise RuntimeError("没有找到 FFmpeg，无法运行人声分离。")
    source = Path(source_text)
    tool_dir = ROOT / "tools" / "ffmpeg"
    target = tool_dir / "ffmpeg.exe"
    if not target.is_file() or target.stat().st_size != source.stat().st_size:
        tool_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    current = os.environ.get("PATH", "")
    if str(tool_dir).lower() not in current.lower().split(os.pathsep):
        os.environ["PATH"] = str(tool_dir) + os.pathsep + current


def normalize_audio(
    input_path: Path | str,
    output_path: Path | str,
    config: Mapping[str, Any],
    log: PipelineLog,
) -> Path:
    """Decode an input song to deterministic PCM16 WAV using FFmpeg."""

    source = Path(input_path)
    destination = Path(output_path)
    if not source.is_file():
        raise FileNotFoundError(f"找不到输入音频：{source}")
    ffmpeg = discover_ffmpeg(config)
    if not ffmpeg:
        raise RuntimeError("没有找到 FFmpeg。请运行安装准备，或在设置中指定 ffmpeg.exe。")

    audio_config = _section(config, "audio")
    sample_rate = max(8_000, int(audio_config.get("sample_rate", 44_100)))
    channels = max(1, min(2, int(audio_config.get("channels", 2))))
    destination.parent.mkdir(parents=True, exist_ok=True)
    result = log.command(
        "音频标准化",
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            source,
            "-map_metadata",
            "-1",
            "-vn",
            "-ac",
            str(channels),
            "-ar",
            str(sample_rate),
            "-c:a",
            "pcm_s16le",
            destination,
        ],
    )
    if result.returncode != 0 or not destination.is_file() or destination.stat().st_size <= 44:
        raise RuntimeError(
            "FFmpeg 无法读取或转换该音频。请确认文件未损坏，并查看任务日志中的 FFmpeg 输出。"
        )
    log.line(f"标准化音频已生成：{destination}")
    return destination


def _cached_separation_model(config: Mapping[str, Any]) -> tuple[Path | None, str]:
    paths = _paths_config(config)
    separation = _section(config, "separation")
    model_name = str(separation.get("model_filename", "") or "").strip()
    model_dir = resolve_path(paths.get("separation_model_dir"))
    if not model_name or not model_dir:
        return None, model_name
    model_path = model_dir / model_name
    require_manifest = not bool(separation.get("allow_unverified_model", False))
    if require_manifest and not (model_dir / "model_manifest.json").is_file():
        return None, model_name
    if model_path.is_file():
        return model_path, model_name
    nested = next(model_dir.rglob(model_name), None) if model_dir.is_dir() else None
    return (nested if nested and nested.is_file() else None), model_name


def _find_stems(output_dir: Path, candidates: Sequence[Path | str] = ()) -> tuple[Path | None, Path | None]:
    files: list[Path] = []
    for item in candidates:
        candidate = Path(item)
        if not candidate.is_absolute():
            candidate = output_dir / candidate
        if candidate.is_file():
            files.append(candidate)
    for pattern in ("*.wav", "*.flac", "*.WAV", "*.FLAC"):
        files.extend(path for path in output_dir.glob(pattern) if path not in files)

    vocals: Path | None = None
    instrumental: Path | None = None
    for path in files:
        name = path.stem.lower()
        if instrumental is None and any(
            token in name for token in ("instrumental", "no_vocal", "no-vocal", "karaoke", "(inst", "_inst")
        ):
            instrumental = path
            continue
        if vocals is None and any(token in name for token in ("vocals", "vocal", "voice")):
            vocals = path
    return vocals, instrumental


def _copy_canonical_stems(vocals: Path, instrumental: Path, output_dir: Path) -> tuple[Path, Path]:
    target_vocals = output_dir / "vocals.wav"
    target_instrumental = output_dir / "instrumental.wav"
    if vocals.resolve() != target_vocals.resolve():
        shutil.copy2(vocals, target_vocals)
    if instrumental.resolve() != target_instrumental.resolve():
        shutil.copy2(instrumental, target_instrumental)
    return target_vocals, target_instrumental


def _validate_separated_stems(source: Path, vocals: Path, instrumental: Path) -> None:
    """Reject missing, silent, truncated, or obviously invalid separator output."""

    for label, path in (("人声", vocals), ("伴奏", instrumental)):
        if not path.is_file() or path.stat().st_size <= 44:
            raise RuntimeError(f"人声分离没有生成有效的{label}文件。")
        if _pcm16_rms(path) < 0.5:
            raise RuntimeError(f"人声分离生成的{label}文件几乎无声。")
    source_duration = _wav_duration(source)
    if source_duration > 1:
        for label, path in (("人声", vocals), ("伴奏", instrumental)):
            duration = _wav_duration(path)
            if duration <= 0 or abs(duration - source_duration) > max(1.0, source_duration * 0.01):
                raise RuntimeError(f"人声分离生成的{label}文件时长异常。")


def _track_separation(separator: Any, source: Path, log: PipelineLog):
    """Observe forward passes on this RoFormer instance, leaving other jobs untouched."""
    instance = getattr(separator, "model_instance", None)
    device = str(separator.torch_device).split(":")[0].upper()
    if not getattr(instance, "is_roformer", False):
        log.progress(0, 0, device)
        return None
    # audio-separator 0.44.3 uses MDXC overlap as a stride in seconds and
    # switches to the user segment size for files shorter than ten seconds.
    with wave.open(str(source), "rb") as reader:
        frames, rate = reader.getnframes(), reader.getframerate()
    data = instance.model_data_cfgdict
    short = frames < rate * 10 or instance.override_model_segment_size
    size = instance.segment_size if short else data.inference.dim_t
    chunk = int(getattr(data.model, "stft_hop_length", None) or data.audio.hop_length) * (int(size) - 1)
    stride = int(instance.overlap * data.audio.sample_rate)
    step = min(chunk, stride) if stride > 0 else chunk
    total = math.ceil(frames / max(1, step))
    done = 0
    log.progress(done, total, device)

    def completed(_module, _inputs, _output):
        nonlocal done
        done += 1
        log.progress(done, total, device)

    return instance.model_run.register_forward_hook(completed)


def _separate_with_api(
    input_wav: Path,
    output_dir: Path,
    model_dir: Path,
    model_name: str,
    log: PipelineLog,
) -> tuple[Path, Path]:
    _prepare_separator_ffmpeg({})
    module = importlib.import_module("audio_separator.separator")
    from app.adapters.local_separator import local_separator_class
    separator_class = local_separator_class(getattr(module, "Separator"))
    log.line(f"使用 audio-separator Python API：{model_name}")
    separator = separator_class(
        model_file_dir=str(model_dir),
        output_dir=str(output_dir),
        output_format="WAV",
        use_autocast=False,
        log_level=logging.WARNING,
    )
    # CPU BF16 emulation can be drastically slower than native float32.
    separator.use_autocast = separator.torch_device.type == "cuda"
    separator.load_model(model_filename=model_name)
    handle = _track_separation(separator, input_wav, log)
    try:
        produced = separator.separate(
            str(input_wav),
            {"Vocals": "vocals", "Instrumental": "instrumental", "Other": "instrumental"},
        )
    finally:
        if handle is not None:
            handle.remove()
    vocals, instrumental = _find_stems(output_dir, produced or ())
    if not vocals or not instrumental:
        raise RuntimeError("audio-separator 已结束，但没有同时找到人声和伴奏输出。")
    vocals, instrumental = _copy_canonical_stems(vocals, instrumental, output_dir)
    _validate_separated_stems(input_wav, vocals, instrumental)
    return vocals, instrumental



def _clip_pcm16(value: int | float) -> int:
    return max(-32_768, min(32_767, int(round(value))))


def _pcm16_rms(path: Path) -> float:
    sum_squares = 0
    count = 0
    try:
        with wave.open(str(path), "rb") as reader:
            if reader.getsampwidth() != 2:
                return 0.0
            while frames := reader.readframes(65536):
                samples = np.frombuffer(frames, dtype="<i2")
                sum_squares += int(np.square(samples, dtype=np.int64).sum())
                count += len(samples)
    except (OSError, wave.Error):
        return 0.0
    return math.sqrt(sum_squares / max(1, count))


def _dsp_center_channel(input_wav: Path, output_dir: Path) -> tuple[Path, Path]:
    vocals_path = output_dir / "vocals.wav"
    instrumental_path = output_dir / "instrumental.wav"
    with wave.open(str(input_wav), "rb") as reader:
        channels = reader.getnchannels()
        sample_width = reader.getsampwidth()
        sample_rate = reader.getframerate()
        if sample_width != 2 or channels not in (1, 2):
            raise RuntimeError("DSP 降级只支持标准化后的单/双声道 16-bit PCM WAV。")

        with wave.open(str(vocals_path), "wb") as vocals_writer, wave.open(
            str(instrumental_path), "wb"
        ) as instrumental_writer:
            for writer in (vocals_writer, instrumental_writer):
                writer.setnchannels(channels)
                writer.setsampwidth(sample_width)
                writer.setframerate(sample_rate)

            while frames := reader.readframes(65_536):
                samples = array("h")
                samples.frombytes(frames)
                if sys.byteorder != "little":
                    samples.byteswap()
                vocal_samples = array("h")
                instrumental_samples = array("h")
                if channels == 1:
                    vocal_samples.extend(samples)
                    instrumental_samples.extend([0] * len(samples))
                else:
                    for index in range(0, len(samples) - 1, 2):
                        left, right = samples[index], samples[index + 1]
                        center = _clip_pcm16((left + right) / 2)
                        vocal_samples.extend((center, center))
                        instrumental_samples.extend(
                            (_clip_pcm16(left - center), _clip_pcm16(right - center))
                        )
                if sys.byteorder != "little":
                    vocal_samples.byteswap()
                    instrumental_samples.byteswap()
                vocals_writer.writeframesraw(vocal_samples.tobytes())
                instrumental_writer.writeframesraw(instrumental_samples.tobytes())
    return vocals_path, instrumental_path


def separate_audio(
    input_wav: Path | str,
    output_dir: Path | str,
    config: Mapping[str, Any],
    log: PipelineLog,
) -> SeparationResult:
    """Separate vocals/instrumental without ever downloading a model from a job."""

    source = Path(input_wav)
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    if not source.is_file():
        raise FileNotFoundError(f"找不到待分离音频：{source}")

    separation = _section(config, "separation")
    backend = str(separation.get("backend", "auto") or "auto").lower()
    allow_dsp = bool(separation.get("dsp_fallback", False)) or backend in {
        "dsp", "center", "center-channel"
    }
    model_path, model_name = _cached_separation_model(config)
    warnings: list[str] = []

    if backend not in {"dsp", "center", "center-channel"}:
        if model_path:
            # The exact model file is checked before importing/calling the
            # separator. This guard is what prevents its normal auto-download.
            api_error: Exception | None = None
            try:
                vocals, instrumental = _separate_with_api(
                    source, destination, model_path.parent, model_name, log
                )
                return SeparationResult(
                    vocals_path=vocals,
                    instrumental_path=instrumental,
                    backend="audio-separator-api",
                    model_name=model_name,
                )
            except JobCancelled:
                raise
            except Exception as exc:
                api_error = exc
                log.line(f"audio-separator Python API 不可用：{exc}", "WARNING")

            # The stock CLI can consult online catalogs and bypass our pinned
            # file validation. A failed verified load must never use that path.
            warnings.append(f"audio-separator 失败：{api_error}")
        else:
            text = f"本地没有缓存分离模型 {model_name or '(未配置)'}；任务不会自动下载模型。"
            log.line(text, "WARNING")
            warnings.append(text)

    if not allow_dsp:
        raise RuntimeError(
            "高质量人声分离不可用。请在首页重新准备模型后重试；"
            "为避免导出错误音符，正式模式不会使用中置声道冒充人声分离。"
        )

    log.line(_DSP_WARNING, "WARNING")
    warnings.append(_DSP_WARNING)
    vocals, instrumental = _dsp_center_channel(source, destination)
    source_rms = _pcm16_rms(source)
    if source_rms > 1.0 and _pcm16_rms(instrumental) < max(0.5, source_rms * 0.0001):
        shutil.copy2(source, instrumental)
        mono_warning = (
            "输入几乎没有左右声道差异，无法通过中置消除得到伴奏；"
            "instrumental.wav 暂时保留原曲。请安装高质量分离模型后重新处理。"
        )
        warnings.append(mono_warning)
        log.line(mono_warning, "WARNING")
    return SeparationResult(
        vocals_path=vocals,
        instrumental_path=instrumental,
        backend="dsp-center-channel",
        model_name="mid-side",
        warnings=warnings,
    )


separate_sources = separate_audio


def _wav_duration(path: Path) -> float:
    try:
        with wave.open(str(path), "rb") as reader:
            return reader.getnframes() / max(1, reader.getframerate())
    except (OSError, wave.Error):
        return 0.0


def _regular_grid(bpm: float, duration: float, first: float = 0.0) -> list[float]:
    interval = 60.0 / max(1e-6, bpm)
    count = max(1, int(math.ceil(max(0.0, duration - first) / interval)) + 1)
    return [first + index * interval for index in range(count) if first + index * interval <= duration + 1e-6]


def _beat_candidates(
    bpm: float,
    beat_times: Sequence[float],
    duration: float,
    confidence: float,
    source: str,
) -> list[BeatCandidate]:
    bpm = max(20.0, min(360.0, float(bpm)))
    base = sorted(float(value) for value in beat_times if 0.0 <= float(value) <= duration)
    if not base:
        base = _regular_grid(bpm, duration)
    first = base[0] if base else 0.0
    half = base[::2]
    if len(half) < 2:
        half = _regular_grid(max(20.0, bpm / 2), duration, first)
    doubled: list[float] = []
    for left, right in zip(base, base[1:]):
        doubled.extend((left, (left + right) / 2))
    if base:
        doubled.append(base[-1])
    if len(doubled) < 2:
        doubled = _regular_grid(min(360.0, bpm * 2), duration, first)

    specs = (
        (bpm, base, "原速", confidence),
        (max(20.0, bpm / 2), half, "半速", max(0.0, confidence - 0.04)),
        (min(360.0, bpm * 2), doubled, "倍速", max(0.0, confidence - 0.06)),
    )
    return [
        BeatCandidate(
            bpm=round(candidate_bpm, 4),
            beat_times=[round(value, 6) for value in times],
            first_beat_sec=round(times[0] if times else first, 6),
            downbeat_sec=round(times[0] if times else first, 6),
            confidence=round(candidate_confidence, 4),
            source=source,
            label=label,
        )
        for candidate_bpm, times, label, candidate_confidence in specs
    ]


def analyze_beats(
    audio_paths: Path | str | Sequence[Path | str],
    config: Mapping[str, Any] | None = None,
    log: PipelineLog | None = None,
) -> BeatAnalysisResult:
    """Use librosa when available and always return original/half/double candidates."""

    if isinstance(audio_paths, (str, os.PathLike)):
        paths = [Path(audio_paths)]
    else:
        paths = [Path(path) for path in audio_paths]
    paths = [path for path in paths if path.is_file()]
    if not paths:
        raise FileNotFoundError("没有可用于节拍分析的音频文件。")

    warnings: list[str] = []
    for path in paths:
        try:
            librosa = importlib.import_module("librosa")
            y, sample_rate = librosa.load(str(path), sr=None, mono=True)
            tempo, times = librosa.beat.beat_track(y=y, sr=sample_rate, units="time")
            try:
                bpm = float(tempo.item())
            except AttributeError:
                try:
                    bpm = float(tempo[0])
                except (TypeError, IndexError):
                    bpm = float(tempo)
            beat_times = [float(value) for value in times]
            duration = float(librosa.get_duration(y=y, sr=sample_rate))
            intervals = [right - left for left, right in zip(beat_times, beat_times[1:]) if right > left]
            if len(intervals) > 1 and statistics.mean(intervals) > 0:
                variation = statistics.pstdev(intervals) / statistics.mean(intervals)
                confidence = max(0.15, min(0.98, 1.0 / (1.0 + variation * 8.0)))
            else:
                confidence = 0.35
            if not math.isfinite(bpm) or bpm <= 0:
                raise ValueError("librosa 没有返回有效 BPM")
            candidates = _beat_candidates(bpm, beat_times, duration, confidence, f"librosa:{path.name}")
            if log:
                log.line(f"节拍分析完成：{candidates[0].bpm:.2f} BPM（{path.name}）")
            return BeatAnalysisResult(0, candidates, duration_sec=duration, warnings=warnings)
        except Exception as exc:
            warning = f"无法用 librosa 分析 {path.name}：{exc}"
            warnings.append(warning)
            if log:
                log.line(warning, "WARNING")

    duration = _wav_duration(paths[0])
    warning = "节拍分析已降级为 120 BPM 均匀网格；请在预览中确认节拍。"
    warnings.append(warning)
    if log:
        log.line(warning, "WARNING")
    candidates = _beat_candidates(120.0, _regular_grid(120.0, duration), duration, 0.05, "fallback")
    return BeatAnalysisResult(0, candidates, duration_sec=duration, warnings=warnings)


def generate_preview_click(
    audio_path: Path | str,
    output_path: Path | str,
    beat: BeatCandidate,
    config: Mapping[str, Any] | None = None,
    log: PipelineLog | None = None,
    start_sec: float = 0.0,
) -> Path:
    """Render a short PCM16 WAV preview with audible beat/downbeat clicks."""

    source = Path(audio_path)
    destination = Path(output_path)
    preview_seconds = float(_section(config, "beat").get("preview_seconds", 18))
    preview_seconds = max(1.0, min(60.0, preview_seconds))
    destination.parent.mkdir(parents=True, exist_ok=True)

    try:
        with wave.open(str(source), "rb") as reader:
            channels = reader.getnchannels()
            sample_width = reader.getsampwidth()
            sample_rate = reader.getframerate()
            total_frames = reader.getnframes()
            if sample_width != 2 or channels not in (1, 2):
                raise RuntimeError("预览音频必须是单/双声道 16-bit PCM WAV。")
            start_frame = min(max(0, round(start_sec * sample_rate)), total_frames)
            reader.setpos(start_frame)
            frames = reader.readframes(min(round(preview_seconds * sample_rate), total_frames - start_frame))
    except (OSError, wave.Error) as exc:
        raise RuntimeError(f"无法读取节拍预览源音频：{source}（{exc}）") from exc

    # Preserve the original round-to-even mix. Work in blocks to bound the
    # temporary float buffer even for a 60-second stereo preview.
    samples = np.frombuffer(frames, dtype="<i2").copy().reshape(-1, channels)
    for offset in range(0, len(samples), 65536):
        block = samples[offset:offset + 65536]
        block[:] = np.rint(block * 0.55)

    segment_start = start_frame / sample_rate
    segment_end = segment_start + len(samples) / sample_rate
    # Use the exact constant-tempo grid used by apply_timing/export_midi.
    # Detector beat_times are observations, not the exported tempo map.
    interval = 60.0 / beat.bpm
    first_index = math.ceil((segment_start - beat.first_beat_sec) / interval - 1e-9)
    last_index = math.ceil((segment_end - beat.first_beat_sec) / interval - 1e-9)
    indexed_beats = [(index, beat.first_beat_sec + index * interval) for index in range(first_index, last_index)]
    beats_per_bar = max(1, int(beat.time_signature.split("/")[0]))

    click_frames = max(1, round(0.035 * sample_rate))
    offsets = np.arange(click_frames, dtype=np.float64)
    envelope = 1.0 - offsets / click_frames
    clicks = {strong: (level * envelope * np.sin(2 * math.pi * hz * offsets / sample_rate))[:, None]
              for strong, level, hz in [(True, 14000, 1320), (False, 9000, 880)]}
    for beat_index, beat_time in indexed_beats:
        local_frame = round((beat_time - segment_start) * sample_rate)
        is_downbeat = round((beat_time - beat.downbeat_sec) / interval) % beats_per_bar == 0
        start, end = max(0, local_frame), min(len(samples), local_frame + click_frames)
        if start < end:
            mixed = samples[start:end] + clicks[is_downbeat][start - local_frame:end - local_frame]
            samples[start:end] = np.clip(np.rint(mixed), -32768, 32767)
    with wave.open(str(destination), "wb") as writer:
        writer.setnchannels(channels)
        writer.setsampwidth(2)
        writer.setframerate(sample_rate)
        writer.writeframes(samples.tobytes())
    if log:
        log.line(f"节拍试听已生成：{destination}")
    return destination


render_preview_click = generate_preview_click
