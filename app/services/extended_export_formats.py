from __future__ import annotations

import copy
import json
import math
import struct
import uuid
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Iterable

from app.models import NoteEvent
from app.services.export_formats import (
    _STANDARD_PPQ,
    _clean_text,
    _lyric,
    _meta_event,
    _midi_track,
    _prepare_notes,
    _scaled_tick,
    _validated_settings,
    _write_bytes,
    _write_utf8,
)
from app.services.value_tree import (
    ValueTree,
    binary,
    double,
    dump_value_tree,
    integer,
    parse_value_tree,
    string,
)


_ASSETS = Path(__file__).resolve().parents[1] / "assets"
_SV_QUARTER_BLICKS = 705_600_000


def _asset_text(name: str) -> str:
    return (_ASSETS / name).read_text(encoding="utf-8")


def export_vpr(
    path: str | Path,
    notes: Iterable[NoteEvent],
    bpm: float,
    time_signature: str = "4/4",
    ppq: int = _STANDARD_PPQ,
    use_quantized: bool = True,
    include_lyrics: bool = True,
    title: str = "Vocal",
) -> Path:
    """Export a VOCALOID 5/6 VPR archive based on UtaFormatix's clean template."""

    output = Path(path)
    bpm_value, numerator, denominator, _ = _validated_settings(bpm, time_signature, ppq)
    prepared = _prepare_notes(notes, use_quantized)
    title_text = _clean_text(title, "Vocal")
    document = json.loads(_asset_text("template.vprjson"))
    track_template = document["tracks"][0]
    part_template = track_template["parts"][0]
    note_template = part_template["notes"][0]
    serialized = []
    for note in prepared:
        start = _scaled_tick(note.start, ppq, _STANDARD_PPQ)
        end = max(start + 1, _scaled_tick(note.end, ppq, _STANDARD_PPQ))
        item = copy.deepcopy(note_template)
        item.update(
            {
                "pos": start,
                "duration": end - start,
                "number": note.key,
                "lyric": _lyric(note, "vpr", include_lyrics),
                "phoneme": "a",
                "isProtected": False,
                "velocity": note.velocity,
            }
        )
        serialized.append(item)
    end_tick = max((item["pos"] + item["duration"] for item in serialized), default=1)
    part = copy.deepcopy(part_template)
    part.update({"pos": 0, "duration": end_tick, "notes": serialized})
    track = copy.deepcopy(track_template)
    track.update({"name": title_text, "parts": [part]})
    document["title"] = title_text
    document["tracks"] = [track]
    document["masterTrack"]["tempo"]["events"] = [{"pos": 0, "value": round(bpm_value * 100)}]
    document["masterTrack"]["timeSig"]["events"] = [
        {"bar": 0, "numer": numerator, "denom": denominator}
    ]
    document["masterTrack"]["loop"].update({"begin": 0, "end": end_tick})
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "Project/sequence.json",
            json.dumps(document, ensure_ascii=False, separators=(",", ":")),
        )
    return output


def _first_local(root: ET.Element, name: str) -> ET.Element:
    return next(element for element in root.iter() if element.tag.rsplit("}", 1)[-1] == name)


def _children_local(root: ET.Element, name: str) -> list[ET.Element]:
    return [element for element in list(root) if element.tag.rsplit("}", 1)[-1] == name]


