from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from admissions_rag.retrieve import BM25Retriever  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="BM25 search over the admission corpus")
    parser.add_argument("query")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--year", type=int, default=None)
    parser.add_argument("--doc", action="append", default=None)
    args = parser.parse_args()

    retriever = BM25Retriever()
    results = retriever.search(args.query, top_k=args.top_k, year=args.year, doc_ids=args.doc)
    for i, item in enumerate(results, 1):
        print(f"[{i}] score={item['score']:.3f} {item['doc_id']} p.{item['page']} ({item['admission_year']})")
        print("   ", item["text"][:500].replace("\n", " "))
        print("   ", item["source_url"])


if __name__ == "__main__":
    main()
