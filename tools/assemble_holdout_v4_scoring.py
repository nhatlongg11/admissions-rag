"""Assemble blinded held-out v4 AI labels and map them back to each system.

Each unique (question, verdict, answer) triple was scored once under an opaque
card ID. This script validates the blind batch outputs, applies the schema
rule, joins labels back through the private key, and computes answer_correct,
verdict_match and strict correct per system. Verdict match and strict correct
are computed here, never by the content-only scorer.
"""
from __future__ import annotations

import json
import re
import statistics
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "eval"
RESULTS = EVIDENCE / "results"
SCORING = EVIDENCE / "scoring"
LABELS = ("correct", "partial", "incorrect")
CONTENT_ERRORS = {
    "wrong_fact",
    "incomplete",
    "wrong_polarity",
    "abstention_error",
    "hallucination",
    "table_reading",
    "off_topic",
    "schema",
}
SYSTEM_FILES = {
    "3b": RESULTS / "answer_holdout_v4_qwen2.5-3b.jsonl",
    "7b": RESULTS / "answer_holdout_v4_qwen2.5-7b.jsonl",
    "v3": RESULTS / "verifier_v3_final_holdout_v4.jsonl",
}

# Lead consistency check after the single blinded pass. These do not change any
# strict correct/incorrect outcome; they align the partial/incorrect boundary
# for a wrong fee period and clarify one error tag for a generic non-answer.
LEAD_CALIBRATIONS = {
    "C034": {
        "answer_correct": "incorrect",
        "error_types": ["wrong_fact"],
        "reason": "Sai kỳ hạn học phí: ghi 26 triệu đồng/năm trong khi gold là khoảng 26 triệu đồng/học kỳ; kỳ hạn là một phần của giá trị học phí.",
        "note": "Raw scorer used partial for right number/wrong period; aligned with C061 (same error, incorrect) because the unit is part of the fee fact.",
    },
    "C081": {
        "error_types": ["off_topic"],
        "note": "Clarified error tag: generic list of program categories, not an answer about the asked PFIEV program.",
    },
}


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def dump_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )


def batch_number(path: Path) -> int:
    match = re.search(r"batch_(\d+)_input\.jsonl$", path.name)
    if not match:
        raise ValueError(path)
    return int(match.group(1))


def metrics(rows: list[dict]) -> dict:
    acc = Counter(r["answer_correct"] for r in rows)
    cps = [r["citation_precision"] for r in rows if r.get("citation_precision") is not None]
    return {
        "n": len(rows),
        "answer_correct": {k: acc.get(k, 0) for k in LABELS},
        "verdict_match": sum(bool(r["verdict_match"]) for r in rows),
        "strict_correct": sum(bool(r["strict_correct"]) for r in rows),
        "valid_json": sum(bool(r["valid_json"]) for r in rows),
        "citation_precision_avg": round(statistics.mean(cps), 4) if cps else None,
        "grounding_warning_rows": sum(bool(r.get("grounding_warnings")) for r in rows),
        "error_types": dict(Counter(t for r in rows for t in r["error_types"]).most_common()),
    }


