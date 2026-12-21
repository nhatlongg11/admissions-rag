"""Assemble four 25-item AI scoring batches into a scored answer JSONL."""
from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--questions", required=True)
    parser.add_argument("--answers", required=True)
    parser.add_argument("--tag", required=True, help="e.g. holdout_v3_3b; expects eval/scoring/<tag>_batch_1..4.json")
    parser.add_argument("--out", required=True)
    parser.add_argument("--summary", required=True)
    args = parser.parse_args()

    questions = {r["id"]: r for r in load_jsonl(Path(args.questions))}
    answers = {r["id"]: r for r in load_jsonl(Path(args.answers))}
    labels: dict[str, dict] = {}
    for n in range(1, 5):
        path = ROOT / "eval" / "scoring" / f"{args.tag}_batch_{n}.json"
        batch = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(batch, list):
            raise SystemExit(f"{path} is not a JSON array")
        for row in batch:
            if row["id"] in labels:
                raise SystemExit(f"duplicate label {row['id']} in {path}")
            labels[row["id"]] = row
    expected = set(questions)
    if set(labels) != expected:
        raise SystemExit(f"missing labels: {sorted(expected - set(labels))[:10]}; extra: {sorted(set(labels) - expected)[:10]}")

    out_rows = []
    for qid in sorted(questions):
        q, a, lab = questions[qid], answers[qid], labels[qid]
        verdict_match = bool(a.get("verdict") == q["gold_label"])
        answer_correct = lab["answer_correct"]
        out_rows.append(
            {
                "id": qid,
                "question": q["question"],
                "gold_answer": q["gold_answer"],
                "gold_label": q["gold_label"],
                "question_type": q.get("question_type"),
                "admission_year": q.get("admission_year"),
                "model": a.get("model"),
                "model_verdict": a.get("verdict"),
                "verdict_match": verdict_match,
                "model_answer": a.get("answer"),
                "valid_json": bool(a.get("valid_json")),
                "answer_correct": answer_correct,
                "error_types": lab.get("error_types") or [],
                "reason": lab.get("reason", ""),
                "strict_correct": bool(answer_correct == "correct" and verdict_match and a.get("valid_json")),
                "citation_precision": a.get("citation_precision"),
                "grounding_warnings": a.get("grounding_warnings") or [],
                "elapsed_s": a.get("elapsed_s"),
            }
        )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in out_rows) + "\n", encoding="utf-8")
    acc = Counter(r["answer_correct"] for r in out_rows)
    cps = [r["citation_precision"] for r in out_rows if r.get("citation_precision") is not None]
    summary = {
        "n": len(out_rows),
        "answer_correct": dict(acc),
        "verdict_match": sum(r["verdict_match"] for r in out_rows),
        "strict_correct": sum(r["strict_correct"] for r in out_rows),
        "valid_json": sum(r["valid_json"] for r in out_rows),
        "citation_precision_avg": round(statistics.mean(cps), 4) if cps else None,
        "grounding_warning_rows": sum(bool(r["grounding_warnings"]) for r in out_rows),
        "error_types": dict(Counter(t for r in out_rows for t in r["error_types"]).most_common()),
    }
    Path(args.summary).write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
