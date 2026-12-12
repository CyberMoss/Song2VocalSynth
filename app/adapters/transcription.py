from __future__ import annotations

import csv
import importlib
import importlib.util
import math
import re
import shutil
import sys
import threading
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from app.config import resolve_path
from app.jobs import JobCancelled
from app.models import NoteEvent, TranscriptionResult, midi_pitch_name
from app.services.runlog import PipelineLog


_BASIC_PITCH_MODELS: dict[str, Any] = {}
_BASIC_PITCH_LOCK = threading.Lock()


def _paths_config(config: Mapping[str, Any]) -> Mapping[str, Any]:
    value = config.get("paths", {})
    return value if isinstance(value, Mapping) else {}


def _transcription_config(config: Mapping[str, Any]) -> Mapping[str, Any]:
    value = config.get("transcription", {})
    return value if isinstance(value, Mapping) else {}


def _float(value: Any, field: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} 不是有效数字：{value!r}") from exc
    if not math.isfinite(result):
        raise ValueError(f"{field} 不是有限数字：{value!r}")
    return result


_NOTE_PATTERN = re.compile(r"^([A-Ga-g])([#b]?)(-?\d+)([+-]\d+)?(?:c)?$")


def _parse_pitch(value: Any) -> float:
    try:
        return _float(value, "pitch")
    except ValueError:
        pass
    text = str(value).strip()
    match = _NOTE_PATTERN.match(text)
    if not match:
        raise ValueError(f"无法识别音高：{value!r}")
    name, accidental, octave_text, cents_text = match.groups()
    semitones = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    semitone = semitones[name.upper()]
    if accidental == "#":
        semitone += 1
    elif accidental == "b":
        semitone -= 1
    pitch = (int(octave_text) + 1) * 12 + semitone
    if cents_text:
        pitch += int(cents_text) / 100.0
    return float(pitch)


def _note(
    start: float,
    end: float,
    pitch: float,
    source: str,
    confidence: float | None = None,
    velocity: int = 64,
) -> NoteEvent:
    return NoteEvent(
        id=0,
        start_sec=float(start),
        end_sec=float(end),
        pitch_midi=float(pitch),
        pitch_name=midi_pitch_name(float(pitch)),
        velocity=max(1, min(127, int(velocity))),
        source=source,
        confidence=None if confidence is None else max(0.0, min(1.0, float(confidence))),
    )


def parse_note_csv(path: Path | str, source: str = "game") -> list[NoteEvent]:
    """Read GAME/Basic-Pitch-style CSV into the shared NoteEvent model."""

    csv_path = Path(path)
    notes: list[NoteEvent] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            return []
        for row_number, row in enumerate(reader, start=2):
            try:
                start = _float(
                    row.get("onset", row.get("start_time", row.get("start_sec"))),
                    "onset",
                )
                end = _float(
                    row.get("offset", row.get("end_time", row.get("end_sec"))),
                    "offset",
                )
                pitch = _parse_pitch(row.get("pitch", row.get("pitch_midi", row.get("note"))))
                confidence_value = row.get("confidence", row.get("amplitude", ""))
                confidence = _float(confidence_value, "confidence") if confidence_value not in (None, "") else None
                velocity_value = row.get("velocity", "")
                velocity = int(float(velocity_value)) if velocity_value not in (None, "") else 64
            except (TypeError, ValueError) as exc:
                raise ValueError(f"无法解析 {csv_path.name} 第 {row_number} 行：{exc}") from exc
            if end > start:
                notes.append(_note(start, end, pitch, source, confidence, velocity))
    return notes


def parse_note_midi(path: Path | str, source: str = "game") -> list[NoteEvent]:
    """Read a MIDI file lazily; returns a unified, seconds-based note list."""

    try:
        mido = importlib.import_module("mido")
    except Exception as exc:
        raise RuntimeError("缺少 mido，无法读取 GAME 的 MIDI 备用结果。") from exc

    midi = mido.MidiFile(str(path))
    tempo = 500_000
    now = 0.0
    active: dict[tuple[int, int], list[tuple[float, int]]] = {}
    notes: list[NoteEvent] = []
    for message in mido.merge_tracks(midi.tracks):
        now += float(mido.tick2second(message.time, midi.ticks_per_beat, tempo))
        if message.type == "set_tempo":
            tempo = message.tempo
            continue
        if message.type not in {"note_on", "note_off"}:
            continue
        channel = int(getattr(message, "channel", 0))
        key = (channel, int(message.note))
        is_on = message.type == "note_on" and int(message.velocity) > 0
        if is_on:
            active.setdefault(key, []).append((now, int(message.velocity)))
        elif active.get(key):
            start, velocity = active[key].pop(0)
            if now > start:
                notes.append(
                    _note(start, now, float(message.note), source, velocity / 127.0, velocity)
                )
    return notes


