from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from admissions_rag.ingest import normalize_text  # noqa: E402
from admissions_rag.retrieve import BM25Retriever  # noqa: E402
from admissions_rag.dense import DenseRetriever, HybridRetriever  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", normalize_text(text)).strip()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--questions", default=str(ROOT / "eval" / "questions.jsonl"))
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--filter-year", action="store_true", default=True)
    parser.add_argument("--no-filter-year", dest="filter_year", action="store_false")
    parser.add_argument("--retriever", choices=["bm25", "dense", "hybrid"], default="bm25")
    parser.add_argument("--out", default=str(ROOT / "eval" / "results" / "retrieval_seed_v0.json"))
    args = parser.parse_args()

    questions = [json.loads(line) for line in Path(args.questions).read_text(encoding="utf-8").splitlines() if line.strip()]
    if args.retriever == "bm25":
        retriever = BM25Retriever()
    elif args.retriever == "dense":
        retriever = DenseRetriever()
    else:
        retriever = HybridRetriever()
    rows = []
    for q in questions:
        evidence = q.get("gold_evidence") or []
        if not evidence:
            rows.append({"id": q["id"], "skipped": True, "reason": "no gold evidence"})
            continue
        results = retriever.search(q["question"], top_k=args.top_k, year=q.get("admission_year") if args.filter_year else None)
        page_hits = []
        quote_hits = []
        for ev in evidence:
            page_rank = None
            quote_rank = None
            for rank, item in enumerate(results, 1):
                if item["doc_id"] == ev["doc_id"] and item["page"] == ev["page"]:
                    if page_rank is None:
                        page_rank = rank
                    if squash(ev["quote"]) in squash(item["text"]):
                        if quote_rank is None:
                            quote_rank = rank
            page_hits.append(page_rank)
            quote_hits.append(quote_rank)
        first_page = min((r for r in page_hits if r is not None), default=None)
        first_quote = min((r for r in quote_hits if r is not None), default=None)
        rows.append(
            {
                "id": q["id"],
                "question": q["question"],
                "question_type": q["question_type"],
                "admission_year": q["admission_year"],
                "top_k": args.top_k,
                "page_rank": first_page,
                "quote_rank": first_quote,
                "page_hits": page_hits,
                "quote_hits": quote_hits,
                "page_hit@k": first_page is not None,
                "quote_hit@k": first_quote is not None,
                "skipped": False,
            }
        )

    scored = [r for r in rows if not r.get("skipped")]
    n = len(scored)
    page_hits = sum(1 for r in scored if r["page_hit@k"])
    quote_hits = sum(1 for r in scored if r["quote_hit@k"])
    mrr = sum(1.0 / r["quote_rank"] for r in scored if r["quote_rank"]) / n if n else 0.0
    by_type = defaultdict(lambda: {"n": 0, "page_hits": 0, "quote_hits": 0})
    for r in scored:
        d = by_type[r["question_type"]]
        d["n"] += 1
        d["page_hits"] += int(r["page_hit@k"])
        d["quote_hits"] += int(r["quote_hit@k"])
    summary = {
        "config": {"top_k": args.top_k, "year_filter": args.filter_year, "retriever": args.retriever},
        "n_questions": n,
        "skipped_without_evidence": [r["id"] for r in rows if r.get("skipped")],
        "page_hit@k": page_hits / n if n else 0.0,
        "quote_hit@k": quote_hits / n if n else 0.0,
        "quote_mrr": mrr,
        "by_question_type": dict(by_type),
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("wrote", out_path)


if __name__ == "__main__":
    main()
