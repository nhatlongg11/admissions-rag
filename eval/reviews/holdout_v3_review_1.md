# Holdout v3 review 1 — H001–H025

- Scope: `eval/questions_holdout_v3.jsonl`, IDs H001–H025 only.
- Sources checked: `data/processed/HUST-2027-PLAN.txt`, `HUST-2026-XTTN.txt`, `HUST-2026-QC.txt` (all evidence quotes re-checked on the cited pages after whitespace normalization).
- Duplicate check: compared against all 100 seed-v2 questions in `eval/questions.jsonl` and all 100 holdout-v3 questions.

## H001 — OK
HUST-2027-PLAN p.1 contains the 2027 plan title and “Hà Nội, ngày 01 tháng 12 năm 2026”; the gold date matches exactly.

## H002 — OK
HUST-2026-XTTN p.2 cites Decision 3030/QĐ-ĐHBK dated 17/03/2026 as the instrument issuing the XTTN regulation; the gold answer matches.

## H003 — OK
HUST-2026-XTTN p.5 (Bảng 2) lists the exact entry “ME-GU-Cơ khí Chế tạo máy-Griffith (Úc)”; no factual error.

## H004 — OK
HUST-2026-XTTN p.5 (Bảng 3) maps A → 9 and B → 8 on the 10-point scale; both values are correct.

## H005 — OK
HUST-2026-XTTN p.6 (Bảng 4) aligns IELTS 6.0 with 48 bonus points on the SAT 1600 scale; the two quoted fragments support the target cell.

## H006 — OK
HUST-2026-XTTN p.6 (Bảng 5) gives the ACT formula exactly as `XTTN = (ACT + ĐTNN)*100/37,8`; gold is correct.

## H007 — OK
HUST-2026-XTTN p.8 (Bảng 6) assigns 20 points to “Học hệ chuyên quy định tại điểm d khoản 1 Điều 4”; gold is correct.

## H008 — OK
HUST-2027-PLAN p.4 names the Đề án and states it was approved by the Prime Minister; gold matches the source.

## H009 — OK
HUST-2027-PLAN p.4 states that students in integrated programs all belong to the Government STEM scholarship category; the quote supports the yes answer.

## H010 — OK
HUST-2027-PLAN p.2 supports conversion to an English subject score for THPT combinations A01/D01/D07 and bonus points for SAT/TSA. The question’s “còn hiệu lực” wording is an extra narrowing not stated in this clause, but it is not contradicted and does not change the supported answer.

## H011 — OK
HUST-2027-PLAN p.1 lists the subjects and says candidates are admitted directly into majors matching the prize-winning subject; gold is complete and supported.

## H012 — OK
HUST-2026-QC p.9 states the HĐTS applies the principle of prioritizing candidates with higher prizes; gold matches.

## H013 — OK
HUST-2026-QC p.1 states the regulation takes effect from the date the issuing Decision is signed; gold is supported.

## H014 — OK
HUST-2026-QC p.1 cites Decision 2466/QĐ-ĐHBK dated 03/3/2026 issuing the 2026 regular undergraduate admissions information; gold is correct.

## H015 — OK
HUST-2026-QC p.17 assigns the adjustment authority to the University Director and states the legality constraint; gold is supported.

## H016 — OK
HUST-2026-QC p.14 (Điều 19.1) states the general conditions for Vietnamese citizens applying under the regular/adult continuing education route; gold matches.

## H017 — OK
HUST-2026-QC p.4 gives the admissions portal address `https://ts-hn.hust.edu.vn`; gold matches.

## H018 — NEEDS_FIX
H018 duplicates H034 (both 2026): the two items ask the same fact about when a provincial/city HSG certificate is valid and give the same answer (certificate issued to a student under the management of the contest’s presiding unit), sourced from QC p.8 and XTTN p.7 respectively. Keep one item and drop or replace the other (for example, retain H018 and replace H034) to remove the same-year duplicate.

## H019 — OK
HUST-2026-QC p.13 requires the reserved candidate, once able to return, to complete admission procedures and provide proof of completing duties or treatment; gold is supported.

## H020 — OK
HUST-2026-QC p.5 (Điều 3.2) applies the learning-profile assessment method to regular undergraduate candidates who already hold a regular undergraduate degree; gold matches. The phrase “muốn tuyển sinh ĐHCQ” is colloquial but understandable from context.

## H021 — OK
HUST-2026-QC p.15 limits second-regular-degree applicants to graduates of regular university programs; combined with the QC’s two training forms, the “Không” gold and `contradicted` label are supported.

## H022 — OK
HUST-2026-QC p.15 gives registration time on the online admissions system as the tie-breaker when applications exceed quota; gold is correct.

## H023 — OK
HUST-2026-QC p.14 (Điều 20.2) lists XTTN, THPT-result admission and ĐGTD-result admission for ĐTTX candidates who completed THPT; all three are named.

## H024 — OK
HUST-2026-QC p.10 states that after the XTTN registration deadline the system closes and information can no longer be edited; the no answer and `contradicted` label are supported.

## H025 — OK
HUST-2026-QC p.10 states that approved 1.3 profiles receive a 1.3 score usable for all registered majors; gold matches.

## Summary

- **OK:** 24
- **NEEDS_FIX:** 1 (H018)
- **REJECT:** 0
