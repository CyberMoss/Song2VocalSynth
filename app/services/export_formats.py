from __future__ import annotations

import csv
import json
import math
import struct
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from app.models import NoteEvent


_STANDARD_PPQ = 480
_SV_QUARTER_BLICKS = 705_600_000
_SLUR_LYRICS = {"-", "+"}


@dataclass(slots=True)
class _ExportNote:
    source: NoteEvent
    start: int
    end: int
    key: int
    velocity: int


def _validated_settings(bpm: float, time_signature: str, ppq: int) -> tuple[float, int, int, int]:
    try:
        bpm_value = float(bpm)
    except (TypeError, ValueError) as exc:
        raise ValueError("BPM must be a positive finite number") from exc
    if not math.isfinite(bpm_value) or bpm_value <= 0:
        raise ValueError("BPM must be a positive finite number")
    if not isinstance(ppq, int) or isinstance(ppq, bool) or not 1 <= ppq <= 0x7FFF:
        raise ValueError("PPQ must be an integer between 1 and 32767")
    try:
        numerator_text, denominator_text = time_signature.split("/", 1)
        numerator = int(numerator_text)
        denominator = int(denominator_text)
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError(f"Invalid time signature: {time_signature!r}") from exc
    if numerator <= 0 or denominator <= 0 or denominator & (denominator - 1):
        raise ValueError("Time signature denominator must be a positive power of two")
    denominator_power = denominator.bit_length() - 1
    if numerator > 255 or denominator_power > 255:
        raise ValueError(f"Time signature is outside the MIDI range: {time_signature!r}")
    return bpm_value, numerator, denominator, denominator_power


def _selected_ticks(note: NoteEvent, use_quantized: bool) -> tuple[int, int]:
    if use_quantized:
        return int(note.start_tick), int(note.end_tick)
    return int(note.raw_start_tick), int(note.raw_end_tick)


def _prepare_notes(notes: Iterable[NoteEvent], use_quantized: bool) -> list[_ExportNote]:
    candidates: list[_ExportNote] = []
    for note in notes:
        start, end = _selected_ticks(note, use_quantized)
        start = max(0, start)
        end = max(start + 1, end)
        candidates.append(
            _ExportNote(
                source=note,
                start=start,
                end=end,
                key=max(0, min(127, int(round(note.pitch_midi)))),
                velocity=max(1, min(127, int(note.velocity))),
            ),
        )
    candidates.sort(key=lambda item: (item.start, item.end, item.key, item.source.id))

    # Singing tracks are monophonic. Match UtaFormatix's behavior by cutting an
    # earlier note at the next onset; for equal onsets retain the longer note.
    prepared: list[_ExportNote] = []
    for current in candidates:
        if prepared and current.start < prepared[-1].end:
            previous = prepared[-1]
            if current.start == previous.start:
                if current.end <= previous.end:
                    continue
                prepared.pop()
            else:
                previous.end = current.start
                if previous.end <= previous.start:
                    prepared.pop()
        prepared.append(current)
    return prepared


def _clean_text(value: str, default: str = "") -> str:
    cleaned = str(value or "").replace("\x00", "").replace("\r", " ").replace("\n", " ").strip()
    return cleaned or default


def _lyric(note: _ExportNote, target: str, include_lyrics: bool) -> str:
    if not include_lyrics:
        return "a"
    source_lyric = _clean_text(note.source.lyric)
    if note.source.is_slur or source_lyric in _SLUR_LYRICS:
        return "+" if target == "ustx" else "-"
    return source_lyric or "a"


def _scaled_tick(tick: int, source_ppq: int, target_ppq: int) -> int:
    return int(math.floor(tick * target_ppq / source_ppq + 0.5))


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _write_utf8(path: Path, text: str) -> Path:
    _ensure_parent(path)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    return path


def _write_bytes(path: Path, data: bytes) -> Path:
    _ensure_parent(path)
    path.write_bytes(data)
    return path


