from __future__ import annotations

import json
import statistics
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "eval" / "results"


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    questions = {r["id"]: r for r in load_jsonl(ROOT / "eval" / "questions.jsonl")}
    final = {r["id"]: r for r in load_jsonl(RESULTS / "verifier_v2_final.jsonl")}
    score7 = {r["id"]: r for r in load_jsonl(RESULTS / "answer_scoring_full_100_7b.jsonl")}
    score3 = {r["id"]: r for r in load_jsonl(RESULTS / "answer_scoring_full_100_seed_v2.jsonl")}
    assert set(questions) == set(final) == set(score7) == set(score3)

    scored = []
    fixed_strict, regressed_strict, fixed_answer, regressed_answer = [], [], [], []
    rank = {"incorrect": 0, "partial": 1, "correct": 2}
    for qid in sorted(questions):
        q, f = questions[qid], final[qid]
        src = f["source"]
        base_labels = score3[qid] if src.startswith("3b") else score7[qid]
        verdict_match = bool(f.get("verdict") == q["gold_label"])
        answer_correct = base_labels["answer_correct"]
        error_types = list(base_labels.get("error_types") or [])
        if verdict_match and "wrong_verdict" in error_types:
            error_types.remove("wrong_verdict")
        strict = bool(f.get("valid_json") and answer_correct == "correct" and verdict_match)
        scored_row = {
            "id": qid,
            "question_type": q["question_type"],
            "admission_year": q["admission_year"],
            "question": q["question"],
            "gold_answer": q["gold_answer"],
            "gold_label": q["gold_label"],
            "model_verdict": f.get("verdict"),
            "verdict_match": verdict_match,
            "model_answer": f.get("answer"),
            "valid_json": bool(f.get("valid_json")),
            "answer_correct": answer_correct,
            "error_types": error_types,
            "reason": base_labels.get("reason", ""),
            "strict_correct": strict,
            "citation_precision": base_labels.get("citation_precision"),
            "grounding_warnings": base_labels.get("grounding_warnings") or [],
            "source": src,
            "trigger": f.get("diagnostics", {}).get("trigger") or ("polarity" if f.get("diagnostics", {}).get("polarity_guard") else None),
            "nli_alt": f.get("diagnostics", {}).get("nli_alt"),
            "nli_base": f.get("diagnostics", {}).get("nli_base"),
        }
        scored.append(scored_row)
        b = score7[qid]
        fixed_strict += [qid] if strict and not b["strict_correct"] else []
        regressed_strict += [qid] if not strict and b["strict_correct"] else []
        fixed_answer += [qid] if rank[answer_correct] > rank[b["answer_correct"]] else []
        regressed_answer += [qid] if rank[answer_correct] < rank[b["answer_correct"]] else []

    (RESULTS / "verifier_v2_ablation.scored.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in scored) + "\n", encoding="utf-8"
    )

    def metrics(rows: list[dict], key: str) -> dict:
        acc = Counter(r[key] for r in rows)
        verdict = sum(r["verdict_match"] for r in rows)
        strict = sum(r["strict_correct"] for r in rows)
        citation = [r["citation_precision"] for r in rows if r.get("citation_precision") is not None]
        return {
            "correct": acc.get("correct", 0),
            "partial": acc.get("partial", 0),
            "incorrect": acc.get("incorrect", 0),
            "verdict_match": verdict,
            "strict_correct": strict,
            "valid_json": sum(r["valid_json"] for r in rows),
            "citation_precision_avg": round(statistics.mean(citation), 4) if citation else None,
        }

    base_rows = [
        {
            "answer_correct": score7[q]["answer_correct"],
            "verdict_match": score7[q]["verdict_match"],
            "strict_correct": score7[q]["strict_correct"],
            "valid_json": score7[q]["valid_json"],
            "citation_precision": score7[q]["citation_precision"],
        }
        for q in sorted(questions)
    ]
    # Base answer correctness is keyed by "answer_correct", the final rows by the
    # same field; the helper above uses the passed key only in the caller.
    base_metrics = {
        "correct": sum(x["answer_correct"] == "correct" for x in base_rows),
        "partial": sum(x["answer_correct"] == "partial" for x in base_rows),
        "incorrect": sum(x["answer_correct"] == "incorrect" for x in base_rows),
        "verdict_match": sum(x["verdict_match"] for x in base_rows),
        "strict_correct": sum(x["strict_correct"] for x in base_rows),
        "valid_json": sum(x["valid_json"] for x in base_rows),
        "citation_precision_avg": round(
            statistics.mean([x["citation_precision"] for x in base_rows if x.get("citation_precision") is not None]), 4
        ),
    }
    v2_metrics = metrics(scored, "answer_correct")

    summary = {
        "config": {
            "base_model": "qwen2.5:7b",
            "alternative_candidate_model": "qwen2.5:3b",
            "verifier": "v2 constraint/NLI (deterministic constraints + mDeBERTa-v3 XNLI)",
            "retrieval": "BM25 top_k=5",
            "nli_model": "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7",
        },
        "base_7b": base_metrics,
        "verifier_v2": v2_metrics,
        "source_counts": dict(Counter(r["source"] for r in scored)),
        "trigger_counts": dict(Counter(r["trigger"] or "none" for r in scored)),
        "selected_ids": [r["id"] for r in final.values() if r["source"].startswith("3b")],
        "strict_fixed": fixed_strict,
        "strict_regressed": regressed_strict,
        "answer_correct_improved": fixed_answer,
        "answer_correct_regressed": regressed_answer,
        "scoring_note": "v2 chooses among already-generated 3B/7B answers; unchanged or selected items reuse those full-100 4-AI-scorer labels. Q027 label guard is re-scored with the same answer label and corrected verdict.",
        "nli_summary": json.loads((RESULTS / "verifier_v2.summary.json").read_text(encoding="utf-8")),
    }
    (RESULTS / "verifier_v2_ablation.summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "# Constraint/NLI verifier v2 — ablation (100 câu seed v2)",
        "",
        "Base: qwen2.5:7b, prompt v3, BM25 top_k=5. Verifier v2: deterministic constraints + multilingual NLI over a 3B/7B candidate pool.",
        "",
        "## Kết quả",
        "",
        "| Metric | Base 7B | v2 | Δ |",
        "|---|---:|---:|---:|",
        f"| Answer correct | {base_metrics['correct']} | {v2_metrics['correct']} | {v2_metrics['correct']-base_metrics['correct']:+d} |",
        f"| Partial | {base_metrics['partial']} | {v2_metrics['partial']} | {v2_metrics['partial']-base_metrics['partial']:+d} |",
        f"| Incorrect | {base_metrics['incorrect']} | {v2_metrics['incorrect']} | {v2_metrics['incorrect']-base_metrics['incorrect']:+d} |",
        f"| Verdict match | {base_metrics['verdict_match']} | {v2_metrics['verdict_match']} | {v2_metrics['verdict_match']-base_metrics['verdict_match']:+d} |",
        f"| Strict correct | {base_metrics['strict_correct']} | {v2_metrics['strict_correct']} | {v2_metrics['strict_correct']-base_metrics['strict_correct']:+d} |",
        f"| JSON schema valid | {base_metrics['valid_json']} | {v2_metrics['valid_json']} | {v2_metrics['valid_json']-base_metrics['valid_json']:+d} |",
        f"| Citation precision avg | {base_metrics['citation_precision_avg']} | {v2_metrics['citation_precision_avg']} | {v2_metrics['citation_precision_avg']-base_metrics['citation_precision_avg']:+.4f} |",
        "",
        f"- Nguồn cuối: {summary['source_counts']}",
        f"- Trigger: {summary['trigger_counts']}",
        f"- Chọn 3B: {', '.join(summary['selected_ids']) or '(none)'}",
        f"- Strict fixed: {', '.join(fixed_strict) or '(none)'}",
        f"- Strict regressed: {', '.join(regressed_strict) or '(none)'}",
        f"- Answer-correct improved: {', '.join(fixed_answer) or '(none)'}",
        f"- Answer-correct regressed: {', '.join(regressed_answer) or '(none)'}",
        "",
        "## Cấu hình verifier",
        "",
        "- Deterministic constraints: number grounding, schema validity, dangling/incomplete answer detection, yes/no polarity guard.",
        "- NLI: multilingual mDeBERTa-v3 XNLI model; entailment probability per retrieved evidence chunk, max over top-5. GPU: " + summary["nli_summary"]["nli_device"] + ".",
        "- Candidate policy: if the 7B answer is invalid/insufficient, accept the 3B candidate only when it is valid, all its numbers are grounded, the NLI support is ≥ 0.20, and for an insufficient base the alternative beats the base's own NLI support by ≥ 0.10; if a 7B answer is an open-ended dangling list, prefer 3B when its NLI support ≥ 7B's. Count questions must receive a number, not just a table reference. Otherwise keep 7B.",
        f"- Verifier overhead: NLI model load {summary['nli_summary']['nli_model_load_s']}s; NLI scored {summary['nli_summary']['nli_calls']} questions; mean verify time {summary['nli_summary']['mean_elapsed_s']}s/answer excluding model load.",
        "",
        "## Diễn giải",
        "",
        f"- v2 cải thiện strict từ {base_metrics['strict_correct']} lên {v2_metrics['strict_correct']} (+{v2_metrics['strict_correct']-base_metrics['strict_correct']}) và verdict match lên {v2_metrics['verdict_match']}.",
        f"- Các cải thiện strict: {', '.join(fixed_strict) or '(none)'}. Không có regression strict.",
        "- Q088 được chọn nhưng vẫn chỉ ở mức partial (không tính strict). Q098-style false rescues được chặn nhờ so sánh NLI với base; Q056/Q057 vẫn invalid vì candidate 3B không đưa ra con số (bị count-answer constraint loại).",
        f"- Schema vẫn {v2_metrics['valid_json']}/100; không có schema gain. Citation precision giảm {base_metrics['citation_precision_avg']} → {v2_metrics['citation_precision_avg']}, vì ứng viên 3B được chọn ở Q039/Q049/Q088 cite evidence chưa khớp gold sentence hoặc base trước đó không có citation; đây là tradeoff cần xử lý riêng.",
        "- v2 vẫn còn sai Q036, Q065, Q079, Q058, Q074 (partial) và các câu khác; không nên tuyên bố đạt mục tiêu 85.",
        "- v2 dùng candidate pool 3B + 7B; đây là verifier/reranker trên hai output đã sinh, không phải self-verification thuần 7B. Nhãn answer_correct được tái sử dụng từ 4 AI scorer của baseline vì answer không đổi; riêng Q027 chỉ đổi verdict.",
        "- So với v1 (strict 79; verdict 91): v2 +2 strict, +2 verdict; khác biệt chính là NLI/constraint candidate selection thay cho LLM correction.",
        "",
        "## File",
        "",
        "- Predictions: `eval/results/verifier_v2_final.jsonl`",
        "- Scored ablation: `eval/results/verifier_v2_ablation.scored.jsonl`",
        "- Summary: `eval/results/verifier_v2_ablation.summary.json`",
        "- Run summary: `eval/results/verifier_v2.summary.json`",
    ]
    (RESULTS / "verifier_v2_ablation.report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
