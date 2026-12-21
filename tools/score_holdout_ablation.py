"""Score held-out ablation conditions from base AI-scorer labels and selected outputs.

Conditions:
- 3B base
- 7B base
- deterministic-only selection (optional)
- constraint/NLI v2 selection (optional)

This assumes every candidate answer is an already-scored base output (3B or 7B);
only verdict labels may be changed by the polarity guard. No new AI scoring is
performed by this script.
"""
from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "eval" / "results"


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def metrics_from_scored(rows: list[dict]) -> dict:
    acc = Counter(r["answer_correct"] for r in rows)
    cps = [r["citation_precision"] for r in rows if r.get("citation_precision") is not None]
    return {
        "n": len(rows),
        "answer_correct": {
            "correct": acc.get("correct", 0),
            "partial": acc.get("partial", 0),
            "incorrect": acc.get("incorrect", 0),
        },
        "verdict_match": sum(r["verdict_match"] for r in rows),
        "strict_correct": sum(r["strict_correct"] for r in rows),
        "valid_json": sum(r["valid_json"] for r in rows),
        "citation_precision_avg": round(statistics.mean(cps), 4) if cps else None,
        "error_types": dict(Counter(t for r in rows for t in r["error_types"]).most_common()),
    }


def source_scored_rows(
    questions: dict[str, dict],
    score7: dict[str, dict],
    score3: dict[str, dict],
    selection_path: Path | None,
) -> list[dict]:
    if selection_path is None:
        return []
    finals = {r["id"]: r for r in load_jsonl(selection_path)}
    rows = []
    for qid in sorted(questions):
        f = finals[qid]
        q = questions[qid]
        src = f.get("source", "7b")
        s = score3[qid] if str(src).startswith("3b") else score7[qid]
        final_verdict = f.get("verdict")
        verdict_match = bool(final_verdict == q["gold_label"])
        errors = list(s.get("error_types") or [])
        if verdict_match and "wrong_verdict" in errors:
            errors.remove("wrong_verdict")
        if not verdict_match and "wrong_verdict" not in errors:
            errors.append("wrong_verdict")
        answer_correct = s.get("answer_correct", "incorrect")
        valid = bool(f.get("valid_json")) and bool(s.get("valid_json", True))
        rows.append(
            {
                "id": qid,
                "source": src,
                "trigger": (f.get("diagnostics") or {}).get("trigger")
                or ("polarity" if (f.get("diagnostics") or {}).get("polarity_guard") else "none"),
                "answer_correct": answer_correct,
                "verdict_match": verdict_match,
                "strict_correct": bool(valid and answer_correct == "correct" and verdict_match),
                "valid_json": valid,
                "citation_precision": s.get("citation_precision"),
                "error_types": errors,
            }
        )
    return rows


