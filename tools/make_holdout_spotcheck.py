"""Create a 30-question stratified human spot-check sheet for holdout seed v3."""
from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = ROOT / "eval" / "questions_holdout_v3.jsonl"
OUT = ROOT / "eval" / "holdout_v3_human_spotcheck_30.md"
FIXED_IDS = {"H028", "H030", "H032", "H034", "H055", "H100"}
PRIORITY_IDS = FIXED_IDS | {"H018"}


def main() -> None:
    rows = [json.loads(l) for l in QUESTIONS.read_text(encoding="utf-8").splitlines() if l.strip()]
    rng = random.Random(42)
    by_year: dict[int, list[dict]] = defaultdict(list)
    for r in rows:
        by_year[r["admission_year"]].append(r)
    chosen: list[dict] = []
    # all 2027 and the items touched by AI review
    chosen += [r for r in rows if r["admission_year"] == 2027]
    chosen += [r for r in rows if r["id"] in PRIORITY_IDS]
    chosen_ids = {r["id"] for r in chosen}
    # stratified random fill: 10 from 2025 and 15 from 2026
    for year, target in ((2025, 10), (2026, 15)):
        remaining = [r for r in by_year[year] if r["id"] not in chosen_ids]
        need = target - sum(1 for r in chosen if r["admission_year"] == year)
        if need > 0:
            by_type: dict[str, list[dict]] = defaultdict(list)
            for r in remaining:
                by_type[r["question_type"]].append(r)
            picked: list[dict] = []
            types = sorted(by_type)
            while len(picked) < need and types:
                for t in list(types):
                    if len(picked) >= need:
                        break
                    if by_type[t]:
                        picked.append(rng.choice(by_type[t]))
                        by_type[t].remove(picked[-1])
                    if not by_type[t]:
                        types.remove(t)
            chosen += picked
            chosen_ids |= {r["id"] for r in picked}
    chosen = sorted(chosen, key=lambda r: r["id"])
    assert len(chosen) == 30, len(chosen)

    lines = [
        "# Holdout seed v3 — human spot-check (30 câu)",
        "",
        "Mục tiêu: kiểm tra độc lập 30 câu trong 100 câu held-out (ưu tiên toàn bộ câu 2027 + các câu đã được AI review sửa + mẫu phân tầng 2025/2026).",
        "",
        "Với mỗi câu, đối chiếu câu hỏi, gold answer, gold label và quote nguồn. Đánh dấu:",
        "- **OK**: câu hỏi rõ, đáp án đúng theo nguồn, evidence đủ.",
        "- **CẦN SỬA**: ghi rõ lỗi (thiếu điều kiện, quote không đủ, sai năm, trùng câu...).",
        "- **LOẠI BỎ**: ghi lý do.",
        "",
        "Không cần kiểm tra lại toàn bộ tài liệu; chỉ cần đọc quote và tin cậy nguồn nếu quote khớp. Ghi kết quả vào cuối file hoặc gửi lại ID + OK/CẦN SỬA/LOẠI BỎ + ghi chú.",
        "",
    ]
    by_year = defaultdict(list)
    for r in chosen:
        by_year[r["admission_year"]].append(r)
    for year in (2027, 2025, 2026):
        lines += [f"## Năm {year}", ""]
        for r in by_year.get(year, []):
            lines += [
                f"### {r['id']} — {r['question_type']} / {r['gold_label']}"
                + (" — **AI-FIXED**" if r["id"] in FIXED_IDS else (" — **AI-FLAGGED (duplicate resolved)**" if r["id"] == "H018" else "")),
                "",
                f"**Câu hỏi:** {r['question']}",
                "",
                f"**Gold answer:** {r['gold_answer']}",
                "",
                "**Evidence:**",
            ]
            for ev in r["gold_evidence"]:
                lines.append(f"- `{ev['doc_id']}` p.{ev['page']}: “{ev['quote']}”")
            lines += ["", "**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ", "", "**Ghi chú:**", "", "---", ""]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", OUT, "with", len(chosen), "items:", ", ".join(r["id"] for r in chosen))


if __name__ == "__main__":
    main()
