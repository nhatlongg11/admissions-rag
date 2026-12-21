# Holdout v3 AI review — H051–H075 (HUST-2025-TTTS batch)

- Reviewer: v3review-3
- Date: 2026-12-21
- Scope: `eval/questions_holdout_v3.jsonl` IDs H051–H075 (25 items, all `admission_year=2025`, all evidence from `HUST-2025-TTTS`).
- Method: read each question, gold answer, label, type and evidence; checked each quote against the cited page of `data/processed/HUST-2025-TTTS.txt` (whitespace-normalized, all quotes present on the cited page); read the surrounding fee/scholarship sections and tables; checked `eval/questions.jsonl` (seed v2) and the full 75-item holdout for duplicates; checked labels, types, and question/answer clarity.

## Findings by ID

- **H051 — OK.** Quote on p. 29 states "khoảng 70-80 tỷ đồng" for the KKHT fund; numeric/`entailed` appropriate.
- **H052 — OK.** p. 26 quote fully supports the 3 models, 4/5.5-year durations and degrees; lookup appropriate.
- **H053 — OK.** p. 28 quote plus Table 10 row support that Troy-linked programs are Troy-granted while FL2 is a song bằng with Plymouth Marjon; `contradicted` correct for this yes/no question.
- **H054 — OK.** p. 22 year context plus p. 25 FL2 bullet support 51 triệu đồng/năm học, including phí ghi danh.
- **H055 — NEEDS_FIX.** The question narrows the source's category to "liên kết đào tạo quốc tế do đối tác nước ngoài cấp bằng", but the cited p. 25 text's 26–30 triệu/học kỳ applies to the union with "chương trình quốc tế có chuẩn đầu ra ngoại ngữ khác"; the same page's Table 6 marks only TROY-BA/TROY-IT as Troy-granted (~30 triệu/học kỳ), and FL2 (co-granted by ĐH Plymouth Marjon, 51 triệu/năm) is also a foreign-linked program. Fix: either ask the full Table 6 category (26–30 triệu/học kỳ) or limit the question to TROY-BA/TROY-IT (~30 triệu/học kỳ, 3 học kỳ/năm) and explicitly exclude FL2; also change `question_type` from `condition` to `numeric`/`lookup`.
- **H056 — OK.** p. 26 quote lists the three ELITECH groups exactly; lookup appropriate. (H083 is the 2026 cross-year counterpart.)
- **H057 — OK.** p. 28 quote supports selection after trúng tuyển/nhập học and posting on the university website; condition acceptable.
- **H058 — OK.** p. 29 quote supports 5–7 tỷ đồng/year from organizations/enterprises/individuals.
- **H059 — OK.** p. 29 quote says xét theo học kỳ, which denies "theo năm học"; `contradicted` correct. H060 (same scholarship, recipients) and H084 (2026 levels) are different facts, not duplicates.
- **H060 — OK.** p. 29 quote fully supports the recipient/eligibility conditions.
- **H061 — OK.** p. 29 quote supports 5 triệu đồng/ĐATN.
- **H062 — OK.** p. 29 quote supports 3 levels and 1.2/1.5 multipliers; normalizing the source typo "suất sắc" to "xuất sắc" is acceptable (noted in the item).
- **H063 — OK.** p. 29 max 30 triệu/sinh viên and p. 30 2024 budget of 5 tỷ are both supported. (H087 is the 2026 cross-year counterpart with "hàng năm"; that is a separate year-scoped item.)
- **H064 — OK.** p. 22 context plus p. 23 quote support 35–45 triệu/năm for ELITECH and 64–67 triệu/năm for IT-E10/EM-E14. Note: Table 4 on p. 24 lists 33–35 triệu/năm for the ELITECH "chương trình tài năng" subgroup (source-level inconsistency outside the cited passage); the gold follows the cited p. 23 summary, so the item is accepted as cited, but corpus owners should be aware of the table/summary conflict.
- **H065 — OK.** p. 22 quote supports 28–35 triệu/năm for chương trình chuẩn, K70, 2025–2026.
- **H066 — OK.** p. 22 quote supports 20.000 đồng/nguyện vọng. Seed Q040 (2026, 15.000 đồng) is a legitimate cross-year counterpart supported by its own year's document. `version` is defensible for a version-contrasting fee (same pattern as seed Q021), though `numeric` would also fit.
- **H067 — OK.** p. 2 quote supports BKA; lookup appropriate. (H089 is the 2026 counterpart.)
- **H068 — OK.** p. 22 context plus p. 25 "Mức học phí có thể được điều chỉnh cho các năm học sau, nhưng mức tăng trung bình ... không quá 10% mỗi năm" supports the gold; the gold preserves the source's "có thể" modal. `contradicted` is consistent with the dataset's yes/no convention (the fee is not fixed for later years).
- **H069 — OK.** Both p. 4 quotes state the thresholds are announced "sau khi có điểm thi tốt nghiệp THPT 2025".
- **H070 — OK.** p. 26 quote supports "vào cuối năm thứ 3, tùy theo điều kiện cho phép".
- **H071 — OK.** p. 18 quote supports the https://ts-hn.hust.edu.vn/ verification portal and direct submission to Ban Tuyển sinh – Hướng nghiệp. Seed Q094 uses the same sentence but asks a different fact (conversion/bonus usage), so not a same-fact duplicate.
- **H072 — OK.** p. 20 quote supports "trước 17 giờ ngày 20/08/2025". Seed Q041 (2026, 13/08/2026) is a legitimate cross-year counterpart supported by its own year's document.
- **H073 — OK.** p. 20 quote contains both URLs (https://tsa.hust.edu.vn and https://thisinh.thitotnghiepthpt.edu.vn/).
- **H074 — OK.** p. 1 quotes (Số: 5919/QĐ-ĐHBK; Hà Nội, ngày 10 tháng 6 năm 2025; Phê duyệt Thông tin tuyển sinh đại học năm 2025) support the gold; version appropriate.
- **H075 — OK.** p. 4 quote supports "Giám đốc đại học quyết định việc tiếp nhận dựa trên hồ sơ của thí sinh". (H077 is the 2026 counterpart.)

## Duplicate check

- **Seed v2:** no same-fact duplicate. The only high-overlap items flagged by the merge validation are H066 vs Q040 (2025 vs 2026 lệ phí, answers 20.000 vs 15.000) and H072 vs Q041 (2025 vs 2026 notification dates, answers 20/08/2025 vs 13/08/2026); both are cross-year variants supported by their own year's document, so acceptable per the review rules. H071 vs Q094 shares a source sentence but asks a different fact.
- **Within H051–H075:** no same-fact same-year duplicates. Pairs that share a topic are distinct facts: H053/H054 (FL2 degree-granting vs FL2 fee), H054/H055 (FL2 vs other international programs), H051/H062 (KKHT fund vs KKHT levels), H056/H064 (ELITECH types vs ELITECH fees), H058/H063 (third-party scholarships vs HUST-funded exchange scholarship), H059/H060 (TĐN frequency vs TĐN recipients), H069/H072 (threshold announcement timing vs admission-result notification timing).
- **Cross-year 2026 counterparts** (H076, H077, H083, H084, H087, H089) are in other reviewers' scope; they cover the same facts for 2026 and are acceptable if supported by the 2026 document.

## Counts

| Verdict | Count |
|---|---:|
| OK | 24 |
| NEEDS_FIX | 1 |
| REJECT | 0 |
| **Total** | **25** |

Non-OK IDs: **H055** (scope/evidence mismatch: 26–30 range applies to the broader Table 6 category, while the question narrows to foreign-granted programs; FL2 also ambiguous; type should be numeric/lookup).
