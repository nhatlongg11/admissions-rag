# Holdout v3 review 4 — H076–H100

Reviewed `eval/questions_holdout_v3.jsonl` IDs H076–H100 against `data/processed/HUST-2026-TTTS.txt` (all 25 items cite this document).

Checks performed:
- Every evidence quote was re-verified as an exact substring of its cited page after whitespace normalization; all page numbers are correct.
- No same-fact duplicate with seed v2 (`eval/questions.jsonl`). The seed's closest items are Q045 (MS2, 2025), Q053 (integrated Cử nhân–Thạc sĩ, 2027), Q020 (THPT combinations 2026), and Q021/Q032 (Troy English requirements), all of which ask different facts or belong to another year/document.
- Cross-year duplicates inside holdout v3 exist with the 2025 TTTS batch (e.g. H076↔H051, H083↔H056, H089↔H067, H093↔H070). These are allowed cross-year variants and the 2026 side is supported by the 2026 document.
- No within-batch same-fact duplicates.
- Source caveat (not counted against any item): the repo notes that `HUST-2026-CAPNHAT` (QĐ 6888/QĐ-ĐHBK, 25/06/2026) is an unindexed scan and could supersede 2026 fee/condition facts; these items can only be checked against the indexed HUST-2026-TTTS.

## H076 — OK
Quote on p.25 gives khoảng 70-80 tỷ đồng for the KKHT fund; answer and `entailed` label match. 2025 counterpart H051 is a permitted cross-year variant.

## H077 — OK
Section 2.4 and the p.4 sentence identify Giám đốc đại học as the decision-maker based on the thí sinh's hồ sơ; answer is fully supported.

## H078 — OK
The p.5 MS2 requirement (top 25% by tổ hợp score and top 20% by Toán score; threshold announced after the 2026 THPT exam) is quoted accurately and reproduced in full; `version` type reflects the documented change from 2025.

## H079 — OK
The EEEP row on p.7 lists XTTN (PFIEV), ĐGTD and THPT combinations A00 (Gốc), A01, K01 with no D01; the "Không" answer and `contradicted` label for this yes/no item are correct.

## H080 — OK
The p.25 text states the Troy-linked program is awarded by ĐH Troy; answer matches. No seed duplicate (seed Q021/Q032 concern IELTS, not the awarding institution).

## H081 — OK
The p.24 item b) gives 5,5 năm and the Cử nhân (đại học) + Kỹ sư (bậc 7) degrees; answer matches.

## H082 — OK
The p.24 item c) gives 5,5 năm; the extra degree details in the gold answer are also in the quote, so nothing is unsupported. The 2027 plan variant in seed Q053 is a different year/document.

## H083 — OK
The p.24 ELITECH list has three bullets: English-taught/language-enhanced, PFIEV, and tài năng; the gold's compressed "3 loại" answer is faithful to the source structure.

## H084 — OK
The p.26 sentence states 2 levels corresponding to 50% and 100% học phí; answer matches.

## H085 — OK
The p.26 "Đối tượng cấp Học bổng" sentence is reproduced in the gold answer without losing qualifiers (sinh viên/học viên kỹ sư chuyên sâu đặc thù, ĐATN, local benefit).

## H086 — OK
The p.25 text says KKHT is xét theo học kỳ, not theo năm học; the "Không" answer and `contradicted` label for this yes/no item are appropriate.

## H087 — OK
The p.26 subsection a) gives tối đa 30 triệu đồng/sinh viên and 5 tỷ đồng annual funding from HUST's own budget; answer matches.

## H088 — OK
Section III (p.40) is the ĐTTX section; its p.43 item 8 states 150.000 đồng/thí sinh and không hoàn lại. Answer matches.

## H089 — OK
The p.2 "Mã cơ sở đào tạo trong tuyển sinh: BKA" supports the one-token answer.

## H090 — OK
Table 4 (Elitech, p.22) lists "Khoa học Dữ liệu và Trí tuệ nhân tạo ~68" under the unit triệu đồng/năm, and p.20 fixes the 2026-2027 academic year for K71; answer is supported.

## H091 — OK
The p.24 sentence caps the average increase for all programs at 10% per year; answer matches.

## H092 — OK
The p.40 ngưỡng đầu vào requires completion of a cao đẳng or đại học program plus a diploma or a pending-diploma confirmation; answer matches.

## H093 — OK
The p.24 sentence states cuối năm thứ 3, tùy theo điều kiện cho phép; answer matches.

## H094 — OK
The p.25 text says talent programs are selected after trúng tuyển and nhập học; the "Không" answer to direct application and `contradicted` label are correct for this yes/no item.

## H095 — OK
The p.43 rule requires a certificate from B1 upward under the Vietnamese foreign-language framework, still valid at application time; the question asks only about the certificate route, and the other routes are recorded in notes.

## H096 — OK
The p.40 sentence says successful candidates are recognized as trúng tuyển có điều kiện and must complete supplementary courses; answer matches.

## H097 — OK
The p.25 ELITECH bullet states 19 programs taught by English; the p.24 section heading supplies the ELITECH scope. Answer is supported.

## H098 — OK
The p.4 K01 paragraph states the combination is used for tất cả các mã tuyển sinh; answer matches.

## H099 — OK
The p.25 "Học bổng loại giỏi" bullet gives the condition as kết quả học tập và rèn luyện đạt từ loại giỏi trở lên; answer matches.

## H100 — NEEDS_FIX
The answer and evidence are correct, but `question_type` is `version`: this is a plain eligibility lookup ("ai") and the 2025 TTTS has the same sentence changing only the year, so there is no version/change aspect. Change `question_type` to `lookup`; keep `gold_answer`, `gold_label` (`entailed`), and evidence unchanged.

## Counts

- OK: 24
- NEEDS_FIX: 1 (H100)
- REJECT: 0
