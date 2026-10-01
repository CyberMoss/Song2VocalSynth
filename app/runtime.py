"""Keep application caches and temporary files beside this source checkout."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path


def configure_local_runtime(root: Path | None = None) -> Path:
    root = (root or Path(__file__).resolve().parents[1]).resolve()
    cache = root / ".cache"
    locations = {
        "PIP_CACHE_DIR": cache / "pip",
        "HF_HOME": cache / "huggingface",
        "HF_HUB_CACHE": cache / "huggingface" / "hub",
        "HF_XET_CACHE": cache / "huggingface" / "xet",
        "TORCH_HOME": cache / "torch",
        "NUMBA_CACHE_DIR": cache / "numba",
        "XDG_CACHE_HOME": cache,
        "MPLCONFIGDIR": cache / "matplotlib",
        "TORCHINDUCTOR_CACHE_DIR": cache / "torchinductor",
        "CUDA_CACHE_PATH": cache / "cuda",
        "TRITON_CACHE_DIR": cache / "triton",
        "npm_config_cache": cache / "npm",
        "TEMP": cache / "tmp",
        "TMP": cache / "tmp",
        "TMPDIR": cache / "tmp",
    }
    for key, path in locations.items():
        path.mkdir(parents=True, exist_ok=True)
        os.environ[key] = str(path)
    os.environ["PYTHONNOUSERSITE"] = "1"
    os.environ["PIP_REQUIRE_VIRTUALENV"] = "true"
    tempfile.tempdir = str(cache / "tmp")
    return cache
