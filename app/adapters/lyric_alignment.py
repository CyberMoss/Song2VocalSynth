from __future__ import annotations

import json
import math
import sys
import threading
import gc
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Mapping, Sequence

from app.config import ROOT, resolve_path
from app.models import LyricDocument, NoteEvent, midi_pitch_name
from app.services.runlog import PipelineLog
from app.services.lyrics import _note_phrases, _phrase_match_cost, mark_probable_slurs


@dataclass(slots=True)
class AlignedToken:
    text: str
    start_sec: float
    end_sec: float


@dataclass(slots=True)
class AcousticAlignmentResult:
    applied: bool = False
    backend: str = ""
    coverage: float = 0.0
    token_count: int = 0
    matched_count: int = 0
    split_note_count: int = 0
    raw_path: Path | None = None
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "applied": self.applied,
            "backend": self.backend,
            "coverage": round(self.coverage, 4),
            "token_count": self.token_count,
            "matched_count": self.matched_count,
            "split_note_count": self.split_note_count,
            "raw_file": self.raw_path.name if self.raw_path else "",
            "warnings": self.warnings,
        }


def _settings(config: Mapping[str, Any]) -> Mapping[str, Any]:
    value = config.get("alignment", {})
    return value if isinstance(value, Mapping) else {}


def _model_dir(config: Mapping[str, Any]) -> Path:
    paths = config.get("paths", {})
    value = paths.get("qwen_aligner_model") if isinstance(paths, Mapping) else None
    path = resolve_path(value)
    if not path or not path.is_dir() or not (path / "config.json").is_file():
        raise RuntimeError("未安装 Qwen3 歌词强制对齐模型，请运行 setup_full.bat。")
    return path


def qwen_alignment_available(config: Mapping[str, Any]) -> bool:
    try:
        _model_dir(config)
        return True
    except RuntimeError:
        return False


def _language_name(language: str) -> str:
    return {
        "zh": "Chinese",
        "mixed": "Chinese",
        "ja": "Japanese",
        "en": "English",
        "yue": "Cantonese",
    }.get(language.lower(), "Chinese")


def _write_audio_window(source: Path, target: Path, start: float, end: float) -> float:
    import soundfile as sf

    with sf.SoundFile(str(source)) as audio:
        sample_rate = int(audio.samplerate)
        start_frame = max(0, round(start * sample_rate))
        end_frame = min(len(audio), round(end * sample_rate))
        audio.seek(start_frame)
        waveform = audio.read(max(0, end_frame - start_frame), dtype="float32", always_2d=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(target), waveform, sample_rate, subtype="PCM_16")
    return start_frame / sample_rate


def _normalize(text: str) -> str:
    return "".join(char.lower() for char in text if char.isalnum() or "\u3400" <= char <= "\u9fff")


def _expand_items(
    raw_items: Sequence[AlignedToken], expected: Sequence[str]
) -> tuple[list[AlignedToken], float]:
    """Map Qwen words/characters onto this app's lyric tokens monotonically."""

    result: list[AlignedToken] = []
    expected_index = 0
    for item in raw_items:
        target = _normalize(item.text)
        if not target:
            continue
        begin = expected_index
        combined = ""
        while expected_index < len(expected) and len(combined) < len(target):
            combined += _normalize(expected[expected_index])
            expected_index += 1
        if combined != target:
            expected_index = begin
            continue
        group = list(expected[begin:expected_index])
        weights = [max(1, len(_normalize(token))) for token in group]
        total = sum(weights)
        cursor = item.start_sec
        duration = max(0.0, item.end_sec - item.start_sec)
        for index, (token, weight) in enumerate(zip(group, weights)):
            end = item.end_sec if index == len(group) - 1 else cursor + duration * weight / total
            result.append(AlignedToken(token, cursor, end))
            cursor = end
    coverage = len(result) / max(1, len(expected))
    return result, coverage


