"""Install the reviewed AI runtime and models, reporting phases to the local UI."""
from __future__ import annotations

import argparse
import importlib.metadata
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

if __package__:
    from ._bootstrap import ROOT
else:
    from _bootstrap import ROOT


def phase(name: str) -> None:
    print("MIDIMIDI_PHASE " + json.dumps({"phase": name}), flush=True)


def run(*args: str) -> None:
    subprocess.run([sys.executable, "-u", *args], cwd=ROOT, check=True)


def installed(name: str) -> bool:
    try:
        importlib.metadata.version(name)
        return True
    except importlib.metadata.PackageNotFoundError:
        return False


def choose_device(requested: str) -> str:
    if requested != "auto":
        return requested
    executable = shutil.which("nvidia-smi")
    if executable:
        try:
            output = subprocess.check_output([executable], text=True, timeout=15, errors="replace")
            version = re.search(r"CUDA Version:\s*(\d+)", output)
            if version and int(version.group(1)) >= 13:
                return "cuda"
        except (OSError, subprocess.SubprocessError):
            pass
    return "cpu"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--accept-game-license", action="store_true")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    args = parser.parse_args()
    if not args.accept_game_license:
        parser.error("Read MODEL_TERMS.md and explicitly accept GAME's noncommercial terms before setup.")
    if sys.prefix == sys.base_prefix or not Path(sys.prefix).resolve().is_relative_to(ROOT):
        raise RuntimeError("Run this installer with the project's .venv Python; system environments are not modified.")
    device = choose_device(args.device)
    phase("runtime")
    print("MIDIMIDI_DEVICE " + device, flush=True)
    suffix = "+cu130" if device == "cuda" else "+cpu"
    try:
        torch_version = importlib.metadata.version("torch")
        vision_version = importlib.metadata.version("torchvision")
    except importlib.metadata.PackageNotFoundError:
        torch_version = vision_version = ""
    if torch_version != "2.13.0" + suffix or vision_version != "0.28.0" + suffix:
        index = "cu130" if device == "cuda" else "cpu"
        run("-m", "pip", "install", "--disable-pip-version-check", "torch==2.13.0" + suffix,
            "torchvision==0.28.0" + suffix, "--index-url", "https://download.pytorch.org/whl/" + index)
    requirement = "requirements-separation-gpu.txt" if device == "cuda" else "requirements-separation.txt"
    chosen_ort = "onnxruntime-gpu" if device == "cuda" else "onnxruntime"
    conflicting_ort = [name for name in ("onnxruntime", "onnxruntime-gpu", "onnxruntime-directml")
                       if name != chosen_ort and installed(name)]
    if conflicting_ort:
        # These wheels write the same import package. Repair the selected one
        # after uninstalling the others, including already mixed environments.
        run("-m", "pip", "uninstall", "-y", *conflicting_ort)
        run("-m", "pip", "install", "--disable-pip-version-check", "--force-reinstall", "--no-deps", chosen_ort + "==1.27.0")
    run("-m", "pip", "install", "--disable-pip-version-check", "-r", "requirements.txt", "-r", requirement,
        "-r", "requirements-alignment.txt")
    run("-m", "pip", "check")
    if device == "cuda":
        run("-c", "import torch; assert torch.cuda.is_available(), 'CUDA initialization failed; retry CPU mode.'")
    run("-c", "import onnxruntime, audio_separator, qwen_asr; assert 'CPUExecutionProvider' in onnxruntime.get_available_providers()")
    phase("separation")
    run(str(ROOT / "scripts" / "prepare_separation_model.py"))
    phase("game")
    run(str(ROOT / "scripts" / "prepare_game_model.py"), "--accept-game-license")
    phase("alignment")
    run(str(ROOT / "scripts" / "prepare_alignment_model.py"))
    phase("verify")
    from app.config import DEFAULT_CONFIG, public_settings
    if not public_settings(DEFAULT_CONFIG)["product_ready"]:
        raise RuntimeError("Model verification did not report a complete installation.")
    print("所有模型已经准备好。", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