def clean_note_events(
    events: Iterable[NoteEvent],
    minimum_note_ms: float = 100.0,
    merge_gap_ms: float = 60.0,
) -> list[NoteEvent]:
    """Make transcription monophonic and remove/merge obvious short fragments."""

    minimum_duration = max(0.0, float(minimum_note_ms) / 1000.0)
    merge_gap = max(0.0, float(merge_gap_ms) / 1000.0)
    ordered = sorted(
        (
            event
            for event in events
            if math.isfinite(event.start_sec)
            and math.isfinite(event.end_sec)
            and math.isfinite(event.pitch_midi)
            and event.end_sec > event.start_sec
            and 0.0 <= event.pitch_midi <= 127.0
        ),
        key=lambda event: (event.start_sec, event.end_sec, event.pitch_midi),
    )

    merged: list[NoteEvent] = []
    for event in ordered:
        current = _note(
            max(0.0, event.start_sec),
            event.end_sec,
            event.pitch_midi,
            event.source,
            event.confidence,
            event.velocity,
        )
        current.lyric = event.lyric
        current.is_slur = event.is_slur
        if not merged:
            merged.append(current)
            continue

        previous = merged[-1]
        gap = current.start_sec - previous.end_sec
        pitch_distance = abs(current.pitch_midi - previous.pitch_midi)
        if gap <= merge_gap and pitch_distance <= 0.55:
            total_duration = previous.duration_sec + current.duration_sec
            if total_duration > 0:
                previous.pitch_midi = (
                    previous.pitch_midi * previous.duration_sec
                    + current.pitch_midi * current.duration_sec
                ) / total_duration
            previous.end_sec = max(previous.end_sec, current.end_sec)
            previous.confidence = max(
                value for value in (previous.confidence, current.confidence) if value is not None
            ) if previous.confidence is not None or current.confidence is not None else None
            continue

        # Different overlapping notes cannot both be used by singing editors.
        # Keep their order and cut the earlier note at the later onset.
        if current.start_sec < previous.end_sec:
            previous.end_sec = current.start_sec
            if previous.duration_sec <= 0:
                merged.pop()
        merged.append(current)

    cleaned: list[NoteEvent] = []
    index = 0
    while index < len(merged):
        current = merged[index]
        if current.duration_sec >= minimum_duration:
            cleaned.append(current)
            index += 1
            continue

        previous = cleaned[-1] if cleaned else None
        following = merged[index + 1] if index + 1 < len(merged) else None
        if (
            previous
            and current.start_sec - previous.end_sec <= merge_gap
            and abs(current.pitch_midi - previous.pitch_midi) <= 1.25
        ):
            previous.end_sec = max(previous.end_sec, current.end_sec)
        elif (
            following
            and following.start_sec - current.end_sec <= merge_gap
            and abs(current.pitch_midi - following.pitch_midi) <= 1.25
        ):
            following.start_sec = min(following.start_sec, current.start_sec)
        # Otherwise the fragment is dropped as a likely consonant/onset error.
        index += 1

    # A forward fragment merge can create overlap; enforce the invariant once more.
    result: list[NoteEvent] = []
    for current in cleaned:
        if result and current.start_sec < result[-1].end_sec:
            result[-1].end_sec = current.start_sec
            if result[-1].duration_sec < minimum_duration:
                result.pop()
        if current.duration_sec >= minimum_duration:
            current.id = len(result) + 1
            current.pitch_name = midi_pitch_name(current.pitch_midi)
            result.append(current)
    return result


def _game_paths(config: Mapping[str, Any]) -> tuple[Path, Path, Path, Path | None]:
    paths = _paths_config(config)
    repo = resolve_path(paths.get("game_repo"))
    model = resolve_path(paths.get("game_model"))
    if not repo or not (repo / "infer.py").is_file():
        raise RuntimeError("没有找到 GAME/infer.py。")
    if not model or not model.is_file():
        raise RuntimeError("没有配置或找到 GAME 模型权重。")
    config_path = model.parent / "config.yaml"
    if not config_path.is_file():
        raise RuntimeError("GAME 模型目录缺少 config.yaml。")
    lang_map: Path | None = None
    try:
        config_text = config_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RuntimeError(f"无法读取 GAME 模型配置：{exc}") from exc
    if re.search(r"(?m)^\s*use_languages\s*:\s*true\s*$", config_text, re.IGNORECASE):
        lang_map = model.parent / "lang_map.json"
        if not lang_map.is_file():
            raise RuntimeError("GAME 模型启用了语言条件，但目录中缺少 lang_map.json。")
    return repo, model, config_path, lang_map


