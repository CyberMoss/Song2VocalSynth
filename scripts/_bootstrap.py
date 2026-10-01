"""Initialize source imports and project-local caches for standalone scripts."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.runtime import configure_local_runtime

configure_local_runtime(ROOT)
