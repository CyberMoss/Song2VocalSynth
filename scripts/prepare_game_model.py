from __future__ import annotations

import argparse
import json
import shutil
import tempfile
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

if __package__:
    from ._model_utils import CATALOG, sha256, verified, download_checked
else:
    from _model_utils import CATALOG, sha256, verified, download_checked


ROOT = Path(__file__).resolve().parents[1]
MODEL_ROOT = ROOT / "models" / "game"
MODEL_DIR = MODEL_ROOT / "GAME-1.0.3-medium-onnx"
ASSET = "GAME-1.0.3-medium-onnx.zip"
URL = f"https://github.com/openvpi/GAME/releases/download/v1.0.3/{ASSET}"
EXPECTED_SHA256 = "5b7a21e64c6310efac399f5d12838fffa70565be162436b5a4a65f290721e7d8"
REQUIRED = ("config.json", "encoder.onnx", "segmenter.onnx", "estimator.onnx", "bd2dur.onnx")
EXPECTED_FILES = CATALOG["game"]["files"]


def _safe_extract(archive: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    base = destination.resolve()
    with zipfile.ZipFile(archive) as source:
        for member in source.infolist():
            target = (destination / member.filename).resolve()
            if base not in target.parents and target != base:
                raise RuntimeError(f"模型压缩包包含不安全路径：{member.filename}")
        source.extractall(destination)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="下载和校验 GAME；权重适用 CC BY-NC-SA 4.0。")
    parser.add_argument("--accept-game-license", action="store_true",
                        help="已阅读模型非商业许可，且预定用途符合条件；不是额外授权")
    args = parser.parse_args(argv)
    if verified(MODEL_DIR, EXPECTED_FILES):
        manifest = {
            "name": "GAME-1.0.3-medium-onnx",
            "version": "1.0.3",
            "asset": ASSET,
            "source": URL,
            "archive_sha256": EXPECTED_SHA256,
            "files": {name: sha256(MODEL_DIR / name) for name in REQUIRED},
            "prepared_at": datetime.now(timezone.utc).isoformat(),
        }
        (MODEL_ROOT / "model_manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print("GAME ONNX 模型已经就绪。")
        return 0
    if not args.accept_game_license:
        raise RuntimeError("GAME 权重采用 CC BY-NC-SA 4.0。请先阅读 MODEL_TERMS.md；"
                           "确认用途符合条件后传入 --accept-game-license。")
    MODEL_ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="midimidi-game-") as temporary:
        archive = ROOT / ".cache" / "downloads" / ASSET
        print(f"正在下载 GAME 1.0.3 medium ONNX 模型（约 180 MB）：{URL}")
        download_checked(URL, archive, EXPECTED_SHA256)
        actual = sha256(archive)
        if actual.lower() != EXPECTED_SHA256:
            raise RuntimeError(f"GAME 模型校验失败：期望 {EXPECTED_SHA256}，实际 {actual}")
        extracted = Path(temporary) / "extracted"
        _safe_extract(archive, extracted)
        candidates = [
            path for path in extracted.rglob("config.json")
            if all((path.parent / name).is_file() for name in REQUIRED)
        ]
        if len(candidates) != 1:
            raise RuntimeError("GAME 模型压缩包结构异常。")
        if not verified(candidates[0].parent, EXPECTED_FILES):
            raise RuntimeError("GAME 解压后的文件校验失败，保留原有模型。")
        if MODEL_DIR.exists():
            shutil.rmtree(MODEL_DIR)
        shutil.copytree(candidates[0].parent, MODEL_DIR)
    manifest = {
        "name": "GAME-1.0.3-medium-onnx",
        "version": "1.0.3",
        "asset": ASSET,
        "source": URL,
        "archive_sha256": EXPECTED_SHA256,
        "files": {name: sha256(MODEL_DIR / name) for name in REQUIRED},
        "prepared_at": datetime.now(timezone.utc).isoformat(),
    }
    (MODEL_ROOT / "model_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("GAME ONNX 模型已安装并通过校验。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
