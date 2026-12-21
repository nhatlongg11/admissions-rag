# Holdout v3 review 2 — H026–H050

Reviewed against the cited pages in `data/processed/HUST-2026-QC.txt` and `data/processed/HUST-2026-XTTN.txt`, and against seed v2 (`eval/questions.jsonl`) for duplicates. Gold quotes all match the source text; the issues below are metadata, answer leakage, and duplication.

## H026 — OK

Gold answer is supported by the quoted QC p.14 rule on recognition of foreign-issued degrees; no overlap with seed v2.

## H027 — OK

Gold answer is directly supported by the QC p.12 quote; the yes/no label `contradicted` matches the negative answer.

## H028 — NEEDS_FIX

`question_type` is `numeric`, but the question asks for a disciplinary outcome ("xử lý thế nào"), not a numeric value; the two-year ban is only part of the sanction. Change the type to `condition` or `lookup` (or rephrase to ask specifically for the ban duration if `numeric` is intended).

## H029 — OK

Gold answer reproduces the three receiving bodies in the QC p.17 quote; no seed v2 overlap.

## H030 — NEEDS_FIX

`question_type` is `condition`, but the question asks for the purpose of the equivalence table, not a conditional outcome. Change the type to `lookup`.

## H031 — OK

Gold answer is supported by the QC p.11 quote, including the 10-point scale, main-subject coefficient, and priority factors.

## H032 — NEEDS_FIX

The question's preamble ("áp dụng từ năm 2026") explicitly gives away the answer to its second clause ("được áp dụng ... từ năm nào?"), so part of the gold answer is leaked in the question. Re-identify the document by decision number/date without stating its applicability year, or drop the second clause.

## H033 — OK

Gold answer matches the XTTN p.12 repeal clause; no seed v2 overlap.

## H034 — NEEDS_FIX

This is a same-year duplicate of H018: both 2026 items ask when a provincial-level HSG certificate is valid, and both gold answers are the same rule (certificate issued to a student under the management of the organizing unit). Drop H034 or H018 (keeping one), or replace H034 with a distinct XTTN fact.

## H035 — OK

The quoted XTTN p.10 sentence supports both the 03–05 member count and the doctoral-qualification requirement.

## H036 — OK

Gold answer (15 minutes) is stated directly in the XTTN p.10 quote.

## H037 — OK

Gold answer matches the quoted XTTN p.11 consequence for dishonest or copied motivation/recommendation letters.

## H038 — OK

The two XTTN p.12 quotes together support both the post-enrollment verification context and the cancellation/legal-handling consequence.

## H039 — OK

Gold answer is directly supported by the XTTN p.10 quote on the four-point discrepancy procedure.

## H040 — OK

The quote states that the interview does not test academic knowledge; the yes/no `contradicted` label is correct.

## H041 — OK

The quote states that no information added after the deadline is accepted; the yes/no `contradicted` label is correct.

## H042 — OK

The quote states that a "Không đạt" interview result means the dossier is rejected and no XTTN score is awarded; the yes/no `contradicted` label is correct.

## H043 — OK

The XTTN p.11 quote supports the required one motivation letter and two teacher recommendation letters, including the language requirement.

## H044 — OK

The two XTTN p.4 quotes identify "Rô bốt và máy thông minh" and the exclusion list containing IT1; the gold answer and yes/no `contradicted` label follow the table rule.

## H045 — OK

Gold answer matches the quoted XTTN p.11 online-registration provision.

## H046 — OK

Gold answer matches the quoted XTTN p.10 interview format (in person or online).

## H047 — OK

The XTTN p.10 quote supports both the 20-point maximum and the averaging/rounding rule.

## H048 — OK

Gold answer (55 points) is stated directly in the XTTN p.10 quote.

## H049 — OK

Gold answer matches the quoted XTTN p.11 provision on the basis for diện 1.1 admission.

## H050 — OK

The two quotes together support publication on the XTTN account and transmission to the Ministry of Education and Training's online admission system.

## Counts

- OK: 21
- NEEDS_FIX: 4
- REJECT: 0