def _vlq(value: int) -> bytes:
    if not 0 <= value <= 0x0FFFFFFF:
        raise ValueError(f"MIDI delta time is outside the VLQ range: {value}")
    buffer = [value & 0x7F]
    value >>= 7
    while value:
        buffer.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(buffer))


def _meta_event(meta_type: int, payload: bytes) -> bytes:
    return bytes((0xFF, meta_type)) + _vlq(len(payload)) + payload


def _midi_track(events: Sequence[tuple[int, int, int, bytes]]) -> bytes:
    payload = bytearray()
    previous_tick = 0
    for tick, priority, order, event in sorted(events, key=lambda item: item[:3]):
        del priority, order
        if tick < previous_tick:
            raise ValueError("MIDI events are not in chronological order")
        payload.extend(_vlq(tick - previous_tick))
        payload.extend(event)
        previous_tick = tick
    payload.extend(b"\x00\xff\x2f\x00")
    return b"MTrk" + struct.pack(">I", len(payload)) + bytes(payload)


def export_midi(
    path: str | Path,
    notes: Iterable[NoteEvent],
    bpm: float,
    time_signature: str = "4/4",
    ppq: int = _STANDARD_PPQ,
    use_quantized: bool = True,
    include_lyrics: bool = True,
    title: str = "Vocal",
) -> Path:
    """Export a type-1 Standard MIDI file with a master and vocal track."""

    output = Path(path)
    bpm_value, numerator, _denominator, denominator_power = _validated_settings(bpm, time_signature, ppq)
    prepared = _prepare_notes(notes, use_quantized)
    title_text = _clean_text(title, "Vocal")

    microseconds_per_beat = int(math.floor(60_000_000 / bpm_value + 0.5))
    if not 1 <= microseconds_per_beat <= 0xFFFFFF:
        raise ValueError("BPM cannot be represented by a Standard MIDI tempo event")

    master_events = [
        (0, -3, 0, _meta_event(0x03, b"Master Track")),
        (0, -2, 1, _meta_event(0x58, bytes((numerator, denominator_power, 0x18, 0x08)))),
        (0, -1, 2, _meta_event(0x51, microseconds_per_beat.to_bytes(3, "big"))),
    ]
    vocal_events: list[tuple[int, int, int, bytes]] = [
        (0, -3, 0, _meta_event(0x03, title_text.encode("utf-8"))),
    ]
    order = 1
    for note in prepared:
        # At a shared boundary note-off must precede lyric and note-on.
        vocal_events.append((note.end, 0, order, bytes((0x80, note.key, 0))))
        order += 1
        if include_lyrics:
            lyric_bytes = _lyric(note, "midi", True).encode("utf-8")
            vocal_events.append((note.start, 1, order, _meta_event(0x05, lyric_bytes)))
            order += 1
        vocal_events.append((note.start, 2, order, bytes((0x90, note.key, note.velocity))))
        order += 1

    header = b"MThd" + struct.pack(">IHHH", 6, 1, 2, ppq)
    return _write_bytes(output, header + _midi_track(master_events) + _midi_track(vocal_events))


