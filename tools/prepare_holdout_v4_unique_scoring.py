"""Build the blinded, deduplicated held-out v4 answer-scoring input.

Section 6 of docs/heldout_v4_plan.md requires identical
(question, verdict, answer) triples from 3B, 7B and verifier v3 to be merged,
shuffled and scored without exposing which system produced a candidate.

The public scoring batches contain opaque card IDs and candidate content only.
The private key is written separately for reassembly after scoring.
"""
from __future__ import annotations

import hashlib
import json
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "eval" / "results"
SCORING = ROOT / "eval" / "scoring"
SEED = 20261223
BATCH_SIZE = 25
SYSTEMS = (
    ("3b", RESULTS / "answer_holdout_v4_qwen2.5-3b.jsonl"),
    ("7b", RESULTS / "answer_holdout_v4_qwen2.5-7b.jsonl"),
    ("v3", RESULTS / "verifier_v3_final_holdout_v4.jsonl"),
)


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def dump_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    questions = {r["id"]: r for r in load_jsonl(ROOT / "eval" / "questions_holdout_v4.jsonl")}
    outputs = {name: {r["id"]: r for r in load_jsonl(path)} for name, path in SYSTEMS}
    assert len(questions) == 100
    assert all(set(outputs[name]) == set(questions) for name, _ in SYSTEMS)

    # Merge on the exact (question text, verdict, answer) triple. Keep the
    # validity flag and every producing system as occurrence metadata.
    groups: dict[tuple[str, object, object], dict] = {}
    counts_by_system = {}
    for name, _ in SYSTEMS:
        seen: set[tuple[str, object, object]] = set()
        for qid in sorted(questions):
            q = questions[qid]
            a = outputs[name][qid]
            triple = (q["question"], a.get("verdict"), a.get("answer"))
            seen.add(triple)
            if triple not in groups:
                groups[triple] = {
                    "question_id": qid,
                    "question": q["question"],
                    "gold_answer": q["gold_answer"],
                    "gold_label": q["gold_label"],
                    "question_type": q.get("question_type"),
                    "admission_year": q.get("admission_year"),
                    "verdict": a.get("verdict"),
                    "answer": a.get("answer"),
                    "valid_json": bool(a.get("valid_json")),
                    "systems": [],
                }
            assert groups[triple]["valid_json"] == bool(a.get("valid_json")), (qid, name)
            if name not in groups[triple]["systems"]:
                groups[triple]["systems"].append(name)
        counts_by_system[name] = {"rows": len(questions), "unique_tuples": len(seen)}

    merged = list(groups.values())
    rng = random.Random(SEED)
    rng.shuffle(merged)

    cards: list[dict] = []
    key: list[dict] = []
    for n, item in enumerate(merged, 1):
        card_id = f"C{n:03d}"
        cards.append(
            {
                "id": card_id,
                "question": item["question"],
                "gold_answer": item["gold_answer"],
                "gold_label": item["gold_label"],
                "question_type": item["question_type"],
                "admission_year": item["admission_year"],
                "model_verdict": item["verdict"],
                "model_answer": item["answer"],
                "valid_json": item["valid_json"],
            }
        )
        key.append({"card_id": card_id, **item})

    SCORING.mkdir(parents=True, exist_ok=True)
    for old in SCORING.glob("holdout_v4_unique_batch_*_input.jsonl"):
        old.unlink()
    all_input = SCORING / "holdout_v4_unique_input.jsonl"
    key_path = SCORING / "holdout_v4_unique_key.jsonl"
    dump_jsonl(all_input, cards)
    dump_jsonl(key_path, key)

    batch_files = []
    for n, start in enumerate(range(0, len(cards), BATCH_SIZE), 1):
        batch = cards[start : start + BATCH_SIZE]
        path = SCORING / f"holdout_v4_unique_batch_{n}_input.jsonl"
        dump_jsonl(path, batch)
        batch_files.append({"batch": n, "path": str(path.relative_to(ROOT)).replace("\\", "/"), "n": len(batch)})

    summary = {
        "seed": SEED,
        "batch_size": BATCH_SIZE,
        "dedupe_key": ["question", "verdict", "answer"],
        "input_rows": len(questions) * len(SYSTEMS),
        "unique_blind_cards": len(cards),
        "merged_away": len(questions) * len(SYSTEMS) - len(cards),
        "by_system": counts_by_system,
        "membership": {
            k: v
            for k, v in sorted(Counter("+".join(sorted(item["systems"])) for item in merged).items())
        },
        "valid_json_false_cards": sum(not card["valid_json"] for card in cards),
        "files": {
            "blind_input": {"path": str(all_input.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(all_input)},
            "private_key": {"path": str(key_path.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(key_path)},
        },
        "batches": batch_files,
    }
    out_summary = SCORING / "holdout_v4_unique_prepare_summary.json"
    out_summary.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