def export_vsqx(
    path: str | Path,
    notes: Iterable[NoteEvent],
    bpm: float,
    time_signature: str = "4/4",
    ppq: int = _STANDARD_PPQ,
    use_quantized: bool = True,
    include_lyrics: bool = True,
    title: str = "Vocal",
) -> Path:
    """Export a Unicode VOCALOID 4 VSQX project."""

    output = Path(path)
    bpm_value, numerator, denominator, _ = _validated_settings(bpm, time_signature, ppq)
    prepared = _prepare_notes(notes, use_quantized)
    title_text = _clean_text(title, "Vocal")
    root = ET.fromstring(_asset_text("template.vsqx"))
    namespace = root.tag[1:].split("}", 1)[0]
    ET.register_namespace("", namespace)
    _first_local(root, "seqName").text = title_text
    _first_local(root, "preMeasure").text = "1"
    _first_local(root, "nu").text = str(numerator)
    _first_local(root, "de").text = str(denominator)
    _first_local(root, "tempo").find(f"{{{namespace}}}v").text = str(round(bpm_value * 100))
    track = _first_local(root, "vsTrack")
    _first_local(track, "name").text = title_text
    part = _first_local(track, "vsPart")
    ticks_per_measure = round(numerator * _STANDARD_PPQ * 4 / denominator)
    _first_local(part, "t").text = str(ticks_per_measure)
    note_template = _first_local(part, "note")
    for item in _children_local(part, "note"):
        part.remove(item)
    end_tick = 1
    plane = _first_local(part, "plane")
    for note in prepared:
        start = _scaled_tick(note.start, ppq, _STANDARD_PPQ)
        end = max(start + 1, _scaled_tick(note.end, ppq, _STANDARD_PPQ))
        item = copy.deepcopy(note_template)
        _first_local(item, "t").text = str(start)
        _first_local(item, "dur").text = str(end - start)
        _first_local(item, "n").text = str(note.key)
        _first_local(item, "v").text = str(note.velocity)
        _first_local(item, "y").text = _lyric(note, "vsqx", include_lyrics)
        _first_local(item, "p").text = "a"
        part.insert(list(part).index(plane), item)
        end_tick = max(end_tick, end)
    _first_local(part, "playTime").text = str(end_tick)
    output.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(output, encoding="utf-8", xml_declaration=True)
    return output


def export_vsq_midi(
    path: str | Path,
    notes: Iterable[NoteEvent],
    bpm: float,
    time_signature: str = "4/4",
    ppq: int = _STANDARD_PPQ,
    use_quantized: bool = True,
    include_lyrics: bool = True,
    title: str = "Vocal",
) -> bool:
    """Export the legacy Shift-JIS VSQ/VOCALOID-MIDI container."""

    output = Path(path)
    bpm_value, numerator, denominator, denominator_power = _validated_settings(bpm, time_signature, ppq)
    prepared = _prepare_notes(notes, use_quantized)
    title_text = _clean_text(title, "Vocal")
    try:
        title_bytes = title_text.encode("cp932")
    except UnicodeEncodeError:
        title_text, title_bytes = "Vocal", b"Vocal"
    prefix = round(numerator * _STANDARD_PPQ * 4 / denominator)
    note_sections: list[str] = []
    lyric_sections: list[str] = []
    event_lines = ["0=ID#0000"]
    end_tick = prefix
    for index, note in enumerate(prepared, 1):
        start = _scaled_tick(note.start, ppq, _STANDARD_PPQ)
        end = max(start + 1, _scaled_tick(note.end, ppq, _STANDARD_PPQ))
        key = f"{index:04d}"
        lyric = _lyric(note, "vsq", include_lyrics)
        event_lines.append(f"{start + prefix}=ID#{key}")
        note_sections.extend(
            [
                f"[ID#{key}]", "Type=Anote", f"Length={end - start}", f"Note#={note.key}",
                "Dynamics=64", "PMBendDepth=0", "PMBendLength=0", "PMbPortamentoUse=0",
                "DEMdecGainRate=0", "DEMaccent=0", f"LyricHandle=h#{key}",
            ]
        )
        lyric_sections.extend([f"[h#{key}]", f'L0="{lyric}","a",0.000000,64,0'])
        end_tick = max(end_tick, end + prefix)
    event_lines.append(f"{end_tick}=EOS")
    text = "\n".join(
        [
            "[Common]", "Version=DSB301", f"Name={title_text}", "Color=181,162,123",
            "DynamicsMode=1", "PlayMode=1", "[Master]", "PreMeasure=1", "[Mixer]",
            "MasterFeder=0", "MasterPanpot=0", "MasterMute=0", "OutputMode=0", "Tracks=1",
            "Feder0=0", "Panpot0=0", "Mute0=0", "Solo0=0", "[EventList]", *event_lines,
            "[ID#0000]", "Type=Singer", "IconHandle=h#0000", *note_sections, "[h#0000]",
            "IconID=$07010000", "IDS=Miku", "Original=0", "Caption=", "Length=1",
            "Language=0", "Program=0", *lyric_sections,
        ]
    )
    try:
        text_bytes = text.encode("cp932", errors="strict")
    except UnicodeEncodeError:
        return False
    master_events = [
        (0, -3, 0, _meta_event(0x03, b"Master Track")),
        (0, -2, 1, _meta_event(0x58, bytes((numerator, denominator_power, 0x18, 0x08)))),
        (0, -1, 2, _meta_event(0x51, round(60_000_000 / bpm_value).to_bytes(3, "big"))),
    ]
    vocal_events: list[tuple[int, int, int, bytes]] = [(0, -3, 0, _meta_event(0x03, title_bytes))]
    for index, offset in enumerate(range(0, len(text_bytes), 117)):
        payload = f"DM:{index:04d}:".encode("ascii") + text_bytes[offset:offset + 117]
        vocal_events.append((0, 0, index + 1, _meta_event(0x01, payload)))
    header = b"MThd" + struct.pack(">IHHH", 6, 1, 2, _STANDARD_PPQ)
    _write_bytes(output, header + _midi_track(master_events) + _midi_track(vocal_events))
    return True