def transcribe_game(
    audio_path: Path | str,
    output_dir: Path | str,
    config: Mapping[str, Any],
    log: PipelineLog,
) -> TranscriptionResult:
    audio = Path(audio_path)
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    repo, model, _, _ = _game_paths(config)
    language = str(_transcription_config(config).get("language", "") or "").strip()
    args: list[str | Path] = [
        sys.executable,
        repo / "infer.py",
        "extract",
        audio,
        "-m",
        model,
        "--output-formats",
        "mid,csv",
        "--pitch-format",
        "number",
        "--output-dir",
        destination,
    ]
    if language and language != "auto":
        args.extend(("--language", language))
    result = log.command("GAME 人声音符识别", args, cwd=repo)
    if result.returncode != 0:
        raise RuntimeError("GAME 执行失败，请查看任务日志中的输出。")

    generated_csv = destination / f"{audio.stem}.csv"
    generated_midi = destination / f"{audio.stem}.mid"
    if not generated_csv.is_file():
        alternatives = sorted(destination.glob("*.csv"), key=lambda path: path.stat().st_mtime, reverse=True)
        generated_csv = alternatives[0] if alternatives else generated_csv
    if not generated_midi.is_file():
        alternatives = sorted(destination.glob("*.mid"), key=lambda path: path.stat().st_mtime, reverse=True)
        generated_midi = alternatives[0] if alternatives else generated_midi

    notes: list[NoteEvent] = []
    if generated_csv.is_file():
        notes = parse_note_csv(generated_csv, "game")
    elif generated_midi.is_file():
        notes = parse_note_midi(generated_midi, "game")
    else:
        raise RuntimeError("GAME 已结束，但没有生成 CSV 或 MIDI 文件。")

    transcription = _transcription_config(config)
    notes = clean_note_events(notes, float(transcription.get("minimum_note_ms", 100)))
    if not notes:
        raise RuntimeError("GAME 没有识别出有效音符。")

    raw_files: list[Path] = []
    for source, name in ((generated_csv, "raw_game.csv"), (generated_midi, "raw_game.mid")):
        if source.is_file():
            target = destination / name
            if source.resolve() != target.resolve():
                shutil.copy2(source, target)
            raw_files.append(target)
    log.line(f"GAME 识别到 {len(notes)} 个音符。")
    return TranscriptionResult(notes=notes, backend="game", raw_files=raw_files)


def _load_basic_pitch(config: Mapping[str, Any]) -> tuple[Any, Any, Path]:
    paths = _paths_config(config)
    repo = resolve_path(paths.get("basic_pitch_repo"))
    model_path = resolve_path(paths.get("basic_pitch_model"))
    if not repo or not (repo / "basic_pitch" / "inference.py").is_file():
        raise RuntimeError("没有找到 references 中的 Basic Pitch 源码。")
    if not model_path or not model_path.is_file():
        raise RuntimeError("没有找到 Basic Pitch ONNX 模型。")
    if importlib.util.find_spec("onnxruntime") is None:
        raise RuntimeError("缺少 onnxruntime，Basic Pitch ONNX 无法运行。")

    repo_text = str(repo)
    if repo_text not in sys.path:
        sys.path.insert(0, repo_text)
    try:
        inference = importlib.import_module("basic_pitch.inference")
    except Exception as exc:
        raise RuntimeError(f"Basic Pitch 无法导入：{exc}") from exc

    key = str(model_path.resolve())
    with _BASIC_PITCH_LOCK:
        model = _BASIC_PITCH_MODELS.get(key)
        if model is None:
            model = inference.Model(model_path)
            _BASIC_PITCH_MODELS[key] = model
    return inference, model, model_path


def _write_note_csv(path: Path, notes: Sequence[NoteEvent]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=("onset", "offset", "pitch", "confidence", "velocity", "source"),
        )
        writer.writeheader()
        for note in notes:
            writer.writerow(
                {
                    "onset": f"{note.start_sec:.6f}",
                    "offset": f"{note.end_sec:.6f}",
                    "pitch": f"{note.pitch_midi:.6f}",
                    "confidence": "" if note.confidence is None else f"{note.confidence:.6f}",
                    "velocity": note.velocity,
                    "source": note.source,
                }
            )
    return path


