from __future__ import annotations

import importlib.util
import json
import platform
import sys
from pathlib import Path

import _bootstrap


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    checks = {
        "python": platform.python_version(),
        "fastapi": bool(importlib.util.find_spec("fastapi")),
        "uvicorn": bool(importlib.util.find_spec("uvicorn")),
        "librosa": bool(importlib.util.find_spec("librosa")),
        "soundfile": bool(importlib.util.find_spec("soundfile")),
        "onnxruntime": bool(importlib.util.find_spec("onnxruntime")),
        "dvfile": bool(importlib.util.find_spec("dvfile")),
        "export_templates": all(
            (ROOT / "app" / "assets" / name).is_file()
            for name in ("template.vprjson", "template.vsqx", "template.ccs", "template.s5p", "template.tssln.json", "template.musicxml")
        ),
        "basic_pitch_source": (ROOT / "references/basic-pitch-main/basic_pitch/inference.py").exists(),
        "basic_pitch_model": (
            ROOT / "references/basic-pitch-main/basic_pitch/saved_models/icassp_2022/nmp.onnx"
        ).exists(),
        "game_source": (ROOT / "references/GAME-main/infer.py").exists(),
        "game_model": all(
            (ROOT / "models/game/GAME-1.0.3-medium-onnx" / name).is_file()
            for name in ("config.json", "encoder.onnx", "segmenter.onnx", "estimator.onnx", "bd2dur.onnx")
        ),
        "lyric_alignment_model": (
            (ROOT / "models/alignment/model_manifest.json").is_file()
            and (ROOT / "models/alignment/Qwen3-ForcedAligner-0.6B/config.json").is_file()
        ),
        "separation_model": (
            (ROOT / "models/separation-kim/model_manifest.json").is_file()
            and (ROOT / "models/separation-kim/MelBandRoformer.ckpt").is_file()
        ),
    }
    required = ("fastapi", "uvicorn", "librosa", "soundfile", "dvfile", "export_templates")
    print(json.dumps(checks, ensure_ascii=False, indent=2))
    missing = [name for name in required if not checks[name]]
    if missing:
        print("基础环境缺少：" + "、".join(missing), file=sys.stderr)
        return 1
    if not checks["separation_model"]:
        print("提示：请打开网页，点击“下载并准备”安装默认分离模型。")
    if not checks["game_model"]:
        print("提示：尚未安装 GAME ONNX 模型；正式任务不会用通用乐器转写替代。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
