from __future__ import annotations

import math

from app.models import BeatCandidate, NoteEvent


PPQ = 480


def seconds_to_ticks(seconds: float, bpm: float, first_beat_sec: float = 0.0, ppq: int = PPQ) -> int:
    return round((seconds - first_beat_sec) / (60.0 / bpm) * ppq)


def grid_ticks(grid: str, ppq: int = PPQ) -> int:
    if grid in ("none", "off", "不量化"):
        return 1
    try:
        numerator, denominator = grid.split("/", 1)
        if int(numerator) != 1:
            raise ValueError
        value = ppq * 4 // int(denominator)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError(f"不支持的量化网格：{grid}") from exc
    if value <= 0:
        raise ValueError(f"不支持的量化网格：{grid}")
    return value


def _snap(value: int, step: int) -> int:
    return int(math.floor(value / step + 0.5)) * step


def apply_timing(
    notes: list[NoteEvent],
    beat: BeatCandidate,
    grid: str = "1/16",
    ppq: int = PPQ,
) -> dict[str, int | float | str]:
    step = grid_ticks(grid, ppq)
    seconds_per_beat = 60.0 / beat.bpm
    # Keep audio before the estimated first beat representable with non-negative MIDI ticks.
    prefix_beats = max(0, math.ceil(beat.first_beat_sec / seconds_per_beat))
    tick_prefix = prefix_beats * ppq

    for note in notes:
        note.raw_start_tick = max(0, seconds_to_ticks(note.start_sec, beat.bpm, 0.0, ppq))
        note.raw_end_tick = max(note.raw_start_tick + 1, seconds_to_ticks(note.end_sec, beat.bpm, 0.0, ppq))
        relative_start = seconds_to_ticks(note.start_sec, beat.bpm, beat.first_beat_sec, ppq) + tick_prefix
        relative_end = seconds_to_ticks(note.end_sec, beat.bpm, beat.first_beat_sec, ppq) + tick_prefix
        if grid in ("none", "off", "不量化"):
            start, end = relative_start, relative_end
        else:
            start, end = _snap(relative_start, step), _snap(relative_end, step)
        note.start_tick = max(0, start)
        note.end_tick = max(note.start_tick + step, end)

    ordered = sorted(notes, key=lambda note: (note.start_tick, note.end_tick, note.pitch))
    for previous, current in zip(ordered, ordered[1:]):
        if previous.end_tick > current.start_tick:
            previous.end_tick = max(previous.start_tick + 1, current.start_tick)
            if previous.end_tick > current.start_tick:
                current.start_tick = previous.end_tick
                current.end_tick = max(current.end_tick, current.start_tick + step)
    return {
        "ppq": ppq,
        "grid": grid,
        "tick_prefix": tick_prefix,
        "first_beat_sec": beat.first_beat_sec,
        "bpm": beat.bpm,
    }