def transcribe_basic_pitch(
    audio_path: Path | str,
    output_dir: Path | str,
    config: Mapping[str, Any],
    log: PipelineLog,
) -> TranscriptionResult:
    audio = Path(audio_path)
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    inference, model, _ = _load_basic_pitch(config)
    transcription = _transcription_config(config)
    log.line("GAME 不可用，正在使用 Basic Pitch ONNX。", "WARNING")
    _, midi_data, raw_events = inference.predict(
        str(audio),
        model,
        onset_threshold=float(transcription.get("basic_pitch_onset_threshold", 0.5)),
        frame_threshold=float(transcription.get("basic_pitch_frame_threshold", 0.3)),
        minimum_note_length=float(transcription.get("minimum_note_ms", 100)),
        minimum_frequency=float(transcription.get("minimum_frequency", 65.0)),
        maximum_frequency=float(transcription.get("maximum_frequency", 1400.0)),
    )
    notes = [
        _note(start, end, pitch, "basic-pitch", amplitude)
        for start, end, pitch, amplitude, _pitch_bends in raw_events
        if end > start
    ]
    notes = clean_note_events(notes, float(transcription.get("minimum_note_ms", 100)))
    if not notes:
        raise RuntimeError("Basic Pitch 没有识别出有效音符。")

    csv_path = _write_note_csv(destination / "raw_basicpitch.csv", notes)
    raw_files = [csv_path]
    midi_path = destination / "raw_basicpitch.mid"
    try:
        midi_data.write(str(midi_path))
        raw_files.append(midi_path)
    except Exception as exc:
        log.line(f"Basic Pitch MIDI 原始文件保存失败，将继续使用音符事件：{exc}", "WARNING")
    log.line(f"Basic Pitch 识别到 {len(notes)} 个音符。")
    return TranscriptionResult(
        notes=notes,
        backend="basic-pitch-onnx",
        warnings=["GAME 不可用，已自动降级到 Basic Pitch ONNX。"],
        raw_files=raw_files,
    )


