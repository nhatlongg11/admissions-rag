from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from admissions_rag.dense import EMBEDDINGS_PATH, build_embeddings  # noqa: E402

if __name__ == "__main__":
    n = build_embeddings()
    print(f"embedded {n} chunks -> {EMBEDDINGS_PATH}")