def _ustx_expressions() -> dict[str, dict[str, object]]:
    def expression(
        name: str,
        abbr: str,
        kind: str,
        minimum: int,
        maximum: int,
        default: int,
        *,
        is_flag: bool = False,
        flag: str = "",
        options: list[str] | None = None,
    ) -> dict[str, object]:
        value: dict[str, object] = {
            "name": name,
            "abbr": abbr,
            "type": kind,
            "min": minimum,
            "max": maximum,
            "default_value": default,
            "is_flag": is_flag,
        }
        if kind == "Options":
            value["options"] = options or []
        else:
            value["flag"] = flag
        return value

    return {
        "dyn": expression("dynamics (curve)", "dyn", "Curve", -240, 120, 0),
        "pitd": expression("pitch deviation (curve)", "pitd", "Curve", -1200, 1200, 0),
        "clr": expression("voice color", "clr", "Options", 0, -1, 0, options=[]),
        "eng": expression("resampler engine", "eng", "Options", 0, 1, 0, options=["", "worldline"]),
        "vel": expression("velocity", "vel", "Numerical", 0, 200, 100),
        "vol": expression("volume", "vol", "Numerical", 0, 200, 100),
        "atk": expression("attack", "atk", "Numerical", 0, 200, 100),
        "dec": expression("decay", "dec", "Numerical", 0, 100, 0),
        "gen": expression("gender", "gen", "Numerical", -100, 100, 0, is_flag=True, flag="g"),
        "genc": expression("gender (curve)", "genc", "Curve", -100, 100, 0),
        "bre": expression("breath", "bre", "Numerical", 0, 100, 0, is_flag=True, flag="B"),
        "brec": expression("breathiness (curve)", "brec", "Curve", -100, 100, 0),
        "lpf": expression("lowpass", "lpf", "Numerical", 0, 100, 0, is_flag=True, flag="H"),
        "mod": expression("modulation", "mod", "Numerical", 0, 100, 0),
        "alt": expression("alternate", "alt", "Numerical", 0, 16, 0),
        "shft": expression("tone shift", "shft", "Numerical", -36, 36, 0),
        "shfc": expression("tone shift (curve)", "shfc", "Curve", -1200, 1200, 0),
        "tenc": expression("tension (curve)", "tenc", "Curve", -100, 100, 0),
        "voic": expression("voicing (curve)", "voic", "Curve", 0, 100, 100),
    }


def _dump_yaml_or_json(data: dict[str, object]) -> str:
    try:
        import yaml  # type: ignore[import-not-found]
    except ImportError:
        # JSON is a valid YAML subset and is accepted by OpenUtau's YAML parser.
        return json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=120)


def export_ustx(
    path: str | Path,
    notes: Iterable[NoteEvent],
    bpm: float,
    time_signature: str = "4/4",
    ppq: int = _STANDARD_PPQ,
    use_quantized: bool = True,
    include_lyrics: bool = True,
    title: str = "Vocal",
) -> Path:
    """Export a UTF-8 OpenUtau USTX project."""

    output = Path(path)
    bpm_value, numerator, denominator, _ = _validated_settings(bpm, time_signature, ppq)
    prepared = _prepare_notes(notes, use_quantized)
    title_text = _clean_text(title, "Vocal")
    ustx_notes: list[dict[str, object]] = []
    previous: _ExportNote | None = None
    for note in prepared:
        first_pitch_y = (previous.key - note.key) * 10.0 if previous and previous.end == note.start else 0.0
        ustx_notes.append(
            {
                "position": note.start,
                "duration": note.end - note.start,
                "tone": note.key,
                "lyric": _lyric(note, "ustx", include_lyrics),
                "pitch": {
                    "data": [
                        {"x": -1.0, "y": first_pitch_y, "shape": "io"},
                        {"x": 1.0, "y": 0.0, "shape": "io"},
                    ],
                    "snap_first": True,
                },
                "vibrato": {"length": 0.0, "period": 175.0, "depth": 25.0, "in": 10.0, "out": 10.0, "shift": 0.0, "drift": 0.0},
                "phoneme_expressions": [],
                "phoneme_overrides": [],
            },
        )
        previous = note

    document: dict[str, object] = {
        "name": title_text,
        "comment": "",
        "output_dir": "Vocal",
        "cache_dir": "UCache",
        "ustx_version": 0.6,
        "resolution": ppq,
        "bpm": bpm_value,
        "beat_per_bar": numerator,
        "beat_unit": denominator,
        "time_signatures": [{"bar_position": 0, "beat_per_bar": numerator, "beat_unit": denominator}],
        "tempos": [{"position": 0, "bpm": bpm_value}],
        "expressions": _ustx_expressions(),
        "tracks": [
            {
                "phonemizer": "OpenUtau.Core.DefaultPhonemizer",
                "mute": False,
                "solo": False,
                "volume": 0.0,
                "track_name": title_text,
            },
        ],
        "voice_parts": [
            {
                "name": title_text,
                "comment": "",
                "track_no": 0,
                "position": 0,
                "notes": ustx_notes,
                "curves": [],
            },
        ],
        "wave_parts": [],
    }
    return _write_utf8(output, _dump_yaml_or_json(document))


