from __future__ import annotations

import json
import importlib.util
import os
import shutil
import tempfile
from copy import deepcopy
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config.json"


DEFAULT_CONFIG: dict[str, Any] = {
    "server": {"host": "127.0.0.1", "port": 17835, "open_browser": True},
    "paths": {
        "output_root": "outputs",
        "ffmpeg": "",
        "game_repo": "references/GAME-main",
        "game_model": "",
        "game_onnx_dir": "models/game/GAME-1.0.3-medium-onnx",
        "qwen_aligner_model": "models/alignment/Qwen3-ForcedAligner-0.6B",
        "basic_pitch_repo": "references/basic-pitch-main",
        "basic_pitch_model": "references/basic-pitch-main/basic_pitch/saved_models/icassp_2022/nmp.onnx",
        "audio_separator": "",
        "separation_model_dir": "models/separation-kim",
    },
    "audio": {"sample_rate": 44100, "channels": 2},
    "separation": {
        "backend": "auto",
        "model_filename": "MelBandRoformer.ckpt",
        "allow_model_download": False,
        "dsp_fallback": False,
    },
    "transcription": {
        "backend": "auto",
        "language": "zh",
        "allow_general_fallback": False,
        "minimum_note_ms": 100,
        "minimum_frequency": 82.0,
        "maximum_frequency": 1100.0,
        "minimum_pitch_midi": 36,
        "maximum_pitch_midi": 96,
        "maximum_notes_per_second": 8.0,
        "game_boundary_threshold": 0.2,
        "game_boundary_radius_sec": 0.02,
        "game_presence_threshold": 0.2,
        "game_d3pm_steps": 8,
        "game_max_segment_seconds": 20,
        "game_min_segment_seconds": 5,
        "silence_threshold_db": -40.0,
        "basic_pitch_onset_threshold": 0.5,
        "basic_pitch_frame_threshold": 0.3,
    },
    "beat": {
        "quantize_grid": "1/16",
        "time_signature": "4/4",
        "preview_seconds": 18,
        "preview_vocal_lead_seconds": 2.0,
    },
    "lyrics": {"language": "auto", "fill_extra_notes_with": "-"},
    "alignment": {
        "enabled": True,
        "minimum_text_coverage": 0.8,
        "single_pass_seconds": 90,
        "chunk_seconds": 45,
        "timeout_seconds": 300,
        "heartbeat_seconds": 10,
        "global_audio_padding_seconds": 1.0,
        "audio_padding_seconds": 0.35,
        "minimum_split_ms": 45,
        "minimum_token_ms": 80,
        "attach_tolerance_ms": 180,
        "phrase_gap_seconds": 0.25,
    },
    "export": {"ppq": 480, "always_copy_stems": True},
}


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge(result[key], value)
        else:
            result[key] = value
    return result


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    if not path.exists():
        return deepcopy(DEFAULT_CONFIG)
    try:
        supplied = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"配置文件无法读取：{path}（{exc}）") from exc
    return _merge(DEFAULT_CONFIG, supplied)


def save_config(config: dict[str, Any], path: Path = CONFIG_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".config-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(config, ensure_ascii=False, indent=2) + "\n")
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def resolve_path(value: str | os.PathLike[str] | None) -> Path | None:
    if not value:
        return None
    path = Path(value).expanduser()
    return path if path.is_absolute() else (ROOT / path).resolve()


def output_root(config: dict[str, Any]) -> Path:
    return resolve_path(config["paths"]["output_root"]) or (ROOT / "outputs")


def find_executable(configured: str, names: tuple[str, ...]) -> str | None:
    if configured:
        candidate = resolve_path(configured)
        if candidate and candidate.is_file():
            return str(candidate)
        found = shutil.which(configured)
        if found:
            return found
    for name in names:
        if found := shutil.which(name):
            return found
    return None


def public_settings(config: dict[str, Any]) -> dict[str, Any]:
    """Return non-sensitive capability information for the local UI."""
    paths = config["paths"]
    game_repo = resolve_path(paths.get("game_repo"))
    game_model = resolve_path(paths.get("game_model"))
    game_onnx = resolve_path(paths.get("game_onnx_dir"))
    bp_repo = resolve_path(paths.get("basic_pitch_repo"))
    bp_model = resolve_path(paths.get("basic_pitch_model"))
    separation_dir = resolve_path(paths.get("separation_model_dir"))
    alignment_dir = resolve_path(paths.get("qwen_aligner_model"))
    separation_name = str(config.get("separation", {}).get("model_filename", "") or "")
    # Presence is a lightweight UI check; installers and the checkpoint loader
    # perform SHA-256 verification before marking or loading model files.
    catalog = json.loads((ROOT / "scripts" / "model_catalog.json").read_text(encoding="utf-8"))
    profile = catalog["separation"] if separation_name == catalog["separation"]["model_filename"] else catalog["separation_legacy"]
    def has_files(directory, names):
        return bool(directory and all((directory / name).is_file() and (directory / name).stat().st_size > 0 for name in names))

    separation_ready = bool(
        separation_dir
        and separation_name
        and has_files(separation_dir, profile["files"])
        and (separation_dir / "model_manifest.json").is_file()
    )
    game_ready = bool(
        game_onnx
        and all((game_onnx / name).is_file() for name in (
            "config.json", "encoder.onnx", "segmenter.onnx", "estimator.onnx", "bd2dur.onnx"
        ))
    ) or bool(game_repo and (game_repo / "infer.py").exists() and game_model and game_model.exists())
    alignment_enabled = bool(config.get("alignment", {}).get("enabled", False))
    alignment_ready = has_files(alignment_dir, catalog["alignment"]["files"])
    separator_available = bool(importlib.util.find_spec("audio_separator") and importlib.util.find_spec("torch"))
    alignment_available = bool(importlib.util.find_spec("qwen_asr"))
    runtime_ready = separator_available and bool(importlib.util.find_spec("onnxruntime")) and (not alignment_enabled or alignment_available)
    return {
        "output_root": str(output_root(config)),
        "product_ready": runtime_ready and separation_ready and game_ready and (not alignment_enabled or alignment_ready),
        "capabilities": {
            "game": game_ready,
            "basic_pitch": bool(bp_repo and bp_repo.exists() and bp_model and bp_model.exists()),
            "audio_separator": separator_available,
            "separation_model": separation_ready,
            "lyric_alignment": alignment_ready and alignment_available,
        },
    }