def _pyin_frames_to_notes(
    f0: Sequence[Any],
    voiced: Sequence[Any],
    probabilities: Sequence[Any],
    sample_rate: int,
    hop_length: int,
) -> list[NoteEvent]:
    notes: list[NoteEvent] = []
    start_index: int | None = None
    pitches: list[float] = []
    confidence_values: list[float] = []

    def flush(end_index: int) -> None:
        nonlocal start_index, pitches, confidence_values
        if start_index is not None and pitches:
            sorted_pitches = sorted(pitches)
            pitch = sorted_pitches[len(sorted_pitches) // 2]
            confidence = (
                sum(confidence_values) / len(confidence_values) if confidence_values else None
            )
            notes.append(
                _note(
                    start_index * hop_length / sample_rate,
                    end_index * hop_length / sample_rate,
                    pitch,
                    "librosa-pyin",
                    confidence,
                )
            )
        start_index = None
        pitches = []
        confidence_values = []

    for index, frequency in enumerate(f0):
        is_voiced = bool(voiced[index]) if index < len(voiced) else frequency is not None
        try:
            frequency_value = float(frequency)
        except (TypeError, ValueError):
            frequency_value = math.nan
        if not is_voiced or not math.isfinite(frequency_value) or frequency_value <= 0:
            flush(index)
            continue
        pitch = 69.0 + 12.0 * math.log2(frequency_value / 440.0)
        if pitches:
            center = sorted(pitches)[len(pitches) // 2]
            if abs(round(pitch) - round(center)) >= 1:
                flush(index)
        if start_index is None:
            start_index = index
        pitches.append(pitch)
        if index < len(probabilities):
            try:
                probability = float(probabilities[index])
                if math.isfinite(probability):
                    confidence_values.append(probability)
            except (TypeError, ValueError):
                pass
    flush(len(f0))
    return notes


def transcribe_pyin(
    audio_path: Path | str,
    output_dir: Path | str,
    config: Mapping[str, Any],
    log: PipelineLog,
) -> TranscriptionResult:
    try:
        librosa = importlib.import_module("librosa")
    except Exception as exc:
        raise RuntimeError("缺少 librosa，无法执行最终单音降级识别。") from exc

    audio = Path(audio_path)
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    transcription = _transcription_config(config)
    sample_rate = 22_050
    hop_length = 256
    log.line("GAME 和 Basic Pitch 不可用，正在使用 librosa.pyin 单音降级。", "WARNING")
    y, _ = librosa.load(str(audio), sr=sample_rate, mono=True)
    f0, voiced, probabilities = librosa.pyin(
        y,
        fmin=float(transcription.get("minimum_frequency", 65.0)),
        fmax=float(transcription.get("maximum_frequency", 1400.0)),
        sr=sample_rate,
        frame_length=2_048,
        hop_length=hop_length,
    )
    notes = _pyin_frames_to_notes(f0, voiced, probabilities, sample_rate, hop_length)
    notes = clean_note_events(notes, float(transcription.get("minimum_note_ms", 100)))
    if not notes:
        raise RuntimeError("librosa.pyin 没有检测到清晰的单音旋律。")
    csv_path = _write_note_csv(destination / "raw_pyin.csv", notes)
    warning = "已使用 librosa.pyin 单音降级；音符边界和转音可能需要人工修正。"
    log.line(f"pyin 识别到 {len(notes)} 个音符。", "WARNING")
    return TranscriptionResult(
        notes=notes,
        backend="librosa-pyin",
        warnings=[warning],
        raw_files=[csv_path],
    )


def transcribe_audio(
    audio_path: Path | str,
    output_dir: Path | str,
    config: Mapping[str, Any],
    log: PipelineLog,
) -> TranscriptionResult:
    """Run a singing-specific backend; generic transcription is opt-in only."""

    settings = _transcription_config(config)
    preferred = str(settings.get("backend", "auto") or "auto").lower()
    allow_general = bool(settings.get("allow_general_fallback", False))
    if preferred in {"basicpitch", "basic-pitch", "onnx"}:
        preferred = "basic_pitch"
    if preferred == "auto":
        order = ("game_onnx", "game")
        if allow_general:
            order += ("basic_pitch", "pyin")
    elif preferred == "game":
        order = ("game_onnx", "game")
        if allow_general:
            order += ("basic_pitch", "pyin")
    elif preferred in {"game_onnx", "game-onnx", "onnx-game"}:
        order = ("game_onnx",)
    elif preferred == "basic_pitch":
        order = ("basic_pitch", "pyin")
    elif preferred == "pyin":
        order = ("pyin",)
    else:
        log.line(f"未知识别后端 {preferred!r}，已按自动模式处理。", "WARNING")
        order = ("game_onnx", "game")
        if allow_general:
            order += ("basic_pitch", "pyin")

    def run_game_onnx(audio, destination, cfg, pipeline_log):
        from app.adapters.game_onnx import transcribe_game_onnx

        return transcribe_game_onnx(audio, destination, cfg, pipeline_log)

    runners = {
        "game_onnx": run_game_onnx,
        "game": transcribe_game,
        "basic_pitch": transcribe_basic_pitch,
        "pyin": transcribe_pyin,
    }
    warnings: list[str] = []
    for backend in order:
        try:
            result = runners[backend](audio_path, output_dir, config, log)
            duration = max(note.end_sec for note in result.notes) - min(
                note.start_sec for note in result.notes
            )
            density = len(result.notes) / max(1.0, duration)
            maximum_density = float(settings.get("maximum_notes_per_second", 8.0))
            if density > maximum_density:
                raise RuntimeError(
                    f"识别结果异常密集（{density:.1f} 音符/秒），疑似仍在转写伴奏。"
                )
            minimum_pitch = float(settings.get("minimum_pitch_midi", 36))
            maximum_pitch = float(settings.get("maximum_pitch_midi", 96))
            outside = sum(
                not minimum_pitch <= note.pitch_midi <= maximum_pitch for note in result.notes
            )
            if outside / max(1, len(result.notes)) > 0.05:
                raise RuntimeError("识别结果中异常音域音符过多，疑似人声分离质量不足。")
            result.warnings = warnings + result.warnings
            return result
        except JobCancelled:
            raise
        except Exception as exc:
            warning = f"{backend} 不可用：{exc}"
            warnings.append(warning)
            log.line(warning, "WARNING")
    suffix = ""
    if not allow_general:
        suffix = "。正式模式未启用 Basic Pitch/pyin 通用降级，以免把伴奏误识别为人声"
    raise RuntimeError("歌声音符识别失败：" + "；".join(warnings) + suffix)


transcribe = transcribe_audio