def _regularize_token_intervals(
    tokens: Sequence[AlignedToken], minimum_seconds: float = 0.08
) -> list[AlignedToken]:
    """Turn collapsed singing timestamps into monotonic non-zero token spans."""

    if not tokens:
        return []
    minimum = max(0.02, float(minimum_seconds))
    centers = [
        (token.start_sec + token.end_sec) / 2
        if token.end_sec > token.start_sec
        else token.start_sec
        for token in tokens
    ]
    adjusted = [centers[0]]
    for center in centers[1:]:
        adjusted.append(max(center, adjusted[-1] + minimum))
    boundaries = [
        min(tokens[0].start_sec, adjusted[0] - minimum / 2),
        *[(left + right) / 2 for left, right in zip(adjusted, adjusted[1:])],
        max(tokens[-1].end_sec, adjusted[-1] + minimum / 2),
    ]
    return [
        AlignedToken(token.text, boundaries[index], boundaries[index + 1])
        for index, token in enumerate(tokens)
    ]


def _line_windows(
    notes: list[NoteEvent], document: LyricDocument, gap_seconds: float = 0.25
) -> list[tuple[int, float, float]]:
    lines = [line for line in document.lines if line.tokens]
    if not lines:
        return []
    if document.format == "lrc" and any(line.time_sec is not None for line in lines):
        result = []
        for index, line in enumerate(lines):
            if line.time_sec is None:
                continue
            end = line.end_sec if line.end_sec is not None else notes[-1].end_sec
            if end > line.time_sec:
                result.append((index, line.time_sec, end))
        return result
    if len(lines) == 1:
        return [(0, notes[0].start_sec, notes[-1].end_sec)]

    phrases = _note_phrases(notes, gap_seconds=max(0.08, gap_seconds))
    line_count, phrase_count = len(lines), len(phrases)
    if phrase_count < max(2, line_count // 3):
        return []
    infinity = float("inf")
    costs = [[infinity] * (phrase_count + 1) for _ in range(line_count + 1)]
    previous: list[list[tuple[int, int, str, int] | None]] = [
        [None] * (phrase_count + 1) for _ in range(line_count + 1)
    ]
    costs[0][0] = 0.0
    for line_index in range(line_count + 1):
        for phrase_index in range(phrase_count + 1):
            current = costs[line_index][phrase_index]
            if not math.isfinite(current):
                continue
            if phrase_index < phrase_count:
                attacks = sum(not note.is_slur for note in phrases[phrase_index])
                candidate = current + 0.45 + min(1.8, attacks * 0.075)
                if candidate < costs[line_index][phrase_index + 1]:
                    costs[line_index][phrase_index + 1] = candidate
                    previous[line_index][phrase_index + 1] = (
                        line_index, phrase_index, "skip_phrase", 1
                    )
            if line_index < line_count:
                candidate = current + 3.0 + len(lines[line_index].tokens) * 0.08
                if candidate < costs[line_index + 1][phrase_index]:
                    costs[line_index + 1][phrase_index] = candidate
                    previous[line_index + 1][phrase_index] = (
                        line_index, phrase_index, "skip_line", 0
                    )
                for take in (1, 2, 3):
                    if phrase_index + take > phrase_count:
                        break
                    candidate = current + _phrase_match_cost(
                        lines[line_index], phrases[phrase_index:phrase_index + take]
                    )
                    if candidate < costs[line_index + 1][phrase_index + take]:
                        costs[line_index + 1][phrase_index + take] = candidate
                        previous[line_index + 1][phrase_index + take] = (
                            line_index, phrase_index, "match", take
                        )
    actions = []
    line_index, phrase_index = line_count, phrase_count
    while line_index or phrase_index:
        step = previous[line_index][phrase_index]
        if step is None:
            return []
        old_line, old_phrase, action, take = step
        actions.append((action, old_line, old_phrase, take))
        line_index, phrase_index = old_line, old_phrase
    windows = []
    for action, line_index, phrase_index, take in reversed(actions):
        if action == "match":
            selected = phrases[phrase_index:phrase_index + take]
            windows.append(
                (line_index, selected[0][0].start_sec, selected[-1][-1].end_sec)
            )
    return windows


def _chunk_alignment_windows(
    notes: list[NoteEvent],
    document: LyricDocument,
    maximum_seconds: float = 45.0,
    padding_seconds: float = 0.35,
    gap_seconds: float = 0.25,
) -> list[dict[str, float | int | str]]:
    """Plan short alignment jobs while assigning every lyric token exactly once."""

    lines = [line for line in document.lines if line.tokens]
    if not lines or not notes:
        return []
    maximum_seconds = max(10.0, float(maximum_seconds))
    padding_seconds = max(0.0, float(padding_seconds))
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line.tokens))

    anchors = sorted(_line_windows(notes, document, gap_seconds), key=lambda item: item[0])
    ranges: list[list[float | int]] = []
    if anchors:
        # Some lyric lines may be skipped by phrase matching. Assign each skipped
        # line to its nearest matched phrase so a chunked run never loses text.
        for index, (line_index, start, end) in enumerate(anchors):
            previous_anchor = anchors[index - 1][0] if index else -line_index
            next_anchor = anchors[index + 1][0] if index + 1 < len(anchors) else 2 * (len(lines) - 1) - line_index
            line_start = 0 if index == 0 else (previous_anchor + line_index) // 2 + 1
            line_end = len(lines) - 1 if index + 1 == len(anchors) else (line_index + next_anchor) // 2
            ranges.append([line_start, line_end, start, end])
    else:
        # Last-resort proportional windows are still preferable to one quadratic
        # full-song alignment call. Token counts make the split useful for lines
        # of very different lengths.
        start = notes[0].start_sec
        end = notes[-1].end_sec
        usable = max(1.0, maximum_seconds - padding_seconds * 2)
        chunk_count = max(1, math.ceil((end - start) / usable))
        chunk_count = min(chunk_count, len(lines))
        boundaries = [0]
        for index in range(1, chunk_count):
            target = offsets[-1] * index / chunk_count
            boundary = min(
                range(boundaries[-1] + 1, len(lines)),
                key=lambda value: abs(offsets[value] - target),
            )
            boundaries.append(boundary)
        boundaries.append(len(lines))
        for index in range(chunk_count):
            line_start, line_stop = boundaries[index], boundaries[index + 1]
            time_start = start + (end - start) * offsets[line_start] / max(1, offsets[-1])
            time_end = start + (end - start) * offsets[line_stop] / max(1, offsets[-1])
            ranges.append([line_start, line_stop - 1, time_start, time_end])

    merged: list[list[float | int]] = []
    for current in ranges:
        if merged and float(current[3]) - float(merged[-1][2]) + padding_seconds * 2 <= maximum_seconds:
            merged[-1][1] = current[1]
            merged[-1][3] = max(float(merged[-1][3]), float(current[3]))
        else:
            merged.append(list(current))

    jobs: list[dict[str, float | int | str]] = []
    for line_start, line_end, start, end in merged:
        line_start, line_end = int(line_start), int(line_end)
        start = max(0.0, float(start) - padding_seconds)
        end = float(end) + padding_seconds
        if end - start > maximum_seconds + 1e-6:
            raise RuntimeError(
                f"歌词第 {line_start + 1}–{line_end + 1} 行的声学窗口为 {end - start:.1f} 秒，"
                f"超过 {maximum_seconds:.0f} 秒。"
            )
        jobs.append(
            {
                "line_index": line_start,
                "line_end": line_end,
                "token_start": offsets[line_start],
                "token_end": offsets[line_end + 1],
                "start_sec": start,
                "end_sec": end,
                "text": "\n".join(line.text for line in lines[line_start:line_end + 1]),
            }
        )
    return jobs


