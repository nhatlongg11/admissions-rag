from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from admissions_rag.nli_verifier import NLIScorer, verify_candidate_v2  # noqa: E402
from admissions_rag.retrieve import BM25Retriever  # noqa: E402


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run verifier v2 (constraints + NLI candidate verification)")
    parser.add_argument("--base", default=str(ROOT / "eval" / "results" / "answer_full_100_seed_v2_qwen2.5-7b.jsonl"))
    parser.add_argument("--alt", default=str(ROOT / "eval" / "results" / "answer_full_100_seed_v2_qwen2.5-3b.jsonl"))
    parser.add_argument("--questions", default=str(ROOT / "eval" / "questions.jsonl"))
    parser.add_argument("--out", default=str(ROOT / "eval" / "results" / "verifier_v2_final.jsonl"))
    parser.add_argument("--summary", default=str(ROOT / "eval" / "results" / "verifier_v2.summary.json"))
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--ids", default="")
    parser.add_argument("--nli-model", default=None)
    parser.add_argument("--device", default=None)
    parser.add_argument("--deterministic", action="store_true", help="Disable NLI; use deterministic constraints only")
    args = parser.parse_args()

    questions = {r["id"]: r for r in load_jsonl(Path(args.questions))}
    base = {r["id"]: r for r in load_jsonl(Path(args.base))}
    alt = {r["id"]: r for r in load_jsonl(Path(args.alt))}
    ids = [x.strip() for x in args.ids.split(",") if x.strip()] or sorted(questions)
    retriever = BM25Retriever()

    t_load = time.perf_counter()
    if args.deterministic:
        scorer = None
        load_s = 0.0
        print("NLI disabled (deterministic-only mode)", flush=True)
    elif args.nli_model:
        scorer = NLIScorer(model_id=args.nli_model, device=args.device)
        load_s = time.perf_counter() - t_load
        print(f"NLI model loaded on {scorer.device} in {load_s:.1f}s", flush=True)
    else:
        scorer = NLIScorer(device=args.device)
        load_s = time.perf_counter() - t_load
        print(f"NLI model loaded on {scorer.device} in {load_s:.1f}s", flush=True)

    rows = []
    timings = []
    for qid in ids:
        q = questions[qid]
        t0 = time.perf_counter()
        evidence = retriever.search(q["question"], top_k=args.top_k, year=q.get("admission_year"))
        result = verify_candidate_v2(
            q["question"],
            q.get("admission_year"),
            base[qid],
            alt[qid],
            evidence,
            scorer,
            use_nli=not args.deterministic,
        )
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
        trig = result["diagnostics"].get("trigger") or ("polarity" if result["diagnostics"].get("polarity_guard") else "")
        print(f"{qid}: source={row['source']} trigger={trig or '-'} valid={row['valid_json']} elapsed={elapsed:.2f}s", flush=True)

    out = Path(args.out)
    out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    summary = {
        "n": len(rows),
        "nli_model": scorer.model_id if scorer is not None else None,
        "nli_device": scorer.device if scorer is not None else None,
        "nli_model_load_s": round(load_s, 2),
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
        "nli_calls": sum(1 for r in rows if r["diagnostics"].get("nli_alt") is not None or r["diagnostics"].get("nli_base") is not None),
    }
    Path(args.summary).write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
