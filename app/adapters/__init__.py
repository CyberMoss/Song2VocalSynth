"""Local, dependency-tolerant adapters used by the vocal MIDI pipeline."""

from .audio import (
    analyze_beats,
    discover_ffmpeg,
    find_ffmpeg,
    generate_preview_click,
    normalize_audio,
    render_preview_click,
    separate_audio,
    separate_sources,
)
from .transcription import (
    clean_note_events,
    parse_note_csv,
    parse_note_midi,
    transcribe,
    transcribe_audio,
    transcribe_basic_pitch,
    transcribe_game,
    transcribe_pyin,
)

__all__ = [
    "analyze_beats",
    "clean_note_events",
    "discover_ffmpeg",
    "find_ffmpeg",
    "generate_preview_click",
    "normalize_audio",
    "parse_note_csv",
    "parse_note_midi",
    "render_preview_click",
    "separate_audio",
    "separate_sources",
    "transcribe",
    "transcribe_audio",
    "transcribe_basic_pitch",
    "transcribe_game",
    "transcribe_pyin",
]
