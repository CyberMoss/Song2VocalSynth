from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal


@dataclass(slots=True)
class NoteEvent:
    id: int
    start_sec: float
    end_sec: float
    pitch_midi: float
    pitch_name: str = ""
    velocity: int = 64
    lyric: str = ""
    is_slur: bool = False
    source: str = ""
    confidence: float | None = None
    raw_start_tick: int = 0
    raw_end_tick: int = 0
    start_tick: int = 0
    end_tick: int = 0

    @property
    def duration_sec(self) -> float:
        return max(0.0, self.end_sec - self.start_sec)

    @property
    def pitch(self) -> int:
        return max(0, min(127, round(self.pitch_midi)))

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["duration_sec"] = self.duration_sec
        return result


@dataclass(slots=True)
class LyricLine:
    text: str
    tokens: list[str] = field(default_factory=list)
    time_sec: float | None = None
    end_sec: float | None = None


@dataclass(slots=True)
class LyricDocument:
    raw_text: str
    format: Literal["plain", "lrc"]
    language: Literal["zh", "ja", "en", "mixed"]
    lines: list[LyricLine] = field(default_factory=list)
    tokens: list[str] = field(default_factory=list)
    unmatched_tokens: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class BeatCandidate:
    bpm: float
    beat_times: list[float]
    first_beat_sec: float
    downbeat_sec: float
    time_signature: str = "4/4"
    confidence: float = 0.0
    source: str = ""
    label: str = ""
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class BeatAnalysisResult:
    selected_index: int
    candidates: list[BeatCandidate]
    duration_sec: float = 0.0
    warnings: list[str] = field(default_factory=list)

    @property
    def selected(self) -> BeatCandidate:
        return self.candidates[self.selected_index]

    def to_dict(self) -> dict[str, Any]:
        return {
            "selected_index": self.selected_index,
            "duration_sec": self.duration_sec,
            "warnings": self.warnings,
            "candidates": [candidate.to_dict() for candidate in self.candidates],
        }


@dataclass(slots=True)
class SeparationResult:
    vocals_path: Path
    instrumental_path: Path
    drums_path: Path | None = None
    bass_path: Path | None = None
    other_path: Path | None = None
    backend: str = ""
    model_name: str = ""
    warnings: list[str] = field(default_factory=list)


@dataclass(slots=True)
class TranscriptionResult:
    notes: list[NoteEvent]
    backend: str
    warnings: list[str] = field(default_factory=list)
    raw_files: list[Path] = field(default_factory=list)


@dataclass(slots=True)
class JobPaths:
    root: Path
    input: Path
    stems: Path
    analysis: Path
    exports: Path
    logs: Path

    def create(self) -> None:
        for path in (self.root, self.input, self.stems, self.analysis, self.exports, self.logs):
            path.mkdir(parents=True, exist_ok=True)


JobStatus = Literal["queued", "running", "cancelling", "completed", "failed", "cancelled", "interrupted"]


@dataclass(slots=True)
class JobState:
    id: str
    title: str
    status: JobStatus = "queued"
    stage: str = "等待开始"
    progress: int = 0
    message: str = ""
    targets: list[str] = field(default_factory=lambda: ["midi"])
    created_at: str = ""
    updated_at: str = ""
    error: str | None = None
    warnings: list[str] = field(default_factory=list)
    files: list[dict[str, Any]] = field(default_factory=list)
    summary: dict[str, Any] = field(default_factory=dict)
    options: dict[str, Any] = field(default_factory=dict)
    source_name: str = ""
    operation: str = "conversion"
    operation_started_at: str = ""
    last_operation_error: str | None = None
    stage_progress: dict[str, Any] = field(default_factory=dict)
    error_code: str = ""
    paths: JobPaths | None = field(default=None, repr=False)

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result.pop("paths", None)
        return result


def midi_pitch_name(pitch: float) -> str:
    rounded = int(round(pitch))
    names = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
    cents = round((pitch - rounded) * 100)
    suffix = "" if cents == 0 else f"{cents:+d}c"
    return f"{names[rounded % 12]}{rounded // 12 - 1}{suffix}"
