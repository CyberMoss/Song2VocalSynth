"""Prepare the MIT-licensed default model, or import a legacy local checkpoint."""
from __future__ import annotations

import argparse
import logging
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

if __package__:
    from ._model_utils import ROOT, CATALOG, sha256, verified, write_manifest, download_checked
else:
    from _model_utils import ROOT, CATALOG, sha256, verified, write_manifest, download_checked

MODEL_DIR = ROOT / "models" / "separation"
MODEL_NAME = "model_bs_roformer_ep_317_sdr_12.9755.ckpt"
CONFIG_NAME = "model_bs_roformer_ep_317_sdr_12.9755.yaml"


def import_file(source: Path | None, name: str) -> None:
    if source is None:
        return
    source = source.expanduser().resolve()
    if not source.is_file() or sha256(source) != CATALOG["separation_legacy"]["files"][name]:
        raise RuntimeError(f"本地文件不匹配本版已验证的模型：{name}。未加载该文件。")
    target = MODEL_DIR / name
    if source != target.resolve():
        temporary = target.with_suffix(target.suffix + ".tmp")
        shutil.copyfile(source, temporary)
        temporary.replace(target)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-file", type=Path, help="已获授权使用的本地 checkpoint")
    parser.add_argument("--config-file", type=Path, help="与该 checkpoint 配套的本地 YAML")
    args = parser.parse_args(argv)
    legacy = bool(args.model_file or args.config_file)
    profile = CATALOG["separation_legacy" if legacy else "separation"]
    directory = MODEL_DIR if legacy else ROOT / "models" / "separation-kim"
    name = MODEL_NAME if legacy else profile["model_filename"]
    directory.mkdir(parents=True, exist_ok=True)
    if legacy:
        import_file(args.model_file, MODEL_NAME)
        import_file(args.config_file, CONFIG_NAME)
    else:
        for filename, expected in profile["files"].items():
            download_checked(profile["urls"][filename], directory / filename, expected, profile.get("file_sizes", {}).get(filename))
    if not verified(directory, profile["files"]):
        raise RuntimeError(
            "缺少匹配本版的分离模型或 YAML，或校验失败。首版不自动下载授权未确认的权重。"
            "请阅读 MODEL_TERMS.md，并使用 --model-file 与 --config-file 导入有权使用的文件。"
        )
    # Verify checkpoint bytes before importing or deserializing the model.
    import imageio_ffmpeg
    from audio_separator.separator import Separator

    ffmpeg_source = Path(imageio_ffmpeg.get_ffmpeg_exe())
    ffmpeg_dir = ROOT / "tools" / "ffmpeg"
    ffmpeg_dir.mkdir(parents=True, exist_ok=True)
    ffmpeg_target = ffmpeg_dir / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    if not ffmpeg_target.is_file() or sha256(ffmpeg_target) != sha256(ffmpeg_source):
        shutil.copy2(ffmpeg_source, ffmpeg_target)
    os.environ["PATH"] = str(ffmpeg_dir) + os.pathsep + os.environ.get("PATH", "")
    print("正在加载校验人声分离模型……", flush=True)
    from app.adapters.local_separator import local_separator_class
    separator = local_separator_class(Separator)(model_file_dir=str(directory), output_dir=str(directory), output_format="WAV", log_level=logging.WARNING)
    separator.load_model(model_filename=name)
    write_manifest(directory / "model_manifest.json", {
        "filename": name,
        "path": str((directory / name).relative_to(ROOT)),
        "sha256": profile["files"][name],
        "files": profile["files"],
        "prepared_at": datetime.now(timezone.utc).isoformat(),
        "wrapper": "python-audio-separator",
        "source": "user-provided local files" if legacy else profile["repo_id"],
        "license_status": "unconfirmed" if legacy else "MIT",
    })
    print("分离模型已通过校验。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
