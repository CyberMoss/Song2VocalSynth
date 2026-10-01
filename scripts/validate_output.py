from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import wave
import zipfile
import xml.etree.ElementTree as ET
from array import array
from pathlib import Path
from typing import Any


if __package__:
    from . import _bootstrap
else:
    import _bootstrap


def wav_stats(path: Path) -> dict[str, float | int]:
    sum_squares = 0
    sample_count = 0
    with wave.open(str(path), "rb") as reader:
        if reader.getsampwidth() != 2:
            raise ValueError(f"{path.name} 不是 16-bit PCM")
        duration = reader.getnframes() / reader.getframerate()
        channels = reader.getnchannels()
        while frames := reader.readframes(65536):
            samples = array("h")
            samples.frombytes(frames)
            sum_squares += sum(value * value for value in samples)
            sample_count += len(samples)
    return {
        "duration_sec": round(duration, 6),
        "channels": channels,
        "rms": round(math.sqrt(sum_squares / max(1, sample_count)), 3),
    }


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def load_yaml(path: Path) -> dict[str, Any]:
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError("验证 USTX 需要 PyYAML") from exc
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    require(isinstance(value, dict), "USTX 根节点不是对象")
    return value


def validate(job_dir: Path) -> dict[str, Any]:
    exports = job_dir / "exports" if (job_dir / "exports").is_dir() else job_dir
    project_path = exports / "project.json"
    require(project_path.is_file(), "缺少 project.json")
    project = json.loads(project_path.read_text(encoding="utf-8"))
    expected_notes = len(project.get("notes", []))
    require(expected_notes > 0, "project.json 中没有音符")

    result: dict[str, Any] = {"exports": str(exports), "project_notes": expected_notes}
    audio = {}
    for name in ("vocals.wav", "instrumental.wav", "preview_click.wav"):
        path = exports / name
        require(path.is_file() and path.stat().st_size > 44, f"缺少有效的 {name}")
        audio[name] = wav_stats(path)
        require(audio[name]["rms"] > 0.1, f"{name} 是静音")
    require(
        abs(float(audio["vocals.wav"]["duration_sec"]) - float(audio["instrumental.wav"]["duration_sec"])) < 0.02,
        "人声与伴奏时长不一致",
    )
    result["audio"] = audio

    import mido

    midi = mido.MidiFile(exports / "lyric.mid", charset="utf-8")
    midi_note_count = sum(
        message.type == "note_on" and message.velocity > 0 for track in midi.tracks for message in track
    )
    lyric_count = sum(message.type == "lyrics" for track in midi.tracks for message in track)
    require(midi.type == 1 and midi.ticks_per_beat == 480, "MIDI 类型或 PPQ 不正确")
    require(midi_note_count == expected_notes, "MIDI 音符数与 project.json 不一致")
    require(lyric_count == expected_notes, "歌词 MIDI 的歌词事件数不正确")
    result["midi"] = {"type": midi.type, "ppq": midi.ticks_per_beat, "notes": midi_note_count, "lyrics": lyric_count}

    with (exports / "notes.csv").open("r", encoding="utf-8", newline="") as handle:
        csv_rows = list(csv.DictReader(handle))
    require(len(csv_rows) == expected_notes, "notes.csv 行数不正确")
    require(
        [row.get("lyric", "") for row in csv_rows] == [str(note.get("lyric", "")) for note in project["notes"]],
        "notes.csv 歌词与 project.json 不一致",
    )
    result["csv_rows"] = len(csv_rows)

    ustx_paths = list(exports.glob("*.ustx"))
    if ustx_paths:
        ustx = load_yaml(ustx_paths[0])
        ustx_notes = ustx["voice_parts"][0]["notes"]
        require(len(ustx_notes) == expected_notes, "USTX 音符数不正确")
        result["ustx_notes"] = len(ustx_notes)

    svp_paths = list(exports.glob("*.svp"))
    if svp_paths:
        svp = json.loads(svp_paths[0].read_text(encoding="utf-8"))
        svp_notes = svp["tracks"][0]["mainGroup"]["notes"]
        require(len(svp_notes) == expected_notes, "SVP 音符数不正确")
        result["svp_notes"] = len(svp_notes)

    ufdata_paths = list(exports.glob("*.ufdata"))
    if ufdata_paths:
        ufdata = json.loads(ufdata_paths[0].read_text(encoding="utf-8"))
        require(ufdata.get("formatVersion") == 1, "UFData 版本不正确")
        ace_notes = ufdata["project"]["tracks"][0]["notes"]
        require(len(ace_notes) == expected_notes, "UFData 音符数不正确")
        result["ufdata_notes"] = len(ace_notes)

    vpr_paths = list(exports.glob("*.vpr"))
    if vpr_paths:
        with zipfile.ZipFile(vpr_paths[0]) as archive:
            vpr = json.loads(archive.read("Project/sequence.json"))
        vpr_notes = vpr["tracks"][0]["parts"][0]["notes"]
        require(len(vpr_notes) == expected_notes, "VPR 音符数不正确")
        result["vpr_notes"] = len(vpr_notes)

    vsqx_paths = list(exports.glob("*.vsqx"))
    if vsqx_paths:
        root = ET.parse(vsqx_paths[0]).getroot()
        vsqx_notes = [element for element in root.iter() if element.tag.rsplit("}", 1)[-1] == "note"]
        require(len(vsqx_notes) == expected_notes, "VSQX 音符数不正确")
        result["vsqx_notes"] = len(vsqx_notes)

    s5p_paths = list(exports.glob("*.s5p"))
    if s5p_paths:
        s5p = json.loads(s5p_paths[0].read_text(encoding="utf-8"))
        s5p_notes = s5p["tracks"][0]["notes"]
        require(len(s5p_notes) == expected_notes, "S5P 音符数不正确")
        result["s5p_notes"] = len(s5p_notes)

    ccs_paths = list(exports.glob("*.ccs"))
    if ccs_paths:
        root = ET.parse(ccs_paths[0]).getroot()
        ccs_notes = list(root.iter("Note"))
        require(len(ccs_notes) == expected_notes, "CCS 音符数不正确")
        result["ccs_notes"] = len(ccs_notes)

    musicxml_paths = list(exports.glob("*.musicxml"))
    if musicxml_paths:
        root = ET.parse(musicxml_paths[0]).getroot()
        lyric_nodes = list(root.iter("lyric"))
        require(len(lyric_nodes) == expected_notes, "MusicXML 歌词音符数不正确")
        result["musicxml_lyric_notes"] = len(lyric_nodes)

    dv_paths = list(exports.glob("*.dv"))
    if dv_paths:
        from dvfile import opendv

        dv = opendv(str(dv_paths[0]))
        dv_notes = sum(len(segment.note) for track in dv.track for segment in track.segment)
        require(dv_notes == expected_notes, "DV 音符数不正确")
        result["dv_notes"] = dv_notes

    tssln_paths = list(exports.glob("*.tssln"))
    if tssln_paths:
        from app.services.value_tree import parse_value_tree

        tree = parse_value_tree(tssln_paths[0].read_bytes())
        track = tree.child("Tracks").children[0]
        plugin = parse_value_tree(bytes(track.attributes["PluginData"].value))
        tssln_notes = [child for child in plugin.child("Song").child("Score").children if child.type == "Note"]
        require(len(tssln_notes) == expected_notes, "TSSLN 音符数不正确")
        result["tssln_notes"] = len(tssln_notes)

    summary = project.get("summary", {})
    result["summary"] = {
        key: summary.get(key)
        for key in (
            "bpm",
            "first_beat_sec",
            "note_count",
            "lyric_token_count",
            "lyric_filled_count",
            "unmatched_lyric_count",
            "separation_backend",
            "transcription_backend",
        )
    }
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="验证 Midimidi 作业导出结构")
    parser.add_argument("job_dir", type=Path)
    args = parser.parse_args()
    print(json.dumps(validate(args.job_dir), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
