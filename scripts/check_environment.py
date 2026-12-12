from __future__ import annotations

import importlib.util
import json
import platform
import sys
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path

if __package__:
    from ._bootstrap import ROOT
else:
    from _bootstrap import ROOT


def can_reuse_core(requirements: Path, environment: Path) -> bool:
    """Check pins, dependencies and selected extras locally before falling back to setup."""
    try:
        from packaging.requirements import Requirement

        lines = requirements.read_text(encoding="utf-8-sig").splitlines()
        pending = [Requirement(line) for line in lines if line.strip() and not line.lstrip().startswith("#")]
        checked = set()
        if not pending:
            return False
        while pending:
            req = pending.pop()
            package = distribution(req.name)
            if (req.url or not req.specifier.contains(package.version, prereleases=True)
                    or not Path(package.locate_file("")).resolve().is_relative_to(environment.resolve())):
                return False
            key = (req.name.lower(), frozenset(req.extras))
            if key in checked:
                continue
            checked.add(key)
            for item in package.requires or ():
                child = Requirement(item)
                if not child.marker or any(child.marker.evaluate({"extra": extra}) for extra in req.extras | {""}):
                    pending.append(child)
        return True
    except (ImportError, OSError, ValueError, PackageNotFoundError):
        return False


def main() -> int:
    if "--reuse-core" in sys.argv:
        env = (ROOT / ".venv").resolve()
        if (Path(sys.prefix).resolve() != env or Path(sys.base_prefix).resolve() != (ROOT / "tools/python").resolve()
                or sys.version_info[:2] != (3, 12) or not can_reuse_core(ROOT / "requirements.txt", env)):
            return 1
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