def base_scored_rows(questions: dict[str, dict], scores: dict[str, dict]) -> list[dict]:
    rows = []
    for qid in sorted(questions):
        q = questions[qid]
        s = scores[qid]
        rows.append(
            {
                "id": qid,
                "answer_correct": s["answer_correct"],
                "verdict_match": s["verdict_match"],
                "strict_correct": s["strict_correct"],
                "valid_json": bool(s["valid_json"]),
                "citation_precision": s.get("citation_precision"),
                "error_types": list(s.get("error_types") or []),
            }
        )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--questions", required=True)
    parser.add_argument("--scores-7b", required=True)
    parser.add_argument("--scores-3b", required=True)
    parser.add_argument("--deterministic-final", default="")
    parser.add_argument("--v2-final", default="")
    parser.add_argument("--v2-run-summary", default="")
    parser.add_argument("--label", default="held-out seed v3")
    parser.add_argument("--out-summary", required=True)
    parser.add_argument("--out-report", required=True)
    args = parser.parse_args()

    questions = {r["id"]: r for r in load_jsonl(Path(args.questions))}
    score7 = {r["id"]: r for r in load_jsonl(Path(args.scores_7b))}
    score3 = {r["id"]: r for r in load_jsonl(Path(args.scores_3b))}
    assert set(score7) == set(score3) == set(questions)

    rows7 = base_scored_rows(questions, score7)
    rows3 = base_scored_rows(questions, score3)
    metrics7 = metrics_from_scored(rows7)
    metrics3 = metrics_from_scored(rows3)

    conditions: dict[str, dict] = {"3b": metrics3, "7b": metrics7}
    extra_rows: dict[str, list[dict]] = {}
    if args.deterministic_final:
        det_rows = source_scored_rows(questions, score7, score3, Path(args.deterministic_final))
        extra_rows["deterministic"] = det_rows
        conditions["deterministic"] = metrics_from_scored(det_rows)
    if args.v2_final:
        v2_rows = source_scored_rows(questions, score7, score3, Path(args.v2_final))
        extra_rows["v2"] = v2_rows
        conditions["v2"] = metrics_from_scored(v2_rows)

    comparison = {"7b": metrics7, "3b": metrics3}
    for name, rows in extra_rows.items():
        m = conditions[name]
        comparison[name] = {
            "delta_answer_correct_incorrect": m["answer_correct"]["incorrect"] - metrics7["answer_correct"]["incorrect"],
            "delta_verdict_match": m["verdict_match"] - metrics7["verdict_match"],
            "delta_strict": m["strict_correct"] - metrics7["strict_correct"],
            "strict_fixed": [r["id"] for r in rows if r["strict_correct"] and not next(x for x in rows7 if x["id"] == r["id"])["strict_correct"]],
            "strict_regressed": [r["id"] for r in rows if not r["strict_correct"] and next(x for x in rows7 if x["id"] == r["id"])["strict_correct"]],
            "answer_correct_improved": [
                r["id"] for r in rows
                if r["answer_correct"] == "correct" and next(x for x in rows7 if x["id"] == r["id"])["answer_correct"] != "correct"
            ],
            "answer_correct_regressed": [
                r["id"] for r in rows
                if next(x for x in rows7 if x["id"] == r["id"])["answer_correct"] == "correct" and r["answer_correct"] != "correct"
            ],
            "source_counts": dict(Counter(r["source"] for r in rows)),
            "trigger_counts": dict(Counter(r["trigger"] for r in rows)),
        }

    run_summary = None
    if args.v2_run_summary and Path(args.v2_run_summary).exists():
        run_summary = json.loads(Path(args.v2_run_summary).read_text(encoding="utf-8"))
    summary = {
        "label": args.label,
        "config": {"base_model": "qwen2.5:7b", "alternative_candidate": "qwen2.5:3b", "retrieval": "BM25 top_k=5", "nli_model": "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"},
        "conditions": {"3b": metrics3, "7b": metrics7, **conditions},
        "comparison_to_7b": comparison,
        "v2_run_summary": run_summary,
        "scoring_note": "Unchanged/selected candidate answer content reuses the 4-AI-scorer baseline labels of 3B and 7B. Selections only choose among existing candidate answers; strict/verdict are recomputed from the final selected verdict.",
    }
    Path(args.out_summary).write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        f"# Held-out {args.label} — clean ablation",
        "",
        "Base prompt v3, BM25 top_k=5, year filtering. Three candidate conditions issued from qwen2.5:7b and qwen2.5:3b; deterministic/NLI verifier selects among those candidate answers and never rewrites answers. AI answer-correctness labels reused from the new 4-scorer base scoring; no threshold tuning on this held-out set.",
        "",
        "## Results",
        "",
        "| Condition | Answer correct | Partial | Incorrect | Verdict match | Strict | Schema valid | Citation precision |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in ("3b", "7b", "deterministic", "v2"):
        if name not in conditions:
            continue
        m = conditions[name]
        lines.append(
            f"| {name} | {m['answer_correct']['correct']} | {m['answer_correct']['partial']} | {m['answer_correct']['incorrect']} | {m['verdict_match']} | {m['strict_correct']} | {m['valid_json']} | {m['citation_precision_avg']} |"
        )
    lines += ["", "## Comparison to 7B", ""]
    for name in ("deterministic", "v2"):
        if name not in extra_rows:
            continue
        c = comparison[name]
        lines += [
            f"### {name}",
            "",
            f"- Strict fixed: {', '.join(c['strict_fixed']) or '(none)'}",
            f"- Strict regressed: {', '.join(c['strict_regressed']) or '(none)'}",
            f"- Answer-correct improved: {', '.join(c['answer_correct_improved']) or '(none)'}",
            f"- Answer-correct regressed: {', '.join(c['answer_correct_regressed']) or '(none)'}",
            f"- Sources: {c['source_counts']}",
            f"- Triggers: {c['trigger_counts']}",
            "",
        ]
    if run_summary:
        lines += [
            "## Verifier run summary",
            "",
            "```json",
            json.dumps(run_summary, ensure_ascii=False, indent=2),
            "```",
            "",
        ]
    lines += [
        "## Caveats",
        "",
        "- Candidate selection (3B alternative) is an ensemble/reranker, not pure 7B self-verification.",
        "- v2 NLI threshold was fixed on seed v2 and is applied unchanged here; no held-out tuning. On this held-out set deterministic-only selection outperforms NLI v2 (80 vs 78 strict), so the NLI gate did not generalize.",
        "- Verifier v1 was not rerun in this clean ablation; its development result on seed v2 was strict 79. Rerunning v1 requires scoring newly generated verifier answers, which was outside this run.",
        "- AI scorers may differ from human judgments; human spot-check covered only question quality on 30 items, not answer correctness.",
        "- Held-out v3 has no gold `insufficient` items; abstention recall is not measured here.",
    ]
    Path(args.out_report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({k: summary["conditions"][k] for k in summary["conditions"]}, ensure_ascii=False, indent=2))
    print("wrote", args.out_summary, args.out_report)


if __name__ == "__main__":
    main()
