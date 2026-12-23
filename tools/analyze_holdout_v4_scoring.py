"""Summarize blinded held-out v4 scoring for 3B, 7B and verifier v3.

Descriptive counts only: the deliberately chosen N=100 set is not used for
significance tests, p-values or claims of superiority.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "eval" / "results"
SYSTEMS = ("3b", "7b", "v3")
DISPLAY = {"3b": "3B", "7b": "7B", "v3": "v3"}


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def metric_block(rows: list[dict]) -> dict:
    acc = Counter(r["answer_correct"] for r in rows)
    return {
        "n": len(rows),
        "answer_correct": {k: acc.get(k, 0) for k in ("correct", "partial", "incorrect")},
        "verdict_match": sum(bool(r["verdict_match"]) for r in rows),
        "strict_correct": sum(bool(r["strict_correct"]) for r in rows),
    }


def main() -> None:
    questions = {r["id"]: r for r in load_jsonl(ROOT / "eval" / "questions_holdout_v4.jsonl")}
    voice = {r["id"]: r["voice"] for r in load_jsonl(ROOT / "eval" / "questions_holdout_v4_voice_map.jsonl")}
    scores = {
        name: {r["id"]: r for r in load_jsonl(RESULTS / f"answer_scoring_holdout_v4_{name}.jsonl")}
        for name in SYSTEMS
    }
    assert all(set(rows) == set(questions) for rows in scores.values())
    assert set(voice) == set(questions)

    conditions = {}
    for name in SYSTEMS:
        rows = [scores[name][qid] for qid in sorted(questions)]
        cps = [r["citation_precision"] for r in rows if r.get("citation_precision") is not None]
        m = metric_block(rows)
        m["valid_json"] = sum(bool(r["valid_json"]) for r in rows)
        m["citation_precision_avg"] = round(sum(cps) / len(cps), 4) if cps else None
        m["grounding_warning_rows"] = sum(bool(r.get("grounding_warnings")) for r in rows)
        m["error_types"] = dict(Counter(t for r in rows for t in r["error_types"]).most_common())
        conditions[name] = m

    def breakdown(field: str) -> dict:
        values = sorted({str(questions[qid][field]) for qid in questions})
        out = {}
        for value in values:
            qids = [qid for qid in sorted(questions) if str(questions[qid][field]) == value]
            out[value] = {name: metric_block([scores[name][qid] for qid in qids]) for name in SYSTEMS}
        return out

    by_voice = {}
    for value in sorted(set(voice.values())):
        qids = [qid for qid in sorted(questions) if voice[qid] == value]
        by_voice[value] = {name: metric_block([scores[name][qid] for qid in qids]) for name in SYSTEMS}

    s7, sv = scores["7b"], scores["v3"]
    differences = {
        "strict_correct": [qid for qid in sorted(questions) if sv[qid]["strict_correct"] != s7[qid]["strict_correct"]],
        "answer_correct": [qid for qid in sorted(questions) if sv[qid]["answer_correct"] != s7[qid]["answer_correct"]],
        "verdict_match": [qid for qid in sorted(questions) if sv[qid]["verdict_match"] != s7[qid]["verdict_match"]],
    }
    comparison = {
        "strict_fixed": [
            qid for qid in sorted(questions) if sv[qid]["strict_correct"] and not s7[qid]["strict_correct"]
        ],
        "strict_regressed": [
            qid for qid in sorted(questions) if not sv[qid]["strict_correct"] and s7[qid]["strict_correct"]
        ],
        "answer_correct_improved": [
            qid
            for qid in sorted(questions)
            if sv[qid]["answer_correct"] == "correct" and s7[qid]["answer_correct"] != "correct"
        ],
        "answer_correct_regressed": [
            qid
            for qid in sorted(questions)
            if s7[qid]["answer_correct"] == "correct" and sv[qid]["answer_correct"] != "correct"
        ],
        "verdict_match_improved": [
            qid for qid in sorted(questions) if sv[qid]["verdict_match"] and not s7[qid]["verdict_match"]
        ],
        "verdict_match_regressed": [
            qid for qid in sorted(questions) if not sv[qid]["verdict_match"] and s7[qid]["verdict_match"]
        ],
        "different_by_metric": differences,
        "source_counts": dict(Counter(r.get("source") for r in sv.values())),
        "trigger_counts": dict(Counter(r.get("trigger") for r in sv.values())),
    }

    prep = json.loads((ROOT / "eval" / "scoring" / "holdout_v4_unique_prepare_summary.json").read_text(encoding="utf-8"))
    assembly = json.loads((RESULTS / "answer_scoring_holdout_v4_assembly.json").read_text(encoding="utf-8"))
    concerns_path = RESULTS / "heldout_v4_gold_concerns.json"
    concerns = json.loads(concerns_path.read_text(encoding="utf-8")) if concerns_path.exists() else []

    summary = {
        "label": "held-out v4 (W001–W100)",
        "method": {
            "dedupe_key": prep["dedupe_key"],
            "input_rows": prep["input_rows"],
            "unique_answer_cards": prep["unique_blind_cards"],
            "merged_away": prep["merged_away"],
            "shuffle_seed": prep["seed"],
            "system_names_hidden_for_scoring": True,
            "answer_correct_scored_once_per_unique_card": True,
            "section10_verdict_independent_for_insufficient": True,
            "verdict_match_and_strict_computed_separately": True,
            "significance_tests": "none (descriptive diagnostic counts only)",
        },
        "conditions": conditions,
        "breakdowns": {
            "by_type": breakdown("question_type"),
            "by_year": breakdown("admission_year"),
            "by_voice": by_voice,
        },
        "comparison_v3_to_7b_descriptive": comparison,
        "dedupe": {
            "membership": prep["membership"],
            "unique_label_counts": assembly["label_counts"],
            "schema_normalizations": assembly["schema_normalizations"],
        },
        "gold_concerns": concerns,
        "caveats": [
            "AI-scored answer_correct labels are not human labels; the human review pack is exported separately and has not been adjudicated.",
            "Held-out v4 is a deliberately constructed 100-question diagnostic set (55 table, 15 negation, 30 insufficient; one 2027 question), not a random sample.",
            "No statistical significance testing or generalization claim is made.",
            "No question, gold answer/label/evidence, or verifier was modified.",
        ],
    }
    (RESULTS / "heldout_v4_ablation.summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "# Held-out v4 — kết quả chấm mô tả (ẩn tên hệ khi chấm)",
        "",
        "> Chấm theo mục 6 và mục 10 của `docs/heldout_v4_plan.md`. Đây là số đếm mô tả trên bộ 100 câu được chọn có chủ đích; không kiểm định ý nghĩa thống kê, không p-value, không suy rộng.",
        "",
        "## Cách chấm",
        "",
        f"- Gộp đúng bộ ba `(question, verdict, answer)` của 3B, 7B và verifier v3: {prep['input_rows']} dòng đầu ra còn **{prep['unique_blind_cards']} thẻ nội dung duy nhất** (bỏ trùng {prep['merged_away']} dòng).",
        f"- Xáo trộn bằng seed `{prep['seed']}`, gán mã thẻ `C001`–`C{prep['unique_blind_cards']:03d}`, ẩn hoàn toàn tên hệ; chia thành 8 lô và chấm `answer_correct` **một lần** cho mỗi thẻ.",
        "- `answer_correct` chỉ xét nội dung câu trả lời. Với `gold_label = insufficient`, câu nói đúng là tài liệu chưa nêu/chưa công bố/sẽ thông báo sau được tính `correct` **không phụ thuộc verdict** (mục 10).",
        "- `verdict_match` được tính riêng; `strict_correct` chỉ đúng khi `valid_json = true`, `answer_correct = correct` và `verdict = gold_label`.",
        "- JSON sai/thiếu trường bị tính `incorrect` (`schema`). Không sửa câu hỏi, gold hay verifier.",
        "",
        "## Kết quả tổng",
        "",
        "| Hệ | Correct | Partial | Incorrect | Verdict match | Strict | JSON hợp lệ | Citation precision TB |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in SYSTEMS:
        m = conditions[name]
        ac = m["answer_correct"]
        lines.append(
            f"| {DISPLAY[name]} | {ac['correct']} | {ac['partial']} | {ac['incorrect']} | {m['verdict_match']} | {m['strict_correct']} | {m['valid_json']} | {m['citation_precision_avg']} |"
        )

    lines += [
        "",
        "## Phân rã mô tả",
        "",
    ]
    for title, data in [
        ("Theo loại câu hỏi", summary["breakdowns"]["by_type"]),
        ("Theo năm tuyển sinh", summary["breakdowns"]["by_year"]),
        ("Theo văn phong (applicant = thí sinh; formal = trang trọng)", by_voice),
    ]:
        lines += [
            f"### {title}",
            "",
            "| Ô | Hệ | n | Correct | Partial | Incorrect | Verdict match | Strict |",
            "|---|---|---:|---:|---:|---:|---:|---:|",
        ]
        for value, block in data.items():
            for name in SYSTEMS:
                m = block[name]
                ac = m["answer_correct"]
                lines.append(
                    f"| {value} | {DISPLAY[name]} | {m['n']} | {ac['correct']} | {ac['partial']} | {ac['incorrect']} | {m['verdict_match']} | {m['strict_correct']} |"
                )
        lines.append("")

    def ids(values: list[str]) -> str:
        return ", ".join(values) if values else "(không có)"

    lines += [
        "## So sánh mô tả verifier v3 với 7B",
        "",
        f"- Strict sửa được: {ids(comparison['strict_fixed'])}",
        f"- Strict làm hỏng: {ids(comparison['strict_regressed'])}",
        f"- `answer_correct` tốt hơn: {ids(comparison['answer_correct_improved'])}",
        f"- `answer_correct` kém đi: {ids(comparison['answer_correct_regressed'])}",
        f"- `verdict_match` tốt hơn: {ids(comparison['verdict_match_improved'])}",
        f"- `verdict_match` kém đi: {ids(comparison['verdict_match_regressed'])}",
        f"- Các câu khác nhau theo từng chỉ số: strict = {ids(differences['strict_correct'])}; answer_correct = {ids(differences['answer_correct'])}; verdict_match = {ids(differences['verdict_match'])}.",
        f"- Nguồn câu trả lời cuối của v3: `{comparison['source_counts']}`; trigger: `{comparison['trigger_counts']}`.",
        "",
        "Chênh lệch chỉ được báo cáo mô tả. Bộ 100 câu được chọn có chủ đích, một câu 2027, 15 negation, 30 insufficient; không có kiểm định ý nghĩa thống kê và không suy rộng.",
        "",
        "## Lưu ý về nhãn và gold",
        "",
    ]
    if concerns:
        for c in concerns:
            lines.append(f"- **{c.get('id', '?')}**: {c.get('summary', '')} Chi tiết: {c.get('detail', '')}")
    else:
        lines.append("- Không ghi nhận nghi vấn gold nào trong quá trình chấm; không có câu hỏi/gold nào bị sửa.")
    lines += [
        "- Nhãn `answer_correct` ở trên do AI scorer gán một lần trên thẻ ẩn tên hệ, chưa phải nhãn người. Các thẻ cần người kiểm được xuất riêng; chưa có nhãn người nào được ghi hay sửa trong báo cáo này.",
        "- Không có thay đổi nào đối với câu hỏi, gold answer/label/evidence hoặc verifier.",
        "",
    ]
    (RESULTS / "heldout_v4_ablation.report.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"conditions": conditions, "comparison": {k: v for k, v in comparison.items() if k != "different_by_metric"}}, ensure_ascii=False, indent=2))
    print("wrote", RESULTS / "heldout_v4_ablation.summary.json")
    print("wrote", RESULTS / "heldout_v4_ablation.report.md")


if __name__ == "__main__":
    main()