def main() -> None:
    questions = {r["id"]: r for r in load_jsonl(EVIDENCE / "questions_holdout_v4.jsonl")}
    raw_by_system = {name: {r["id"]: r for r in load_jsonl(path)} for name, path in SYSTEM_FILES.items()}
    key = {r["card_id"]: r for r in load_jsonl(SCORING / "holdout_v4_unique_key.jsonl")}
    blind_cards = load_jsonl(SCORING / "holdout_v4_unique_input.jsonl")
    assert len(questions) == 100
    assert len(key) == len(blind_cards) == 198
    assert all(set(raw) == set(questions) for raw in raw_by_system.values())

    forbidden_public_fields = {"model", "source", "systems", "question_id", "answer_correct", "reason"}
    for card in blind_cards:
        assert not (forbidden_public_fields & set(card)), card["id"]
        k = key[card["id"]]
        assert card["question"] == k["question"]
        assert card["gold_answer"] == k["gold_answer"]
        assert card["gold_label"] == k["gold_label"]
        assert card["model_verdict"] == k["verdict"]
        assert card["model_answer"] == k["answer"]
        assert card["valid_json"] == k["valid_json"]

    batch_inputs = sorted(SCORING.glob("holdout_v4_unique_batch_*_input.jsonl"), key=batch_number)
    assert batch_inputs
    labels: dict[str, dict] = {}
    normalizations: list[dict] = []
    lead_calibrations: list[dict] = []
    for input_path in batch_inputs:
        n = batch_number(input_path)
        batch_cards = load_jsonl(input_path)
        output_path = SCORING / f"holdout_v4_unique_batch_{n}.json"
        scored = json.loads(output_path.read_text(encoding="utf-8"))
        assert isinstance(scored, list), output_path
        assert len(scored) == len(batch_cards), (output_path, len(scored), len(batch_cards))
        for card, row in zip(batch_cards, scored):
            cid = card["id"]
            assert set(row) == {"id", "answer_correct", "error_types", "reason"}, (cid, row)
            assert row["id"] == cid, (cid, row["id"])
            label = row["answer_correct"]
            errors = list(row["error_types"] or [])
            assert label in LABELS, (cid, label)
            assert set(errors) <= CONTENT_ERRORS, (cid, errors)
            assert "wrong_verdict" not in errors, cid
            assert isinstance(row["reason"], str) and row["reason"].strip(), cid
            if not card["valid_json"]:
                if label != "incorrect" or "schema" not in errors:
                    normalizations.append(
                        {
                            "card_id": cid,
                            "before": {"answer_correct": label, "error_types": errors},
                            "after": {"answer_correct": "incorrect", "error_types": ["schema"]},
                            "rule": "invalid/missing JSON is incorrect (plan section 5); schema error",
                        }
                    )
                    label = "incorrect"
                    errors = ["schema"]
                    row["reason"] = "JSON không hợp lệ hoặc thiếu trường bắt buộc; tính là sai theo quy tắc chung."
            assert cid not in labels, cid
            record = {
                "card_id": cid,
                "answer_correct": label,
                "error_types": errors,
                "reason": row["reason"].strip(),
                "valid_json": bool(card["valid_json"]),
            }
            if cid in LEAD_CALIBRATIONS:
                change = LEAD_CALIBRATIONS[cid]
                lead_calibrations.append(
                    {
                        "card_id": cid,
                        "before": {
                            "answer_correct": record["answer_correct"],
                            "error_types": list(record["error_types"]),
                            "reason": record["reason"],
                        },
                        "after": {
                            field: change.get(field, record[field])
                            for field in ("answer_correct", "error_types", "reason")
                        },
                        "note": change.get("note", ""),
                    }
                )
                for field in ("answer_correct", "error_types", "reason"):
                    if field in change:
                        record[field] = change[field]
            labels[cid] = record
    assert set(labels) == set(key), (len(labels), len(key))

    unique_rows = [labels[card["id"]] for card in blind_cards]
    unique_path = RESULTS / "answer_scoring_holdout_v4_unique.jsonl"
    dump_jsonl(unique_path, unique_rows)

    # Map each card's single content label back to the one to three producing systems.
    system_rows: dict[str, list[dict]] = {name: [] for name in SYSTEM_FILES}
    for qid in sorted(questions):
        q = questions[qid]
        for name in SYSTEM_FILES:
            raw = raw_by_system[name][qid]
            matches = [
                cid
                for cid, item in key.items()
                if item["question_id"] == qid and name in item["systems"]
            ]
            assert len(matches) == 1, (qid, name, matches)
            cid = matches[0]
            lab = labels[cid]
            verdict = raw.get("verdict")
            valid = bool(raw.get("valid_json"))
            assert valid == lab["valid_json"]
            verdict_match = bool(verdict == q["gold_label"])
            errors = list(lab["error_types"])
            if not verdict_match:
                errors.append("wrong_verdict")
            strict = bool(valid and lab["answer_correct"] == "correct" and verdict_match)
            if name == "3b":
                cp = raw.get("citation_precision")
                warnings = raw.get("grounding_warnings") or []
                model_name = "qwen2.5:3b"
                elapsed = raw.get("elapsed_s")
                extras = {}
            elif name == "7b":
                cp = raw.get("citation_precision")
                warnings = raw.get("grounding_warnings") or []
                model_name = "qwen2.5:7b"
                elapsed = raw.get("elapsed_s")
                extras = {}
            else:
                src_name = "3b" if str(raw.get("source", "7b")).startswith("3b") else "7b"
                src = raw_by_system[src_name][qid]
                cp = src.get("citation_precision")
                warnings = src.get("grounding_warnings") or []
                model_name = "verifier_v3"
                elapsed = raw.get("elapsed_s")
                diag = raw.get("diagnostics") or {}
                extras = {
                    "source": raw.get("source"),
                    "trigger": diag.get("trigger") or ("polarity" if diag.get("polarity_guard") else "none"),
                }
            system_rows[name].append(
                {
                    "id": qid,
                    "question": q["question"],
                    "gold_answer": q["gold_answer"],
                    "gold_label": q["gold_label"],
                    "question_type": q.get("question_type"),
                    "admission_year": q.get("admission_year"),
                    "system": name,
                    "model": model_name,
                    "source_answer_card": cid,
                    "model_verdict": verdict,
                    "verdict_match": verdict_match,
                    "model_answer": raw.get("answer"),
                    "valid_json": valid,
                    "answer_correct": lab["answer_correct"],
                    "error_types": errors,
                    "reason": lab["reason"],
                    "strict_correct": strict,
                    "citation_precision": cp,
                    "grounding_warnings": warnings,
                    "elapsed_s": elapsed,
                    **extras,
                }
            )

    summaries = {}
    for name, rows in system_rows.items():
        assert len(rows) == 100 and [r["id"] for r in rows] == sorted(questions)
        dump_jsonl(RESULTS / f"answer_scoring_holdout_v4_{name}.jsonl", rows)
        m = metrics(rows)
        summaries[name] = m
        (RESULTS / f"answer_scoring_holdout_v4_{name}.summary.json").write_text(
            json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    assembly = {
        "unique_cards": len(labels),
        "label_counts": dict(Counter(r["answer_correct"] for r in unique_rows)),
        "schema_normalizations": normalizations,
        "lead_calibrations": lead_calibrations,
        "by_system": summaries,
        "unique_labels_path": str(unique_path.relative_to(ROOT)).replace("\\", "/"),
        "note": (
            "answer_correct was assigned once per unique (question, verdict, answer) triple. "
            "verdict_match and strict_correct are recomputed per system; wrong_verdict is added "
            "only when the separate verdict comparison fails."
        ),
    }
    (RESULTS / "answer_scoring_holdout_v4_assembly.json").write_text(
        json.dumps(assembly, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(assembly, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