def _split_notes(notes: list[NoteEvent], boundaries: Sequence[float], minimum: float) -> int:
    split_count = 0
    for boundary in sorted(set(float(value) for value in boundaries if math.isfinite(float(value)))):
        for index, note in enumerate(notes):
            if note.start_sec + minimum <= boundary <= note.end_sec - minimum:
                left = replace(note, end_sec=boundary)
                right = replace(note, start_sec=boundary, lyric="", is_slur=False)
                notes[index:index + 1] = [left, right]
                split_count += 1
                break
    notes.sort(key=lambda note: (note.start_sec, note.end_sec, note.pitch_midi))
    return split_count


def _apply_tokens(
    notes: list[NoteEvent],
    tokens: Sequence[AlignedToken],
    document: LyricDocument,
    fill: str,
    settings: Mapping[str, Any],
) -> tuple[int, int]:
    minimum_split = float(settings.get("minimum_split_ms", 70)) / 1000.0
    split_count = _split_notes(
        notes,
        [value for token in tokens for value in (token.start_sec, token.end_sec)],
        minimum_split,
    )
    for note in notes:
        note.lyric = ""
        note.is_slur = False

    matched = 0
    unmatched: list[str] = []
    attach_tolerance = float(settings.get("attach_tolerance_ms", 180)) / 1000.0
    for token in tokens:
        overlaps = [
            note for note in notes
            if min(note.end_sec, token.end_sec) - max(note.start_sec, token.start_sec) > 0.025
            and not note.lyric
        ]
        if not overlaps:
            candidates = [
                note for note in notes
                if not note.lyric
                and min(abs(note.start_sec - token.start_sec), abs(note.end_sec - token.end_sec)) <= attach_tolerance
            ]
            overlaps = sorted(candidates, key=lambda note: abs(note.start_sec - token.start_sec))[:1]
        if not overlaps:
            unmatched.append(token.text)
            continue
        overlaps.sort(key=lambda note: (note.start_sec, note.end_sec))
        overlaps[0].lyric = token.text
        matched += 1
        for note in overlaps[1:]:
            midpoint = (note.start_sec + note.end_sec) / 2
            if midpoint <= token.end_sec + attach_tolerance:
                note.lyric = fill
                note.is_slur = True

    mapped_count: dict[str, int] = {}
    for token in tokens:
        mapped_count[token.text] = mapped_count.get(token.text, 0) + 1
    # Include tokens omitted by Qwen/text normalization and tokens without notes.
    remaining = list(unmatched)
    consumed: dict[str, int] = {}
    for token in document.tokens:
        count = consumed.get(token, 0)
        if count >= mapped_count.get(token, 0):
            remaining.append(token)
        consumed[token] = count + 1
    document.unmatched_tokens = remaining
    for note in notes:
        if not note.lyric:
            note.lyric = fill
    for index, note in enumerate(notes, 1):
        note.id = index
        note.pitch_name = midi_pitch_name(note.pitch_midi)
    return matched, split_count


