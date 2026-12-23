"""Join the blind human review with the private key and update held-out v4 reports.

Policy:
- The original scorer labels are preserved as the initial AI labels and their
  counts stay in the report and summary.
- The 88 reviewed unique (question, verdict, answer) cards take the human
  labels (ok -> correct, fix -> partial, reject -> incorrect).
- The original human-label JSON is kept byte-for-byte. Post-join corrections
  live in a separate corrections file and are applied only to effective labels.
- The other 110 unique cards outside the review sample keep their AI labels.
- A reviewed card applies to every system that produced that identical triple.
- No question, gold answer/label/evidence or verifier file is modified.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "eval"
RESULTS = EVAL / "results"
HUMAN_FILE = ROOT / "review_holdout_v4_2026-12-23.json"
CORRECTIONS_FILE = ROOT / "review_holdout_v4_corrections_2026-12-23.json"
STATEMENT = "Người kiểm chấm 88 thẻ; khoảng 75 thẻ có tham khảo gợi ý của một trợ lý AI (Claude), nên không phải kiểm tra độc lập."
OUTSIDE_POLICY = "Các thẻ ngoài mẫu vẫn là nhãn AI."
DECISION_MAP = {"ok": "correct", "fix": "partial", "reject": "incorrect"}
SYSTEMS = ("3b", "7b", "v3")
DISPLAY = {"3b": "3B", "7b": "7B", "v3": "v3"}
LABELS = ("correct", "partial", "incorrect")


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def dump_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def full_metrics(rows: list[dict]) -> dict:
    acc = Counter(r["answer_correct"] for r in rows)
    cps = [r["citation_precision"] for r in rows if r.get("citation_precision") is not None]
    return {
        "n": len(rows),
        "answer_correct": {k: acc.get(k, 0) for k in LABELS},
        "verdict_match": sum(bool(r["verdict_match"]) for r in rows),
        "strict_correct": sum(bool(r["strict_correct"]) for r in rows),
        "valid_json": sum(bool(r["valid_json"]) for r in rows),
        "citation_precision_avg": round(sum(cps) / len(cps), 4) if cps else None,
        "grounding_warning_rows": sum(bool(r.get("grounding_warnings")) for r in rows),
        "error_types": dict(Counter(t for r in rows for t in r["error_types"]).most_common()),
    }


def metric_block(rows: list[dict]) -> dict:
    acc = Counter(r["answer_correct"] for r in rows)
    return {
        "n": len(rows),
        "answer_correct": {k: acc.get(k, 0) for k in LABELS},
        "verdict_match": sum(bool(r["verdict_match"]) for r in rows),
        "strict_correct": sum(bool(r["strict_correct"]) for r in rows),
    }


def breakdown(post: dict[str, dict[str, dict]], questions: dict[str, dict], field: str) -> dict:
    values = sorted({str(questions[qid][field]) for qid in questions})
    return {
        value: {
            name: metric_block([post[name][qid] for qid in sorted(questions) if str(questions[qid][field]) == value])
            for name in SYSTEMS
        }
        for value in values
    }


def voice_breakdown(post: dict[str, dict[str, dict]], questions: dict[str, dict], voice: dict[str, str]) -> dict:
    return {
        value: {
            name: metric_block([post[name][qid] for qid in sorted(questions) if voice[qid] == value])
            for name in SYSTEMS
        }
        for value in sorted(set(voice.values()))
    }


def comparison(post: dict[str, dict[str, dict]], questions: dict[str, dict]) -> dict:
    ids = sorted(questions)
    s7, sv = post["7b"], post["v3"]
    return {
        "strict_fixed": [q for q in ids if sv[q]["strict_correct"] and not s7[q]["strict_correct"]],
        "strict_regressed": [q for q in ids if not sv[q]["strict_correct"] and s7[q]["strict_correct"]],
        "answer_correct_improved": [
            q for q in ids if sv[q]["answer_correct"] == "correct" and s7[q]["answer_correct"] != "correct"
        ],
        "answer_correct_regressed": [
            q for q in ids if s7[q]["answer_correct"] == "correct" and sv[q]["answer_correct"] != "correct"
        ],
        "verdict_match_improved": [q for q in ids if sv[q]["verdict_match"] and not s7[q]["verdict_match"]],
        "verdict_match_regressed": [q for q in ids if not sv[q]["verdict_match"] and s7[q]["verdict_match"]],
        "different_by_metric": {
            "strict_correct": [q for q in ids if sv[q]["strict_correct"] != s7[q]["strict_correct"]],
            "answer_correct": [q for q in ids if sv[q]["answer_correct"] != s7[q]["answer_correct"]],
            "verdict_match": [q for q in ids if sv[q]["verdict_match"] != s7[q]["verdict_match"]],
        },
        "source_counts": dict(Counter(r.get("source") for r in sv.values())),
        "trigger_counts": dict(Counter(r.get("trigger") for r in sv.values())),
    }


def overall_table(conditions: dict[str, dict]) -> list[str]:
    lines = [
        "| Hệ | Correct | Partial | Incorrect | Verdict match | Strict | JSON hợp lệ | Citation precision TB |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in SYSTEMS:
        m = conditions[name]
        ac = m["answer_correct"]
        lines.append(
            f"| {DISPLAY[name]} | {ac['correct']} | {ac['partial']} | {ac['incorrect']} | "
            f"{m['verdict_match']} | {m['strict_correct']} | {m['valid_json']} | {m['citation_precision_avg']} |"
        )
    return lines


def breakdown_tables(bd: dict) -> list[str]:
    lines: list[str] = []
    for title, data in [
        ("Theo loại câu hỏi", bd["by_type"]),
        ("Theo năm tuyển sinh", bd["by_year"]),
        ("Theo văn phong (applicant = thí sinh; formal = trang trọng)", bd["by_voice"]),
    ]:
        lines += [
            f"#### {title}",
            "",
            "| Ô | Hệ | n | Correct | Partial | Incorrect | Verdict match | Strict |",
            "|---|---|---:|---:|---:|---:|---:|---:|",
        ]
        for value, block in data.items():
            for name in SYSTEMS:
                m = block[name]
                ac = m["answer_correct"]
                lines.append(
                    f"| {value} | {DISPLAY[name]} | {m['n']} | {ac['correct']} | {ac['partial']} | "
                    f"{ac['incorrect']} | {m['verdict_match']} | {m['strict_correct']} |"
                )
        lines.append("")
    return lines


def id_list(values: list[str]) -> str:
    return ", ".join(values) if values else "(không có)"


def comparison_lines(comp: dict) -> list[str]:
    diff = comp["different_by_metric"]
    return [
        f"- Strict sửa được: {id_list(comp['strict_fixed'])}",
        f"- Strict làm hỏng: {id_list(comp['strict_regressed'])}",
        f"- `answer_correct` tốt hơn: {id_list(comp['answer_correct_improved'])}",
        f"- `answer_correct` kém đi: {id_list(comp['answer_correct_regressed'])}",
        f"- `verdict_match` tốt hơn: {id_list(comp['verdict_match_improved'])}",
        f"- `verdict_match` kém đi: {id_list(comp['verdict_match_regressed'])}",
        f"- Các câu khác nhau theo từng chỉ số: strict = {id_list(diff['strict_correct'])}; "
        f"answer_correct = {id_list(diff['answer_correct'])}; verdict_match = {id_list(diff['verdict_match'])}.",
        f"- Nguồn câu trả lời cuối của v3: `{comp['source_counts']}`; trigger: `{comp['trigger_counts']}`.",
    ]


def main() -> None:
    questions = {r["id"]: r for r in load_jsonl(EVAL / "questions_holdout_v4.jsonl")}
    voice = {r["id"]: r["voice"] for r in load_jsonl(EVAL / "questions_holdout_v4_voice_map.jsonl")}
    review_key_rows = load_jsonl(EVAL / "holdout_v4_human_review_key.jsonl")
    unique_key_rows = load_jsonl(EVAL / "scoring" / "holdout_v4_unique_key.jsonl")
    public_rows = load_jsonl(EVAL / "holdout_v4_human_review_cards.jsonl")
    key = {r["card_id"]: r for r in review_key_rows}
    unique_meta = {r["card_id"]: r for r in unique_key_rows}
    public = {r["card_id"]: r for r in public_rows}
    initial_unique_rows = load_jsonl(RESULTS / "answer_scoring_holdout_v4_unique.jsonl")
    initial_unique = {r["card_id"]: r for r in initial_unique_rows}
    initial_rows = {
        name: {r["id"]: r for r in load_jsonl(RESULTS / f"answer_scoring_holdout_v4_{name}.jsonl")}
        for name in SYSTEMS
    }
    initial_summary = json.loads((RESULTS / "heldout_v4_ablation.summary.json").read_text(encoding="utf-8"))
    human = json.loads(HUMAN_FILE.read_text(encoding="utf-8"))
    corrections_doc = json.loads(CORRECTIONS_FILE.read_text(encoding="utf-8"))

    assert human["benchmark"] == "admissions-rag holdout_v4_human_review"
    original_decisions = human["counts"]["decisions"]
    assert human["counts"]["total"] == human["counts"]["reviewed"] == len(original_decisions) == 88
    assert len(key) == len(public) == 88
    assert list(key) == [f"R{n:03d}" for n in range(1, 89)]
    assert set(original_decisions) == set(key), (
        sorted(set(key) - set(original_decisions)),
        sorted(set(original_decisions) - set(key)),
    )
    assert {r["card_id"] for r in public_rows} == set(key)
    for rid, d in original_decisions.items():
        assert d["decision"] in DECISION_MAP, (rid, d)
        assert isinstance(d.get("note", ""), str), rid
    assert len(initial_unique) == 198
    assert len(review_key_rows) == len({r["source_answer_card"] for r in review_key_rows}) == 88
    assert len(unique_meta) == 198

    # The original human-label JSON stays untouched. Validate and apply the
    # separately recorded post-join corrections to an effective copy.
    assert corrections_doc["benchmark"] == human["benchmark"]
    assert corrections_doc["original_review_file"] == HUMAN_FILE.name
    assert corrections_doc["original_review_file_sha256"].lower() == sha256(HUMAN_FILE).lower()
    correction_by_id: dict[str, dict] = {}
    for correction in corrections_doc["corrections"]:
        rid = correction["card_id"]
        assert rid in original_decisions and rid not in correction_by_id
        original = original_decisions[rid]
        assert original["decision"] == correction["from_decision"]
        assert DECISION_MAP[original["decision"]] == correction["from_answer_correct"]
        assert correction["to_decision"] in DECISION_MAP
        assert DECISION_MAP[correction["to_decision"]] == correction["to_answer_correct"]
        assert isinstance(correction["reason"], str) and correction["reason"].strip()
        correction_by_id[rid] = correction
    decisions = {rid: dict(d) for rid, d in original_decisions.items()}
    for rid, correction in correction_by_id.items():
        decisions[rid]["decision"] = correction["to_decision"]

    # Join the 88 opaque review cards to the private key and original AI label.
    joined: list[dict] = []
    reviewed_by_source: dict[str, dict] = {}
    for rid in sorted(key):
        k = key[rid]
        uid = k["source_answer_card"]
        assert uid in initial_unique and uid not in reviewed_by_source
        ai = initial_unique[uid]["answer_correct"]
        raw = decisions[rid]
        raw_original = original_decisions[rid]
        human_label = DECISION_MAP[raw["decision"]]
        entry = {
            "review_card_id": rid,
            "source_answer_card": uid,
            "question_id": k["question_id"],
            "systems": k["systems"],
            "selection_reason": k["selection_reason"],
            "ai_answer_correct": ai,
            "original_human_decision_raw": raw_original["decision"],
            "original_human_answer_correct": DECISION_MAP[raw_original["decision"]],
            "correction_applied": rid in correction_by_id,
            "correction_reason": correction_by_id[rid]["reason"] if rid in correction_by_id else None,
            "human_decision_raw": raw["decision"],
            "human_answer_correct": human_label,
            "agrees_with_ai": ai == human_label,
            "human_note": raw_original.get("note", ""),
        }
        joined.append(entry)
        reviewed_by_source[uid] = entry
    discrepancies = [r for r in joined if not r["agrees_with_ai"]]
    correction_rows = [r for r in joined if r["correction_applied"]]
    assert len(correction_rows) == len(correction_by_id)
    assert len(discrepancies) == 2, len(discrepancies)

    joined_path = RESULTS / "holdout_v4_human_review_joined.jsonl"
    discrepancies_path = RESULTS / "holdout_v4_label_discrepancies.jsonl"
    corrections_out_path = RESULTS / "holdout_v4_post_join_corrections.jsonl"
    dump_jsonl(joined_path, joined)
    dump_jsonl(discrepancies_path, discrepancies)
    dump_jsonl(corrections_out_path, correction_rows)

    # Final unique-card labels: human inside the sample, AI outside the sample.
    final_unique: list[dict] = []
    final_by_card: dict[str, dict] = {}
    for ai_row in initial_unique_rows:
        uid = ai_row["card_id"]
        meta = unique_meta[uid]
        reviewed = reviewed_by_source.get(uid)
        record = {
            "card_id": uid,
            "question_id": meta["question_id"],
            "source_systems": meta["systems"],
            "ai_answer_correct": ai_row["answer_correct"],
            "human_review_card_id": reviewed["review_card_id"] if reviewed else None,
            "human_decision_raw": reviewed["human_decision_raw"] if reviewed else None,
            "human_answer_correct": reviewed["human_answer_correct"] if reviewed else None,
            "human_note": reviewed["human_note"] if reviewed else None,
            "label_source": "human_review" if reviewed else "ai_outside_review_sample",
            "answer_correct": reviewed["human_answer_correct"] if reviewed else ai_row["answer_correct"],
            "ai_error_types": ai_row["error_types"],
            "ai_reason": ai_row["reason"],
        }
        final_unique.append(record)
        final_by_card[uid] = record
    assert len(final_unique) == 198
    assert sum(r["label_source"] == "human_review" for r in final_unique) == 88
    assert sum(r["label_source"] == "ai_outside_review_sample" for r in final_unique) == 110
    post_unique_path = RESULTS / "answer_scoring_holdout_v4_post_review_unique.jsonl"
    dump_jsonl(post_unique_path, final_unique)

    # Apply the single final card label to every system that produced the triple.
    post: dict[str, dict[str, dict]] = {name: {} for name in SYSTEMS}
    for name in SYSTEMS:
        for qid in sorted(questions):
            orig = initial_rows[name][qid]
            uid = orig["source_answer_card"]
            reviewed = reviewed_by_source.get(uid)
            final = dict(orig)
            ai_full_errors = list(orig["error_types"])
            ai_content_errors = [e for e in ai_full_errors if e != "wrong_verdict"]
            if reviewed:
                final_label = reviewed["human_answer_correct"]
                if final_label == "correct":
                    content_errors = []
                elif final_label != orig["answer_correct"]:
                    content_errors = ai_content_errors or (
                        ["incomplete"] if final_label == "partial" else ["wrong_fact"]
                    )
                else:
                    content_errors = ai_content_errors
                note = reviewed["human_note"].strip()
                reason = (
                    f"Người kiểm chọn {reviewed['human_decision_raw']} → {final_label}."
                    + (f" {note}" if note else " Không ghi chú.")
                )
                final.update(
                    {
                        "label_source": "human_review",
                        "human_review_card_id": reviewed["review_card_id"],
                        "human_decision_raw": reviewed["human_decision_raw"],
                        "human_answer_correct": final_label,
                        "human_note": reviewed["human_note"],
                        "human_label_changed": final_label != orig["answer_correct"],
                    }
                )
            else:
                final_label = orig["answer_correct"]
                content_errors = ai_content_errors
                reason = orig["reason"]
                final.update(
                    {
                        "label_source": "ai_outside_review_sample",
                        "human_review_card_id": None,
                        "human_decision_raw": None,
                        "human_answer_correct": None,
                        "human_note": None,
                        "human_label_changed": False,
                    }
                )
            errors = list(content_errors)
            if not final["verdict_match"]:
                errors.append("wrong_verdict")
            final.update(
                {
                    "ai_answer_correct": orig["answer_correct"],
                    "ai_error_types": ai_full_errors,
                    "ai_reason": orig["reason"],
                    "answer_correct": final_label,
                    "error_types": errors,
                    "reason": reason,
                    "strict_correct": bool(final["valid_json"] and final_label == "correct" and final["verdict_match"]),
                }
            )
            post[name][qid] = final

    post_summaries = {}
    label_sources = {}
    for name in SYSTEMS:
        rows = [post[name][qid] for qid in sorted(questions)]
        dump_jsonl(RESULTS / f"answer_scoring_holdout_v4_post_review_{name}.jsonl", rows)
        m = full_metrics(rows)
        post_summaries[name] = m
        (RESULTS / f"answer_scoring_holdout_v4_post_review_{name}.summary.json").write_text(
            json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        label_sources[name] = dict(Counter(r["label_source"] for r in rows))
        assert sum(label_sources[name].values()) == 100

    post_conditions = {name: full_metrics([post[name][qid] for qid in sorted(questions)]) for name in SYSTEMS}
    post_breakdowns = {
        "by_type": breakdown(post, questions, "question_type"),
        "by_year": breakdown(post, questions, "admission_year"),
        "by_voice": voice_breakdown(post, questions, voice),
    }
    post_comparison = comparison(post, questions)

    original_raw_decision_counts = dict(Counter(d["decision"] for d in original_decisions.values()))
    raw_decision_counts = dict(Counter(d["decision"] for d in decisions.values()))
    ai_sample_counts = dict(Counter(r["ai_answer_correct"] for r in joined))
    original_human_sample_counts = dict(Counter(r["original_human_answer_correct"] for r in joined))
    human_sample_counts = dict(Counter(r["human_answer_correct"] for r in joined))
    transitions = dict(Counter(f"{r['ai_answer_correct']} → {r['human_answer_correct']}" for r in discrepancies))
    original_disagreements = [
        r for r in joined if r["ai_answer_correct"] != r["original_human_answer_correct"]
    ]
    original_transitions = dict(
        Counter(f"{r['ai_answer_correct']} → {r['original_human_answer_correct']}" for r in original_disagreements)
    )
    agreement_count = len(joined) - len(discrepancies)
    human_block = {
        "statement": STATEMENT,
        "outside_sample_policy": OUTSIDE_POLICY,
        "input_file": str(HUMAN_FILE.relative_to(ROOT)).replace("\\", "/"),
        "input_sha256": sha256(HUMAN_FILE),
        "exported_at": human.get("exported_at"),
        "reviewed_cards": 88,
        "total_unique_cards": len(final_unique),
        "outside_sample_unique_cards": len(final_unique) - 88,
        "original_label_file_unchanged": True,
        "original_raw_decision_counts": original_raw_decision_counts,
        "raw_decision_counts": raw_decision_counts,
        "decision_mapping": DECISION_MAP,
        "ai_label_counts_on_sample": {k: ai_sample_counts.get(k, 0) for k in LABELS},
        "original_human_label_counts_on_sample": {k: original_human_sample_counts.get(k, 0) for k in LABELS},
        "human_label_counts_on_sample": {k: human_sample_counts.get(k, 0) for k in LABELS},
        "agreement_count": agreement_count,
        "discrepancy_count": len(discrepancies),
        "agreement_rate": round(agreement_count / len(joined), 4),
        "discrepancy_transitions": transitions,
        "discrepancies": discrepancies,
        "post_join_corrections_file": str(CORRECTIONS_FILE.relative_to(ROOT)).replace("\\", "/"),
        "post_join_corrections_sha256": sha256(CORRECTIONS_FILE),
        "post_join_correction_count": len(correction_rows),
        "post_join_corrections": correction_rows,
        "original_agreement_count": len(joined) - len(original_disagreements),
        "original_discrepancy_transitions": original_transitions,
    }
    summary = initial_summary
    summary["initial_ai"] = {
        "conditions": initial_summary["conditions"],
        "breakdowns": initial_summary["breakdowns"],
        "comparison_v3_to_7b_descriptive": initial_summary["comparison_v3_to_7b_descriptive"],
    }
    summary["human_review"] = human_block
    summary["post_human_review"] = {
        "label_policy": "human labels on 88 reviewed unique cards; initial AI labels on 110 unique cards outside sample",
        "conditions": post_conditions,
        "breakdowns": post_breakdowns,
        "comparison_v3_to_7b_descriptive": post_comparison,
        "label_sources_by_system_rows": label_sources,
    }
    summary["method"]["human_review_statement"] = STATEMENT
    summary["method"]["outside_sample_policy"] = OUTSIDE_POLICY
    summary["caveats"] = [
        "The original AI-scored labels and counts are preserved as the initial AI results; the post-review results override labels only on the 88 reviewed unique cards.",
        "The 110 unique cards outside the review sample still use initial AI labels; for system-level rows, a reviewed card's human label applies to every system sharing the identical answer triple.",
        "The original human-label JSON is unchanged; R005, R009 and R010 were changed from ok to reject in a separate corrections record applied after joining.",
        "The human review sample is risk-enriched: all cards from v3-vs-7B score-difference pairs plus 30 random remaining cards; it is not a random audit of all 100 questions.",
        "Held-out v4 is a deliberately constructed 100-question diagnostic set (55 table, 15 negation, 30 insufficient; one 2027 question), not a random sample.",
        "No statistical significance testing or generalization claim is made.",
        "No question, gold answer/label/evidence, or verifier was modified.",
    ]
    (RESULTS / "heldout_v4_ablation.summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Updated report keeps both the initial AI numbers and the post-review numbers.
    original_agreement_count = len(joined) - len(original_disagreements)
    lines = [
        "# Held-out v4 — kết quả chấm mô tả (ẩn tên hệ khi chấm)",
        "",
        "> Chấm theo mục 6 và mục 10 của `docs/heldout_v4_plan.md`. Đây là số đếm mô tả trên bộ 100 câu được chọn có chủ đích; không kiểm định ý nghĩa thống kê, không p-value, không suy rộng.",
        "> Báo cáo đã cập nhật sau khi ghép nhãn người kiểm và áp dụng các sửa nhãn riêng sau ghép: số AI chấm ban đầu được giữ nguyên; số sau khi kiểm được báo cáo riêng.",
        "",
        STATEMENT,
        "",
        OUTSIDE_POLICY,
        "",
        "## Cách chấm và ghép nhãn người kiểm",
        "",
        "- Gộp đúng bộ ba `(question, verdict, answer)` của 3B, 7B và verifier v3: 300 dòng đầu ra còn **198 thẻ nội dung duy nhất** (bỏ trùng 102 dòng).",
        "- Xáo trộn bằng seed `20261223`, gán mã thẻ `C001`–`C198`, ẩn hoàn toàn tên hệ; chia thành 8 lô và chấm `answer_correct` **một lần** cho mỗi thẻ.",
        "- `answer_correct` chỉ xét nội dung câu trả lời. Với `gold_label = insufficient`, câu nói đúng là tài liệu chưa nêu/chưa công bố/sẽ thông báo sau được tính `correct` **không phụ thuộc verdict** (mục 10).",
        "- `verdict_match` được tính riêng; `strict_correct` chỉ đúng khi `valid_json = true`, `answer_correct = correct` và `verdict = gold_label`.",
        "- JSON sai/thiếu trường bị tính `incorrect` (`schema`). Không sửa câu hỏi, gold hay verifier.",
        f"- Nhãn người kiểm được nhập từ `review_holdout_v4_2026-12-23.json` (exported_at `{human.get('exported_at')}`), ghép với khóa riêng `eval/holdout_v4_human_review_key.jsonl`. Ánh xạ: `ok` → `correct`, `fix` → `partial`, `reject` → `incorrect`.",
        f"- File nhãn gốc `review_holdout_v4_2026-12-23.json` được giữ nguyên, không ghi đè (SHA-256 `{sha256(HUMAN_FILE)}`). Các sửa đổi sau ghép khóa nằm riêng tại `review_holdout_v4_corrections_2026-12-23.json`; xem mục “Sửa nhãn sau ghép khóa”.",
        "- Trong 198 thẻ nội dung duy nhất: **88 thẻ có nhãn người kiểm** (toàn bộ mẫu đã xuất: 58 thẻ thuộc 29 cặp v3–7B khác điểm + 30 thẻ ngẫu nhiên), **110 thẻ ngoài mẫu vẫn là nhãn AI**. Một thẻ nội dung đã gộp có thể đại diện cho nhiều hệ; nhãn cuối của thẻ được áp dụng cho mọi hệ dùng cùng bộ ba.",
        "- Số AI chấm ban đầu vẫn nằm trong `eval/results/answer_scoring_holdout_v4_*.jsonl` và `answer_scoring_holdout_v4_unique.jsonl`; nhãn sau khi kiểm nằm trong các tệp `*_post_review_*.jsonl`.",
        "",
        "### Đối chiếu nhãn trên mẫu người kiểm",
        "",
        "- Số thẻ người kiểm: **88/88**; tên hệ và nhãn AI được ẩn khi người kiểm chấm.",
        f"- Trên mẫu 88 thẻ, AI ban đầu: {ai_sample_counts.get('correct', 0)} correct / {ai_sample_counts.get('partial', 0)} partial / {ai_sample_counts.get('incorrect', 0)} incorrect.",
        f"- Trên mẫu 88 thẻ, nhãn trong file gốc: {original_human_sample_counts.get('correct', 0)} correct / {original_human_sample_counts.get('partial', 0)} partial / {original_human_sample_counts.get('incorrect', 0)} incorrect (quyết định thô: {original_raw_decision_counts}).",
        f"- Trên mẫu 88 thẻ, nhãn người kiểm sau sửa: {human_sample_counts.get('correct', 0)} correct / {human_sample_counts.get('partial', 0)} partial / {human_sample_counts.get('incorrect', 0)} incorrect (quyết định thô: {raw_decision_counts}).",
        f"- Đồng thuận sau sửa: **{agreement_count}/88**; lệch nhãn: **{len(discrepancies)} thẻ** ({'; '.join(f'{k}: {v}' for k, v in transitions.items())}). Trước các sửa sau ghép: {original_agreement_count}/88 đồng thuận, {len(original_disagreements)} thẻ lệch.",
        "- Các thẻ ngoài mẫu không được người kiểm chấm lại và vẫn giữ nhãn AI.",
        "",
        "## Số AI chấm ban đầu",
        "",
        *overall_table(initial_summary["initial_ai"]["conditions"]),
        "",
        "### Phân rã mô tả — AI ban đầu",
        "",
        *breakdown_tables(initial_summary["initial_ai"]["breakdowns"]),
        "## Số sau khi người kiểm",
        "",
        "> Nhãn người kiểm (sau các sửa riêng ở mục dưới) thay thế nhãn AI trên 88 thẻ đã kiểm; 110 thẻ ngoài mẫu vẫn là nhãn AI. `verdict_match` và `strict_correct` được tính lại từ nhãn cuối; verdict của hệ không đổi.",
        "",
        *overall_table(post_conditions),
        "",
        "### Phân rã mô tả — sau khi người kiểm",
        "",
        *breakdown_tables(post_breakdowns),
        f"## Sửa nhãn sau ghép khóa ({len(correction_rows)} thẻ)",
        "",
        f"File nhãn gốc `review_holdout_v4_2026-12-23.json` được giữ nguyên (SHA-256 `{sha256(HUMAN_FILE)}`). {len(correction_rows)} sửa đổi sau được ghi thành mục riêng tại `review_holdout_v4_corrections_2026-12-23.json` và áp dụng sau khi ghép khóa:",
        "",
        "| Thẻ kiểm | Câu | Hệ dùng cùng bộ ba | Nhãn trong file gốc | Nhãn sau sửa | Nhãn AI | Lý do sửa |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in correction_rows:
        systems = ", ".join(DISPLAY[s] for s in r["systems"])
        reason = r["correction_reason"].replace("|", "\\|")
        lines.append(
            f"| {r['review_card_id']} | {r['question_id']} | {systems} | "
            f"`{r['original_human_decision_raw']}` (`{r['original_human_answer_correct']}`) | "
            f"`{r['human_decision_raw']}` (`{r['human_answer_correct']}`) | `{r['ai_answer_correct']}` | {reason} |"
        )
    lines += [
        "",
        f"## Các thẻ lệch nhãn sau sửa ({len(discrepancies)}/88)",
        "",
        "| Thẻ kiểm | Câu | Hệ dùng cùng bộ ba | Nhãn AI ban đầu | Nhãn người kiểm sau sửa | Quyết định thô sau sửa | Ghi chú người kiểm |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in discrepancies:
        systems = ", ".join(DISPLAY[s] for s in r["systems"])
        note = r["human_note"].strip().replace("|", "\\|") or "(không ghi chú)"
        lines.append(
            f"| {r['review_card_id']} | {r['question_id']} | {systems} | `{r['ai_answer_correct']}` | "
            f"`{r['human_answer_correct']}` | `{r['human_decision_raw']}` | {note} |"
        )
    lines += [
        "",
        "Ghi chú: R005, R009, R010 đã được sửa `ok` → `reject` tại mục “Sửa nhãn sau ghép khóa”; sau sửa cả ba trùng nhãn AI `incorrect` nên không còn trong bảng lệch. Các thẻ `ok` không kèm ghi chú trong tệp người kiểm.",
        "",
        "## So sánh mô tả verifier v3 với 7B",
        "",
        "### AI ban đầu",
        "",
        *comparison_lines(initial_summary["initial_ai"]["comparison_v3_to_7b_descriptive"]),
        "",
        "### Sau khi người kiểm",
        "",
        *comparison_lines(post_comparison),
        "",
        "Chênh lệch chỉ được báo cáo mô tả. Bộ 100 câu được chọn có chủ đích, một câu 2027, 15 negation, 30 insufficient; không có kiểm định ý nghĩa thống kê và không suy rộng.",
        "",
        "## Lưu ý về nhãn và gold",
        "",
        "- Không ghi nhận nghi vấn gold nào trong quá trình chấm; không có câu hỏi, gold answer/label/evidence hay verifier nào bị sửa.",
        f"- {STATEMENT}",
        "- Mẫu kiểm gồm toàn bộ thẻ của các cặp v3–7B khác điểm và 30 thẻ ngẫu nhiên; không phải chấm lại toàn bộ 198 thẻ.",
        f"- {OUTSIDE_POLICY} Cụ thể, 110/198 thẻ nội dung ngoài mẫu giữ nguyên nhãn AI ban đầu.",
        "- File nhãn gốc được giữ nguyên; các sửa nhãn sau ghép khóa được ghi riêng và áp dụng cho nhãn cuối. Nhãn AI ban đầu vẫn được lưu và báo cáo riêng.",
        "",
    ]
    (RESULTS / "heldout_v4_ablation.report.md").write_text("\n".join(lines), encoding="utf-8")

    # Keep the export manifest consistent with the already-received human review.
    manifest_path = EVAL / "holdout_v4_human_review_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["human_review_status"] = (
        "received, joined with a separate post-join corrections record, and applied to the 88 reviewed unique cards; "
        "110 unique cards outside sample remain AI-labeled"
    )
    manifest["human_review"] = {
        "statement": STATEMENT,
        "outside_sample_policy": OUTSIDE_POLICY,
        "exported_at": human.get("exported_at"),
        "reviewed_cards": 88,
        "agreement_count": agreement_count,
        "discrepancy_count": len(discrepancies),
        "original_label_file_unchanged": True,
        "original_label_file_sha256": sha256(HUMAN_FILE),
        "post_join_correction_count": len(correction_rows),
        "post_join_corrections_file": str(CORRECTIONS_FILE.relative_to(ROOT)).replace("\\", "/"),
        "post_join_correction_reason": correction_rows[0]["correction_reason"] if correction_rows else None,
    }
    manifest["files"]["human_review_input"] = {
        "path": str(HUMAN_FILE.relative_to(ROOT)).replace("\\", "/"),
        "sha256": sha256(HUMAN_FILE),
    }
    manifest["files"]["human_review_corrections"] = {
        "path": str(CORRECTIONS_FILE.relative_to(ROOT)).replace("\\", "/"),
        "sha256": sha256(CORRECTIONS_FILE),
        "n": len(correction_rows),
        "note": "Separate post-join corrections; the original human review JSON was not edited.",
    }
    manifest["files"]["post_join_corrections_applied"] = {
        "path": str(corrections_out_path.relative_to(ROOT)).replace("\\", "/"),
        "sha256": sha256(corrections_out_path),
        "n": len(correction_rows),
    }
    manifest["files"]["joined_human_labels"] = {
        "path": str(joined_path.relative_to(ROOT)).replace("\\", "/"),
        "sha256": sha256(joined_path),
        "n": len(joined),
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    merge_summary = {
        "statement": STATEMENT,
        "outside_policy": OUTSIDE_POLICY,
        "input": {
            "path": str(HUMAN_FILE.relative_to(ROOT)).replace("\\", "/"),
            "sha256": sha256(HUMAN_FILE),
            "exported_at": human.get("exported_at"),
            "unchanged": True,
        },
        "corrections_input": {
            "path": str(CORRECTIONS_FILE.relative_to(ROOT)).replace("\\", "/"),
            "sha256": sha256(CORRECTIONS_FILE),
        },
        "human_review": human_block,
        "initial_ai_conditions": initial_summary["initial_ai"]["conditions"],
        "post_human_review_conditions": post_conditions,
        "label_sources_by_system_rows": label_sources,
        "discrepancy_file": str(discrepancies_path.relative_to(ROOT)).replace("\\", "/"),
        "corrections_output_file": str(corrections_out_path.relative_to(ROOT)).replace("\\", "/"),
        "joined_file": str(joined_path.relative_to(ROOT)).replace("\\", "/"),
        "post_review_unique_file": str(post_unique_path.relative_to(ROOT)).replace("\\", "/"),
    }
    (RESULTS / "heldout_v4_human_review_merge.json").write_text(
        json.dumps(merge_summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "statement": STATEMENT,
        "outside_policy": OUTSIDE_POLICY,
        "original_raw_decisions": original_raw_decision_counts,
        "raw_decisions": raw_decision_counts,
        "ai_sample": human_block["ai_label_counts_on_sample"],
        "original_human_sample": human_block["original_human_label_counts_on_sample"],
        "human_sample": human_block["human_label_counts_on_sample"],
        "agreement": f"{agreement_count}/88",
        "original_agreement": f"{original_agreement_count}/88",
        "post_join_corrections": correction_rows,
        "discrepancies": discrepancies,
        "label_sources_by_system_rows": label_sources,
        "initial_ai": initial_summary["conditions"],
        "post_human_review": post_conditions,
        "comparison_post": post_comparison,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