def export_legacy_ust(
    path: str | Path,
    notes: Iterable[NoteEvent],
    bpm: float,
    time_signature: str = "4/4",
    ppq: int = _STANDARD_PPQ,
    use_quantized: bool = True,
    include_lyrics: bool = True,
    title: str = "Vocal",
) -> bool:
    """Export a classic Shift-JIS UST, returning False if text is not CP932-safe."""

    output = Path(path)
    bpm_value, _numerator, _denominator, _ = _validated_settings(bpm, time_signature, ppq)
    prepared = _prepare_notes(notes, use_quantized)
    title_text = _clean_text(title, "Vocal")
    lines = [
        "[#VERSION]",
        "UST Version1.2",
        "[#SETTING]",
        f"Tempo={bpm_value:.2f}",
        "Tracks=1",
        f"ProjectName={title_text}",
        "Mode2=True",
    ]
    section_number = 0
    tick_position = 0

    def append_section(length: int, lyric: str, key: int) -> None:
        nonlocal section_number
        if length <= 0:
            return
        lines.extend(
            [
                f"[#{section_number:04d}]",
                f"Length={length}",
                f"Lyric={lyric}",
                f"NoteNum={key}",
                "PreUtterance=",
            ],
        )
        section_number += 1

    for note in prepared:
        note_start = _scaled_tick(note.start, ppq, _STANDARD_PPQ)
        note_end = max(note_start + 1, _scaled_tick(note.end, ppq, _STANDARD_PPQ))
        if note_start > tick_position:
            append_section(note_start - tick_position, "R", 60)
        append_section(note_end - note_start, _lyric(note, "ust", include_lyrics), note.key)
        tick_position = note_end
    lines.append("[#TRACKEND]")
    text = "\r\n".join(lines) + "\r\n"
    try:
        encoded = text.encode("cp932", errors="strict")
    except UnicodeEncodeError:
        return False
    _write_bytes(output, encoded)
    return True


def _svp_curve() -> dict[str, object]:
    return {"mode": "cubic", "points": []}


def export_svp(
    path: str | Path,
    notes: Iterable[NoteEvent],
    bpm: float,
    time_signature: str = "4/4",
    ppq: int = _STANDARD_PPQ,
    use_quantized: bool = True,
    include_lyrics: bool = True,
    title: str = "Vocal",
) -> Path:
    """Export a Synthesizer V 1-compatible SVP that Synthesizer V 2 can migrate."""

    output = Path(path)
    bpm_value, numerator, denominator, _ = _validated_settings(bpm, time_signature, ppq)
    prepared = _prepare_notes(notes, use_quantized)
    title_text = _clean_text(title, "Vocal")
    group_id = str(uuid.uuid4())

    svp_notes = [
        {
            "onset": int(math.floor(note.start * _SV_QUARTER_BLICKS / ppq + 0.5)),
            "duration": max(1, int(math.floor((note.end - note.start) * _SV_QUARTER_BLICKS / ppq + 0.5))),
            "lyrics": _lyric(note, "svp", include_lyrics),
            # NoteEvent currently carries lyrics but no explicit phoneme field.
            "phonemes": "",
            "pitch": note.key,
            "attributes": {},
        }
        for note in prepared
    ]
    parameters = {
        "pitchDelta": _svp_curve(),
        "vibratoEnv": _svp_curve(),
        "loudness": _svp_curve(),
        "tension": _svp_curve(),
        "breathiness": _svp_curve(),
        "voicing": _svp_curve(),
        "gender": _svp_curve(),
    }
    document = {
        "version": 113,
        "time": {
            "meter": [{"index": 0, "numerator": numerator, "denominator": denominator}],
            "tempo": [{"position": 0, "bpm": bpm_value}],
        },
        "library": [],
        "tracks": [
            {
                "name": title_text,
                "dispColor": "ff7db235",
                "dispOrder": 0,
                "renderEnabled": False,
                "mixer": {"gainDecibel": 0.0, "pan": 0.0, "mute": False, "solo": False, "display": True},
                "mainGroup": {"name": "main", "uuid": group_id, "parameters": parameters, "notes": svp_notes},
                "mainRef": {
                    "groupID": group_id,
                    "blickOffset": 0,
                    "pitchOffset": 0,
                    "isInstrumental": False,
                    "database": {"name": "", "language": "", "phoneset": ""},
                    "audio": {"filename": "", "duration": 0.0},
                    "dictionary": "",
                    "voice": {},
                },
                "groups": [],
            },
        ],
        "renderConfig": {
            "destination": "./",
            "filename": title_text,
            "numChannels": 1,
            "aspirationFormat": "noAspiration",
            "bitDepth": 16,
            "sampleRate": 44100,
            "exportMixDown": True,
        },
    }
    return _write_utf8(output, json.dumps(document, ensure_ascii=False, indent=2) + "\n")


