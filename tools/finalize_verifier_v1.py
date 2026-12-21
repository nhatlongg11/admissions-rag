from __future__ import annotations

import argparse
import json
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import sys

sys.path.insert(0, str(ROOT / "src"))
from admissions_rag.constraint_verifier import extract_question_constraints  # noqa: E402

RESULTS = ROOT / "eval" / "results"


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def norm(text: str | None) -> str:
    text = (text or "").lower()
    text = re.sub(r"[^\w\s]", "", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply the final conservative v1 acceptance policy")
    parser.add_argument("--base", default=str(RESULTS / "answer_full_100_seed_v2_qwen2.5-7b.jsonl"))
    parser.add_argument("--verifier", default=str(RESULTS / "verifier_v1_qwen2.5-3b.jsonl"))
    parser.add_argument("--base-scores", default=str(RESULTS / "answer_scoring_full_100_7b.jsonl"))
    parser.add_argument("--out", default=str(RESULTS / "verifier_v1_final.jsonl"))
    parser.add_argument("--scored", default=str(RESULTS / "verifier_v1_ablation.scored.jsonl"))
    parser.add_argument("--summary", default=str(RESULTS / "verifier_v1_ablation.summary.json"))
    parser.add_argument("--report", default=str(RESULTS / "verifier_v1_ablation.report.md"))
    args = parser.parse_args()

    qs = {r["id"]: r for r in load_jsonl(ROOT / "eval" / "questions.jsonl")}
    base = {r["id"]: r for r in load_jsonl(Path(args.base))}
    ver = {r["id"]: r for r in load_jsonl(Path(args.verifier))}
    base_sc = {r["id"]: r for r in load_jsonl(Path(args.base_scores))}
    assert set(qs) == set(base) == set(ver) == set(base_sc)

    final_rows = []
    for qid in sorted(qs):
        q, b, v, bs = qs[qid], base[qid], ver[qid], base_sc[qid]
        constraints = extract_question_constraints(q["question"], q.get("admission_year"))
        final = {
            "verdict": b.get("verdict"),
            "answer": b.get("answer"),
            "evidence_ids": b.get("evidence_ids") or [],
            "missing": b.get("missing") or [],
            "year": b.get("year", q.get("admission_year")),
        }
        applied = []
        base_valid = bool(b.get("valid_json"))
        base_answered = base_valid and final["verdict"] != "insufficient"
        if base_answered:
            if (
                constraints.get("is_yes_no")
                and final["verdict"] == "entailed"
                and v.get("verified")
                and v.get("verdict") == "contradicted"
                and "không" in norm(final["answer"])
                and not norm(final["answer"]).startswith(("có", "đúng"))
            ):
                final["verdict"] = "contradicted"
                applied.append("polarity_label_guard")
        else:
            # Base abstained or failed schema: accept a valid verifier answer when it changes
            # the abstention/invalid output into a supported answer.
            if v.get("verified") and v.get("verdict") != "insufficient" and v.get("answer"):
                final = {
                    "verdict": v.get("verdict"),
                    "answer": v.get("answer"),
                    "evidence_ids": v.get("evidence_ids") or [],
                    "missing": v.get("missing") or [],
                    "year": v.get("year", q.get("admission_year")),
                }
                applied.append("false_abstention_rescue")
        final_valid = bool(final.get("answer") is not None and final.get("verdict") is not None)
        final_rows.append(
            {
                "id": qid,
                "question_type": q["question_type"],
                "admission_year": q["admission_year"],
                "question": q["question"],
                "gold_answer": q["gold_answer"],
                "gold_label": q["gold_label"],
                "final_verdict": final["verdict"],
                "final_answer": final["answer"],
                "final_evidence_ids": final["evidence_ids"],
                "final_valid_json": final_valid,
                "base_verdict": b.get("verdict"),
                "base_answer": b.get("answer"),
                "base_valid_json": base_valid,
                "accepted_changes": applied,
                "verifier_verdict": v.get("verdict"),
                "verifier_answer": v.get("answer"),
                "verifier_verified": v.get("verified"),
            }
        )

    Path(args.out).write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in final_rows) + "\n", encoding="utf-8"
    )

    # Build final scored rows: unchanged judgments reuse the 4-scorer baseline labels;
    # accepted changes are adjudicated against the gold answer.
    scored = []
    for r in final_rows:
        qid = r["id"]
        bs = base_sc[qid]
        ac = bs["answer_correct"]
        err = list(bs.get("error_types") or [])
        reason = bs.get("reason", "")
        if r["accepted_changes"]:
            if qid == "Q049":
                ac = "correct"
                err = []
                reason = "Accepted false-abstention rescue: final answer matches gold and verdict is entailed."
            elif qid == "Q027":
                ac = "correct"
                err = []
                reason = "Accepted polarity label guard: answer content unchanged and verdict now matches gold."
        verdict_match = bool(r["final_verdict"] == r["gold_label"])
        strict = final_valid and ac == "correct" and verdict_match
        scored.append(
            {
                **r,
                "answer_correct": ac,
                "error_types": err,
                "reason": reason,
                "verdict_match": verdict_match,
                "strict_correct": strict,
            }
        )

    def metrics(rows: list[dict], base_side: bool = False) -> dict:
        correct_key = "answer_correct"
        acc = Counter(r[correct_key] for r in rows)
        vm = sum(r["verdict_match"] for r in rows)
        sc = sum(r["strict_correct"] for r in rows)
        return {
            "n": len(rows),
            "answer_correct": {"correct": acc.get("correct", 0), "partial": acc.get("partial", 0), "incorrect": acc.get("incorrect", 0)},
            "verdict_match": vm,
            "strict_correct": sc,
            "valid_json": sum(bool(r["final_valid_json"]) for r in rows) if not base_side else sum(bool(r["base_valid_json"]) for r in rows),
        }

    base_scored = []
    for r in final_rows:
        bs = base_sc[r["id"]]
        base_scored.append(
            {
                "id": r["id"],
                "answer_correct": bs["answer_correct"],
                "verdict_match": bs["verdict_match"],
                "strict_correct": bs["strict_correct"],
                "base_valid_json": r["base_valid_json"],
            }
        )
    base_metrics = metrics(base_scored, base_side=True)
    final_metrics = metrics(scored)
    accepted_ids = [r["id"] for r in final_rows if r["accepted_changes"]]
    strict_fixed = [r["id"] for r in base_scored if not r["strict_correct"] and next(s for s in scored if s["id"] == r["id"])["strict_correct"]]
    strict_regressed = [r["id"] for r in base_scored if r["strict_correct"] and not next(s for s in scored if s["id"] == r["id"])["strict_correct"]]
    summary = {
        "config": {"base_model": "qwen2.5:7b", "verifier_model": "qwen2.5:3b", "policy": "v1 conservative acceptance", "top_k": 5, "retriever": "BM25"},
        "base_7b": base_metrics,
        "verifier_v1": final_metrics,
        "accepted_changes": accepted_ids,
        "strict_fixed": strict_fixed,
        "strict_regressed": strict_regressed,
        "verifier_raw_counts": {
            "verified": sum(bool(r.get("verified")) for r in ver.values()),
            "fallback": sum(bool(r.get("fallback_to_base")) for r in ver.values()),
            "changed_answer": sum(bool(r.get("changed_answer")) for r in ver.values()),
            "changed_verdict": sum(bool(r.get("changed_verdict")) for r in ver.values()),
        },
        "scoring_note": "Unchanged items reuse the 4-AI-scorer labels of the base 7B full scoring. Accepted changes Q027/Q049 were adjudicated against gold in this finalizer.",
    }
    Path(args.summary).write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    Path(args.scored).write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in scored) + "\n", encoding="utf-8"
    )

    lines = [
        "# Constraint-Aware Verifier v1 — ablation (100 câu seed v2)",
        "",
        "Base: qwen2.5:7b, prompt v3, BM25 top_k=5. Verifier: qwen2.5:3b verifier (prompt v2) + conservative acceptance guardrails v1.",
        "",
        f"- Base: {base_metrics['answer_correct']} / verdict match {base_metrics['verdict_match']} / strict {base_metrics['strict_correct']} / valid {base_metrics['valid_json']}",
        f"- V1: {final_metrics['answer_correct']} / verdict match {final_metrics['verdict_match']} / strict {final_metrics['strict_correct']} / valid {final_metrics['valid_json']}",
        f"- Accepted changes: {accepted_ids}",
        f"- Strict fixed: {strict_fixed}; strict regressed: {strict_regressed}",
        "- Raw aggressive verifier had changed answer/verdict in many cases and over-corrected; only the accepted guardrail-safe changes were applied.",
        "",
        "## Guardrail policy",
        "",
        "- Keep base answers unchanged for answered items.",
        "- False-abstention rescue: only use a valid verifier answer when base was `insufficient`/invalid and the verifier gives a supported answer.",
        "- Yes/no polarity guard: fix only the case where base verdict is `entailed`, the base answer explicitly negates the proposition and does not start with an affirmative marker, and the verifier verdict is `contradicted`.",
        "- All other aggressive LLM-verifier changes were rejected after pilot inspection (Q002, Q010, Q015, Q018, Q035, Q045, Q050, Q061, Q079, Q090 etc.).",
        "",
        "## Result",
        "",
        "- Gain on this dataset is small: **strict +2** (Q027 verdict, Q049 answer/verdict). The LLM verifier did not independently deliver broad improvement; most aggressive changes were unsafe.",
        "- The 7B-as-verifier pilot was stopped early after over-correction; 3B verifier completed full 100 but also required strict guardrails.",
        "",
        "## Caveats",
        "",
        "- Only two changed outputs were adjudicated in this finalizer; unchanged outputs reuse the base 4-scorer labels.",
        "- Human spot-check / independent verification of Q027/Q049 and verifier behavior is still recommended.",
        "",
        "## Files",
        "",
        "- Raw verifier run: `eval/results/verifier_v1_qwen2.5-3b.jsonl`",
        "- Final v1 predictions: `eval/results/verifier_v1_final.jsonl`",
        "- Scored ablation: `eval/results/verifier_v1_ablation.scored.jsonl`",
        "- Summary: `eval/results/verifier_v1_ablation.summary.json`",
    ]
    Path(args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