def align_lyrics_acoustically(
    vocals_path: Path,
    notes: list[NoteEvent],
    document: LyricDocument,
    fill: str,
    output_dir: Path,
    config: Mapping[str, Any],
    log: PipelineLog,
    cancel_event: threading.Event | None = None,
) -> AcousticAlignmentResult:
    settings = _settings(config)
    if not bool(settings.get("enabled", False)) or not document.tokens or not notes:
        return AcousticAlignmentResult()
    try:
        model_dir = _model_dir(config)
        mark_probable_slurs(notes)
        padding = float(settings.get("audio_padding_seconds", 0.35))
        global_padding = float(settings.get("global_audio_padding_seconds", 1.0))
        global_start = max(0.0, notes[0].start_sec - global_padding)
        global_end = notes[-1].end_sec + global_padding
        single_pass = float(settings.get("single_pass_seconds", 90.0))
        maximum = float(settings.get("chunk_seconds", settings.get("maximum_line_seconds", 45.0)))
        lyric_lines = [line for line in document.lines if line.tokens]
        parts_dir = output_dir / "alignment_parts"
        jobs = []
        if global_end - global_start <= single_pass:
            audio_path = parts_dir / "global.wav"
            actual_start = _write_audio_window(
                vocals_path, audio_path, global_start, global_end
            )
            jobs.append(
                {
                    "line_index": -1,
                    "audio": str(audio_path),
                    "text": "\n".join(line.text for line in lyric_lines),
                    "language": _language_name(document.language),
                    "offset_sec": actual_start,
                    "token_start": 0,
                    "token_end": len(document.tokens),
                }
            )
            log.line(f"歌词对齐使用全局模式：{global_end - global_start:.1f} 秒。")
        else:
            windows = _chunk_alignment_windows(
                notes,
                document,
                maximum,
                padding,
                float(settings.get("phrase_gap_seconds", 0.25)),
            )
            if not windows:
                raise RuntimeError("无法从旋律乐句推测歌词行的声学搜索窗口。")
            for chunk_index, window in enumerate(windows):
                audio_path = parts_dir / f"chunk_{chunk_index:03d}.wav"
                actual_start = _write_audio_window(
                    vocals_path,
                    audio_path,
                    float(window["start_sec"]),
                    float(window["end_sec"]),
                )
                jobs.append(
                    {
                        "line_index": int(window["line_index"]),
                        "line_end": int(window["line_end"]),
                        "audio": str(audio_path),
                        "text": str(window["text"]),
                        "language": _language_name(document.language),
                        "offset_sec": actual_start,
                        "token_start": int(window["token_start"]),
                        "token_end": int(window["token_end"]),
                    }
                )
            log.line(
                f"歌词对齐已拆为 {len(jobs)} 个短分段（最长 {maximum:.0f} 秒），"
                f"覆盖全部 {len(document.tokens)} 个歌词单元。"
            )
        jobs_path = output_dir / "alignment_jobs.json"
        jobs_path.write_text(json.dumps(jobs, ensure_ascii=False, indent=2), encoding="utf-8")
        raw_path = output_dir / "raw_qwen_alignment.json"
        command = [
            sys.executable,
            ROOT / "scripts" / "run_qwen_aligner.py",
            "--model", model_dir,
            "--jobs", jobs_path,
            "--output", raw_path,
        ]
        # ONNX sessions from melody transcription may only release their buffers
        # after collection. Reclaim them before the CUDA aligner loads its model.
        gc.collect()
        completed = log.command(
            "Qwen3 歌词声学对齐",
            command,
            cwd=ROOT,
            timeout=float(settings.get("timeout_seconds", 300.0)),
            stream=True,
            heartbeat_seconds=float(settings.get("heartbeat_seconds", 10.0)),
            cancel_event=cancel_event,
        )
        if completed.returncode != 0 or not raw_path.is_file():
            raise RuntimeError("Qwen3 ForcedAligner 执行失败，请查看任务日志。")
        payload = json.loads(raw_path.read_text(encoding="utf-8"))
        tokens: list[AlignedToken] = []
        expected_covered = 0
        for line_result in payload.get("lines", []):
            line_index = int(line_result["line_index"])
            token_start = int(line_result.get("token_start", -1))
            token_end = int(line_result.get("token_end", -1))
            if 0 <= token_start <= token_end <= len(document.tokens):
                expected = document.tokens[token_start:token_end]
            else:
                expected = document.tokens if line_index < 0 else lyric_lines[line_index].tokens
            raw_items = [
                AlignedToken(str(item["text"]), float(item["start_sec"]), float(item["end_sec"]))
                for item in line_result.get("items", [])
            ]
            expanded, _ = _expand_items(raw_items, expected)
            tokens.extend(expanded)
            expected_covered += len(expanded)
        coverage = expected_covered / max(1, len(document.tokens))
        required = float(settings.get("minimum_text_coverage", 0.8))
        if coverage < required:
            raise RuntimeError(f"强制对齐文本覆盖率只有 {coverage:.1%}，低于 {required:.0%}。")
        tokens.sort(key=lambda token: (token.start_sec, token.end_sec))
        tokens = _regularize_token_intervals(
            tokens, float(settings.get("minimum_token_ms", 80)) / 1000.0
        )
        matched, split_count = _apply_tokens(notes, tokens, document, fill, settings)
        result = AcousticAlignmentResult(
            applied=True,
            backend=str(payload.get("backend", "qwen3-forced-aligner-0.6b")),
            coverage=coverage,
            token_count=len(document.tokens),
            matched_count=matched,
            split_note_count=split_count,
            raw_path=raw_path,
        )
        log.line(
            f"歌词声学对齐完成：覆盖 {coverage:.1%}，匹配 {matched} 个歌词单元，"
            f"按发音边界拆分 {split_count} 个同音高长音。"
        )
        if document.unmatched_tokens:
            document.warnings.append(f"声学对齐后仍有 {len(document.unmatched_tokens)} 个歌词单元未匹配。")
        return result
    except Exception as exc:
        warning = f"歌词声学对齐不可用，已回退到节拍/乐句粗对齐：{exc}"
        log.line(warning, "WARNING")
        return AcousticAlignmentResult(warnings=[warning])
