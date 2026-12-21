"""Build AI-scorer input batches from an answer predictions JSONL.

Example:
  python tools/make_scoring_batches.py \
    --answers eval/results/answer_holdout_v3_qwen2.5-3b.jsonl \
    --questions eval/questions_holdout_v3.jsonl \
    --tag holdout_v3_3b
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--answers", required=True)
    parser.add_argument("--questions", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--batch-size", type=int, default=25)
    parser.add_argument("--allow-partial", action="store_true", help="Build only complete batches from currently available answers")
    parser.add_argument("--out-dir", default=str(ROOT / "eval" / "scoring"))
    args = parser.parse_args()

    questions = {r["id"]: r for r in load_jsonl(Path(args.questions))}
    answers = {r["id"]: r for r in load_jsonl(Path(args.answers))}
    if args.allow_partial:
        ids = sorted(set(questions) & set(answers))
    else:
        assert set(answers) == set(questions), (len(answers), len(questions))
        ids = sorted(questions)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    batch_size = args.batch_size
    batches = [ids[i : i + batch_size] for i in range(0, len(ids), batch_size)]
    for n, batch in enumerate(batches, 1):
        if args.allow_partial and len(batch) < batch_size:
            continue
        rows = []
        for qid in batch:
            q, a = questions[qid], answers[qid]
            rows.append(
                {
                    "id": qid,
                    "question": q["question"],
                    "gold_answer": q["gold_answer"],
                    "gold_label": q["gold_label"],
                    "model_verdict": a.get("verdict"),
                    "model_answer": a.get("answer"),
                    "valid_json": bool(a.get("valid_json")),
                    "error": a.get("error"),
                }
            )
        path = out_dir / f"{args.tag}_batch_{n}_input.jsonl"
        path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
        print(path, len(rows))


if __name__ == "__main__":
    main()