def export_ufdata(
    path: str | Path,
    notes: Iterable[NoteEvent],
    bpm: float,
    time_signature: str = "4/4",
    ppq: int = _STANDARD_PPQ,
    use_quantized: bool = True,
    include_lyrics: bool = True,
    title: str = "Vocal",
) -> Path:
    """Export UtaFormatix Data v1 for direct import into ACE Studio."""

    output = Path(path)
    bpm_value, numerator, denominator, _ = _validated_settings(bpm, time_signature, ppq)
    prepared = _prepare_notes(notes, use_quantized)
    title_text = _clean_text(title, "Vocal")
    serialized_notes = []
    for note in prepared:
        tick_on = _scaled_tick(note.start, ppq, _STANDARD_PPQ)
        tick_off = max(tick_on + 1, _scaled_tick(note.end, ppq, _STANDARD_PPQ))
        serialized_notes.append(
            {
                "key": note.key,
                "tickOn": tick_on,
                "tickOff": tick_off,
                "lyric": _lyric(note, "ufdata", include_lyrics),
                "phoneme": None,
            },
        )
    document = {
        "formatVersion": 1,
        "project": {
            "name": title_text,
            "tracks": [{"name": title_text, "notes": serialized_notes}],
            "timeSignatures": [{"measurePosition": 0, "numerator": numerator, "denominator": denominator}],
            "tempos": [{"tickPosition": 0, "bpm": bpm_value}],
            "measurePrefix": 0,
        },
    }
    return _write_utf8(output, json.dumps(document, ensure_ascii=False, indent=2) + "\n")


def export_notes_csv(path: str | Path, notes: Iterable[NoteEvent]) -> Path:
    """Export the complete raw and quantized NoteEvent table as UTF-8 CSV."""

    output = Path(path)
    _ensure_parent(output)
    fieldnames = [
        "id",
        "start_sec",
        "end_sec",
        "duration_sec",
        "pitch_midi",
        "pitch_name",
        "velocity",
        "raw_start_tick",
        "raw_end_tick",
        "start_tick",
        "end_tick",
        "lyric",
        "is_slur",
        "source",
        "confidence",
    ]
    ordered = sorted(notes, key=lambda note: (note.start_sec, note.end_sec, note.pitch_midi, note.id))
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for note in ordered:
            writer.writerow(
                {
                    "id": note.id,
                    "start_sec": f"{note.start_sec:.6f}",
                    "end_sec": f"{note.end_sec:.6f}",
                    "duration_sec": f"{note.duration_sec:.6f}",
                    "pitch_midi": f"{note.pitch_midi:.6f}",
                    "pitch_name": note.pitch_name,
                    "velocity": note.velocity,
                    "raw_start_tick": note.raw_start_tick,
                    "raw_end_tick": note.raw_end_tick,
                    "start_tick": note.start_tick,
                    "end_tick": note.end_tick,
                    "lyric": note.lyric,
                    "is_slur": "true" if note.is_slur else "false",
                    "source": note.source,
                    "confidence": "" if note.confidence is None else f"{note.confidence:.6f}",
                },
            )
    return output


__all__ = [
    "export_legacy_ust",
    "export_midi",
    "export_notes_csv",
    "export_svp",
    "export_ufdata",
    "export_ustx",
]
