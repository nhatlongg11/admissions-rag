from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from admissions_rag.candidate_verifier_v3 import verify_candidate_v3  # noqa: E402
from admissions_rag.retrieve import BM25Retriever  # noqa: E402


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run verifier v3: deterministic candidate selection (3B/7B, no NLI)")
    parser.add_argument("--questions", default=str(ROOT / "eval" / "questions.jsonl"))
    parser.add_argument("--base", default=str(ROOT / "eval" / "results" / "answer_full_100_seed_v2_qwen2.5-7b.jsonl"))
    parser.add_argument("--alt", default=str(ROOT / "eval" / "results" / "answer_full_100_seed_v2_qwen2.5-3b.jsonl"))
    parser.add_argument("--out", default=str(ROOT / "eval" / "results" / "verifier_v3_final.jsonl"))
    parser.add_argument("--summary", default=str(ROOT / "eval" / "results" / "verifier_v3.summary.json"))
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--ids", default="")
    args = parser.parse_args()

    questions = {r["id"]: r for r in load_jsonl(Path(args.questions))}
    base = {r["id"]: r for r in load_jsonl(Path(args.base))}
    alt = {r["id"]: r for r in load_jsonl(Path(args.alt))}
    ids = [x.strip() for x in args.ids.split(",") if x.strip()] or sorted(questions)
    retriever = BM25Retriever()

    rows = []
    timings = []
    for qid in ids:
        q = questions[qid]
        t0 = time.perf_counter()
        evidence = retriever.search(q["question"], top_k=args.top_k, year=q.get("admission_year"))
        result = verify_candidate_v3(q["question"], q.get("admission_year"), base[qid], alt[qid], evidence)
        elapsed = time.perf_counter() - t0
        timings.append(elapsed)
        final = result["final"]
        row = {
            "id": qid,
            "question": q["question"],
            "year": q.get("admission_year"),
            "verdict": final["verdict"] if final else None,
            "answer": final["answer"] if final else None,
            "evidence_ids": final["evidence_ids"] if final else [],
            "missing": final["missing"] if final else [],
            "valid_json": bool(final is not None),
            "source": result["source"],
            "diagnostics": result["diagnostics"],
            "base_verdict": base[qid].get("verdict"),
            "base_answer": base[qid].get("answer"),
            "alt_verdict": alt[qid].get("verdict"),
            "alt_answer": alt[qid].get("answer"),
            "elapsed_s": round(elapsed, 3),
        }
        rows.append(row)
        trig = result["diagnostics"].get("trigger") or ("polarity" if result["diagnostics"].get("polarity_guard") else "none")
        print(f"{qid}: source={row['source']} trigger={trig} valid={row['valid_json']} elapsed={elapsed:.2f}s", flush=True)

    out = Path(args.out)
    out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    summary = {
        "n": len(rows),
        "source_counts": dict(Counter(r["source"] for r in rows)),
        "trigger_counts": dict(
            Counter(
                (r["diagnostics"].get("trigger") or ("polarity" if r["diagnostics"].get("polarity_guard") else "none"))
                for r in rows
            )
        ),
        "valid_json": sum(r["valid_json"] for r in rows),
        "mean_elapsed_s": round(sum(timings) / len(timings), 3) if timings else None,
        "max_elapsed_s": round(max(timings), 3) if timings else None,
        "verifier": "v3 deterministic candidate selection (3B/7B); no NLI, no LLM rewriting",
    }
    Path(args.summary).write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