def export_ccs(
    path: str | Path,
    notes: Iterable[NoteEvent],
    bpm: float,
    time_signature: str = "4/4",
    ppq: int = _STANDARD_PPQ,
    use_quantized: bool = True,
    include_lyrics: bool = True,
    title: str = "Vocal",
    language: str = "ja",
) -> Path:
    """Export a CeVIO CCS song project."""

    output = Path(path)
    bpm_value, numerator, denominator, _ = _validated_settings(bpm, time_signature, ppq)
    prepared = _prepare_notes(notes, use_quantized)
    root = ET.fromstring(_asset_text("template.ccs"))
    units, groups = _first_local(root, "Units"), _first_local(root, "Groups")
    unit, group = copy.deepcopy(list(units)[0]), copy.deepcopy(list(groups)[0])
    units.clear()
    groups.clear()
    identifier = str(uuid.uuid4())
    title_text = _clean_text(title, "Vocal")
    unit.set("Group", identifier)
    group.set("Id", identifier)
    group.set("Name", title_text)
    language_name = {"en": "English", "zh": "Chinese", "ja": "Japanese"}.get(language, "Japanese")
    unit.set("Language", language_name)
    group.set("Language", language_name)
    sound = _first_local(unit, "Sound")
    sound.set("Tempo", f"{bpm_value:.2f}")
    beat = _first_local(unit, "Time")
    beat.set("Beats", str(numerator))
    beat.set("BeatType", str(denominator))
    score = _first_local(unit, "Score")
    prefix = round(numerator * _STANDARD_PPQ * 4 / denominator) * 2
    for note in prepared:
        start = _scaled_tick(note.start, ppq, _STANDARD_PPQ)
        end = max(start + 1, _scaled_tick(note.end, ppq, _STANDARD_PPQ))
        ET.SubElement(
            score,
            "Note",
            {
                "Clock": str(start * 2 + prefix),
                "PitchStep": str(note.key % 12),
                "PitchOctave": str(note.key // 12 - 1),
                "Duration": str((end - start) * 2),
                "Lyric": _lyric(note, "ccs", include_lyrics),
            },
        )
    units.append(unit)
    groups.append(group)
    _first_local(root, "SoundSetting").set("Tempo", f"{bpm_value:.2f}")
    _first_local(root, "SoundSetting").set("Rhythm", f"{numerator}/{denominator}")
    output.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(output, encoding="utf-8", xml_declaration=True)
    return output


def export_s5p(
    path: str | Path,
    notes: Iterable[NoteEvent],
    bpm: float,
    time_signature: str = "4/4",
    ppq: int = _STANDARD_PPQ,
    use_quantized: bool = True,
    include_lyrics: bool = True,
    title: str = "Vocal",
) -> Path:
    output = Path(path)
    bpm_value, numerator, denominator, _ = _validated_settings(bpm, time_signature, ppq)
    prepared = _prepare_notes(notes, use_quantized)
    document = json.loads(_asset_text("template.s5p"))
    track = document["tracks"][0]
    track["name"] = _clean_text(title, "Vocal")
    track["notes"] = [
        {
            "onset": round(note.start * _SV_QUARTER_BLICKS / ppq),
            "duration": max(1, round((note.end - note.start) * _SV_QUARTER_BLICKS / ppq)),
            "lyric": _lyric(note, "s5p", include_lyrics),
            "comment": "",
            "pitch": note.key,
        }
        for note in prepared
    ]
    document["meter"] = [{"measure": 0, "beatPerMeasure": numerator, "beatGranularity": denominator}]
    document["tempo"] = [{"position": 0, "beatPerMinute": bpm_value}]
    return _write_utf8(output, json.dumps(document, ensure_ascii=False, indent=2) + "\n")


_PITCH_NAMES = (("C", 0), ("C", 1), ("D", 0), ("D", 1), ("E", 0), ("F", 0),
                ("F", 1), ("G", 0), ("G", 1), ("A", 0), ("A", 1), ("B", 0))


def export_musicxml(
    path: str | Path,
    notes: Iterable[NoteEvent],
    bpm: float,
    time_signature: str = "4/4",
    ppq: int = _STANDARD_PPQ,
    use_quantized: bool = True,
    include_lyrics: bool = True,
    title: str = "Vocal",
) -> Path:
    """Export monophonic MusicXML with rests, bar splits, ties and lyrics."""

    output = Path(path)
    bpm_value, numerator, denominator, _ = _validated_settings(bpm, time_signature, ppq)
    prepared = _prepare_notes(notes, use_quantized)
    scaled = []
    for note in prepared:
        start = _scaled_tick(note.start, ppq, _STANDARD_PPQ)
        end = max(start + 1, _scaled_tick(note.end, ppq, _STANDARD_PPQ))
        scaled.append((note, start, end))
    root = ET.Element("score-partwise", {"version": "3.1"})
    work = ET.SubElement(root, "work")
    ET.SubElement(work, "work-title").text = _clean_text(title, "Vocal")
    part_list = ET.SubElement(root, "part-list")
    score_part = ET.SubElement(part_list, "score-part", {"id": "P1"})
    ET.SubElement(score_part, "part-name").text = "Vocal"
    part = ET.SubElement(root, "part", {"id": "P1"})
    measure_ticks = round(numerator * _STANDARD_PPQ * 4 / denominator)
    last_tick = max((end for _, _, end in scaled), default=measure_ticks)
    measure_count = max(1, math.ceil(last_tick / measure_ticks))
    for measure_index in range(measure_count):
        measure_start = measure_index * measure_ticks
        measure_end = measure_start + measure_ticks
        measure = ET.SubElement(part, "measure", {"number": str(measure_index + 1)})
        if measure_index == 0:
            attributes = ET.SubElement(measure, "attributes")
            ET.SubElement(attributes, "divisions").text = str(_STANDARD_PPQ)
            time_node = ET.SubElement(attributes, "time")
            ET.SubElement(time_node, "beats").text = str(numerator)
            ET.SubElement(time_node, "beat-type").text = str(denominator)
            direction = ET.SubElement(measure, "direction", {"placement": "above"})
            dtype = ET.SubElement(direction, "direction-type")
            metronome = ET.SubElement(dtype, "metronome")
            ET.SubElement(metronome, "beat-unit").text = "quarter"
            ET.SubElement(metronome, "per-minute").text = f"{bpm_value:g}"
            ET.SubElement(direction, "sound", {"tempo": f"{bpm_value:g}"})
        cursor = measure_start
        for note, start, end in scaled:
            seg_start, seg_end = max(start, measure_start), min(end, measure_end)
            if seg_end <= seg_start:
                continue
            if seg_start > cursor:
                rest = ET.SubElement(measure, "note")
                ET.SubElement(rest, "rest")
                ET.SubElement(rest, "duration").text = str(seg_start - cursor)
            node = ET.SubElement(measure, "note")
            pitch = ET.SubElement(node, "pitch")
            step, alter = _PITCH_NAMES[note.key % 12]
            ET.SubElement(pitch, "step").text = step
            if alter:
                ET.SubElement(pitch, "alter").text = str(alter)
            ET.SubElement(pitch, "octave").text = str(note.key // 12 - 1)
            ET.SubElement(node, "duration").text = str(seg_end - seg_start)
            if start < seg_start:
                ET.SubElement(node, "tie", {"type": "stop"})
            if end > seg_end:
                ET.SubElement(node, "tie", {"type": "start"})
            if include_lyrics and seg_start == start:
                lyric = ET.SubElement(node, "lyric")
                ET.SubElement(lyric, "syllabic").text = "single"
                ET.SubElement(lyric, "text").text = _lyric(note, "musicxml", True)
            cursor = max(cursor, seg_end)
        if cursor < measure_end:
            rest = ET.SubElement(measure, "note")
            ET.SubElement(rest, "rest")
            ET.SubElement(rest, "duration").text = str(measure_end - cursor)
    output.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(output, encoding="utf-8", xml_declaration=True)
    return output


def export_dv(
    path: str | Path,
    notes: Iterable[NoteEvent],
    bpm: float,
    time_signature: str = "4/4",
    ppq: int = _STANDARD_PPQ,
    use_quantized: bool = True,
    include_lyrics: bool = True,
    title: str = "Vocal",
) -> Path:
    """Export DeepVocal DV using the open-source dvfile encoder."""

    import numpy as np
    from dvfile import Dvfile, Dvnote, Dvsegment, Dvtrack

    output = Path(path)
    bpm_value, numerator, denominator, _ = _validated_settings(bpm, time_signature, ppq)
    prepared = _prepare_notes(notes, use_quantized)
    serialized = []
    for note in prepared:
        start = _scaled_tick(note.start, ppq, _STANDARD_PPQ)
        end = max(start + 1, _scaled_tick(note.end, ppq, _STANDARD_PPQ))
        lyric = _lyric(note, "dv", include_lyrics)
        serialized.append(Dvnote(start, end - start, note.key, lyric, lyric))
    segment_length = max((item.start + item.length for item in serialized), default=1920)
    prefix = round(numerator * _STANDARD_PPQ * 4 / denominator) * 4
    segment = Dvsegment(prefix, max(1920, segment_length), _clean_text(title, "Vocal"), note=serialized)
    project = Dvfile(
        tempo=[(0, bpm_value)],
        # dvfile 0.2 serializes NumPy's native integer width verbatim. Supplying
        # int32 keeps the DeepVocal binary layout at the required 12 bytes/event.
        beats=[np.asarray((-3, numerator, denominator), dtype="<i4")],
        track=[Dvtrack(_clean_text(title, "Vocal"), [segment])],
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    project.save(str(output))
    return output


def export_tssln(
    path: str | Path,
    notes: Iterable[NoteEvent],
    bpm: float,
    time_signature: str = "4/4",
    ppq: int = _STANDARD_PPQ,
    use_quantized: bool = True,
    include_lyrics: bool = True,
    title: str = "Vocal",
) -> Path:
    """Export a VoiSona TSSLN JUCE ValueTree project."""

    output = Path(path)
    bpm_value, numerator, denominator, _ = _validated_settings(bpm, time_signature, ppq)
    prepared = _prepare_notes(notes, use_quantized)
    template = bytes(json.loads(_asset_text("template.tssln.json")))
    root = parse_value_tree(template)
    tracks = root.child("Tracks")
    track = next(child for child in tracks.children if child.attributes["Type"].value == 0)
    tracks.children = [track]
    track.attributes["Name"] = string(_clean_text(title, "Vocal"))
    plugin = parse_value_tree(bytes(track.attributes["PluginData"].value))
    song = plugin.child("Song")
    song.child("Tempo").children = [ValueTree("Sound", attributes={"Clock": integer(0), "Tempo": double(bpm_value)})]  # type: ignore[arg-type]
    song.child("Beat").children = [
        ValueTree(
            "Time",
            attributes={"Clock": integer(0), "Beats": integer(numerator), "BeatType": integer(denominator)},  # type: ignore[arg-type]
        )
    ]
    score = song.child("Score")
    score.children = [child for child in score.children if child.type != "Note"]
    for note in prepared:
        start = _scaled_tick(note.start, ppq, _STANDARD_PPQ)
        end = max(start + 1, _scaled_tick(note.end, ppq, _STANDARD_PPQ))
        score.children.append(
            ValueTree(
                "Note",
                attributes={  # type: ignore[arg-type]
                    "PitchStep": integer(note.key % 12),
                    "PitchOctave": integer(note.key // 12 - 1),
                    "Lyric": string(_lyric(note, "tssln", include_lyrics)),
                    "Phoneme": string(""),
                    "Clock": integer(start * 2),
                    "Syllabic": integer(0),
                    "Duration": integer((end - start) * 2),
                },
            )
        )
    track.attributes["PluginData"] = binary(dump_value_tree(plugin))
    return _write_bytes(output, dump_value_tree(root))
