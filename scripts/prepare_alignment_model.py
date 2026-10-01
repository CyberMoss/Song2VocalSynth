from __future__ import annotations

from datetime import datetime, timezone

if __package__:
    from ._model_utils import ROOT, CATALOG, verified, write_manifest, download_checked
else:
    from _model_utils import ROOT, CATALOG, verified, write_manifest, download_checked

MODEL_ROOT = ROOT / "models" / "alignment"
MODEL_DIR = MODEL_ROOT / "Qwen3-ForcedAligner-0.6B"
MANIFEST = MODEL_ROOT / "model_manifest.json"
REPO_ID = CATALOG["alignment"]["repo_id"]
REVISION = CATALOG["alignment"]["revision"]


def main() -> int:
    expected = CATALOG["alignment"]["files"]
    if not verified(MODEL_DIR, expected):
        MODEL_ROOT.mkdir(parents=True, exist_ok=True)
        print(f"正在下载歌词对齐模型 {REPO_ID}（固定 revision {REVISION[:12]}）……")
        for name, digest in expected.items():
            download_checked(f"https://huggingface.co/{REPO_ID}/resolve/{REVISION}/{name}", MODEL_DIR / name, digest)
        if not verified(MODEL_DIR, expected):
            raise RuntimeError("Qwen3 ForcedAligner 文件校验失败；请重新运行安装器修复。")
    write_manifest(MANIFEST, {
        "repo_id": REPO_ID, "revision": REVISION, "files": expected,
        "size_bytes": sum((MODEL_DIR / name).stat().st_size for name in expected),
        "prepared_at": datetime.now(timezone.utc).isoformat(),
        "runtime": "qwen-asr==0.0.6", "license": "Apache-2.0",
    })
    print("Qwen3 ForcedAligner 固定版本已通过逐文件校验。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
