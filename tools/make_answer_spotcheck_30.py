"""Select 30 answer cards for blind human answer-correctness spot-check (held-out v3).

Composition:
- all 10 questions where verifier v3 changed source (3B selection or polarity label);
  for the 8 answer-changing items include both the 7B base answer and the v3 answer;
- all 4 v3 partial answers (AI label) not already included;
- 8 random v3 answers from the remaining questions.

Cards use opaque IDs S01–S30. The key file maps card -> question/model/AI label;
the HTML does not show model or AI label.
"""
from __future__ import annotations

import json
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "eval" / "results"


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    questions = {r["id"]: r for r in load_jsonl(ROOT / "eval" / "questions_holdout_v3.jsonl")}
    v3 = {r["id"]: r for r in load_jsonl(RESULTS / "verifier_v3_final_holdout_v3.jsonl")}
    base7 = {r["id"]: r for r in load_jsonl(RESULTS / "answer_holdout_v3_qwen2.5-7b.jsonl")}
    score7 = {r["id"]: r for r in load_jsonl(RESULTS / "answer_scoring_holdout_v3_7b.jsonl")}
    score3 = {r["id"]: r for r in load_jsonl(RESULTS / "answer_scoring_holdout_v3_3b.jsonl")}

    def v3_label(qid: str) -> str:
        return score3[qid]["answer_correct"] if v3[qid]["source"].startswith("3b") else score7[qid]["answer_correct"]

    changed = [qid for qid in sorted(questions) if v3[qid]["source"] != "7b"]
    answer_changed = [qid for qid in changed if v3[qid].get("answer") != base7[qid].get("answer")]
    changed_set = set(changed)
    partial = [qid for qid in sorted(questions) if v3_label(qid) == "partial" and qid not in changed_set]
    used = set(changed) | set(partial)
    pool = sorted(set(questions) - used)
    rng = random.Random(20261222)
    random_ids = rng.sample(pool, 8)

    cards: list[dict] = []

    def add(qid: str, model: str, answer: str, verdict: str | None, expected: str, reason: str) -> None:
        q = questions[qid]
        cards.append(
            {
                "question_id": qid,
                "model": model,
                "question": q["question"],
                "gold_answer": q["gold_answer"],
                "gold_label": q["gold_label"],
                "question_type": q.get("question_type"),
                "admission_year": q.get("admission_year"),
                "answer": answer,
                "model_verdict": verdict,
                "expected_answer_correct": expected,
                "selection_reason": reason,
            }
        )

    # all answer-changing v3 items must show both base 7B and v3 answers
    for qid in changed:
        add(qid, "v3", v3[qid].get("answer") or "", v3[qid].get("verdict"), v3_label(qid), "v3_changed")
        if qid in answer_changed:
            add(qid, "7b", base7[qid].get("answer") or "", base7[qid].get("verdict"), score7[qid]["answer_correct"], "base_of_changed")
    for qid in partial:
        add(qid, "v3", v3[qid].get("answer") or "", v3[qid].get("verdict"), v3_label(qid), "v3_partial")
    for qid in random_ids:
        add(qid, "v3", v3[qid].get("answer") or "", v3[qid].get("verdict"), v3_label(qid), "v3_random")

    rng.shuffle(cards)
    for n, card in enumerate(cards, 1):
        card["card_id"] = f"S{n:02d}"

    key_path = ROOT / "eval" / "answer_scoring_spotcheck_30_key.jsonl"
    key_path.write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in cards) + "\n", encoding="utf-8")
    print("wrote", key_path, "cards", len(cards))
    print("models", dict(Counter(c["model"] for c in cards)))
    print("selection_reason", dict(Counter(c["selection_reason"] for c in cards)))
    print("expected", dict(Counter(c["expected_answer_correct"] for c in cards)))
    print("changed", changed)
    print("answer_changed_base_included", answer_changed)
    print("v3_partial_included", partial)
    print("random_ids", random_ids)
    print("questions_with_multiple_cards", [k for k, v in Counter(c["question_id"] for c in cards).items() if v > 1])


if __name__ == "__main__":
    main()
