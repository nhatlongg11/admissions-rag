from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from admissions_rag.ingest import build_corpus  # noqa: E402

if __name__ == "__main__":
    build_corpus()
    print("done")
