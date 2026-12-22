"""Compare the blind human answer-scoring export with the AI labels in the key."""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DECISION_MAP = {"ok": "correct", "fix": "partial", "reject": "incorrect"}


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--key", default=str(ROOT / "eval" / "answer_scoring_spotcheck_30_key.jsonl"))
    parser.add_argument("--human", default=str(ROOT / "eval" / "human_answer_review_holdout_v3_spotcheck30.json"))
    parser.add_argument("--out", default=str(ROOT / "eval" / "results" / "answer_scoring_spotcheck30_agreement.json"))
    args = parser.parse_args()

    key = {r["card_id"]: r for r in load_jsonl(Path(args.key))}
    payload = json.loads(Path(args.human).read_text(encoding="utf-8"))
    decisions = payload["counts"]["decisions"]
    assert set(key) == set(decisions), (set(key) - set(decisions), set(decisions) - set(key))

    rows = []
    agree = 0
    for card_id in sorted(key):
        k = key[card_id]
        human = decisions[card_id]
        human_label = DECISION_MAP.get(human.get("decision"))
        ai_label = k["expected_answer_correct"]
        match = human_label == ai_label
        agree += match
        rows.append(
            {
                "card_id": card_id,
                "question_id": k["question_id"],
                "model": k["model"],
                "selection_reason": k["selection_reason"],
                "ai_label": ai_label,
                "human_label": human_label,
                "agreement": match,
                "human_decision_raw": human.get("decision"),
                "human_note": human.get("note", ""),
            }
        )

    by_model: dict[str, dict] = {}
    for model in sorted({r["model"] for r in rows}):
        subset = [r for r in rows if r["model"] == model]
        by_model[model] = {
            "n": len(subset),
            "agreement": sum(r["agreement"] for r in subset),
            "ai_labels": dict(Counter(r["ai_label"] for r in subset)),
        }
    confusion = defaultdict(Counter)
    for r in rows:
        confusion[r["ai_label"]][r["human_label"]] += 1
    summary = {
        "n": len(rows),
        "agreement_count": agree,
        "agreement_rate": round(agree / len(rows), 4),
        "ai_label_counts": dict(Counter(r["ai_label"] for r in rows)),
        "human_label_counts": dict(Counter(r["human_label"] for r in rows)),
        "by_model": by_model,
        "confusion_ai_rows_human_cols": {k: dict(v) for k, v in confusion.items()},
        "disagreements": [r for r in rows if not r["agreement"]],
        "selection_note": "Risk-focused non-random sample: all 10 v3 changed items (8 base 7B + 10 v3 answer cards), 4 v3 partials, 8 random v3 answers.",
        "human_file": Path(args.human).name,
        "exported_at": payload.get("exported_at"),
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
