# Holdout seed v3 — authoring, validation and AI review summary

- Date: 2026-12-21
- Final benchmark: `eval/questions_holdout_v3.jsonl` — **100 items, H001–H100**
- Purpose: held-out evaluation set independent of the 100 seed-v2 items used to develop verifiers and scoring. Do not tune thresholds on these items.
- Current status: `holdout_v3_ai_reviewed_human_spotcheck30_ok`.

## Composition

| Year | Items |
|---|---:|
| 2025 | 25 |
| 2026 | 70 |
| 2027 | 5 |

Final type / label distribution:

- Types: lookup 27, condition 25, numeric 25, negation 13, version 10.
- Labels: entailed 87, contradicted 13, insufficient 0.

Authoring sources:

- 25 from `HUST-2025-TTTS`
- 25 from `HUST-2026-TTTS`
- 25 from `HUST-2026-XTTN`
- 20 from `HUST-2026-QC`
- 5 from `HUST-2027-PLAN`

Cross-year counterparts (e.g. 2025 vs 2026 fee, ELITECH, scholarship facts) are intentional version variants; each is supported by its own year's document. Same-year duplicate facts were removed during review (H018/H034).

## Evidence validation

- All 100 items have 127 resolved gold-evidence quotes total; every quote matches the cited page after whitespace normalization.
- All pages were resolved from the source files; no quote-crossing-page error.
- JSONL parses; each item has id, question, type, year, gold answer/label, gold evidence with doc_id/page/quote/source_url.
- The final file `eval/questions_holdout_v3.jsonl` is authoritative; it includes the AI-review fixes. Authoring drafts and the merge script were development artifacts, not part of the benchmark.

## Independent AI review (4 reviewers, 100%)

| Reviewer | Scope | OK | NEEDS_FIX | REJECT |
|---|---|---:|---:|---:|
| v3review-1 | H001–H025 | 24 | 1 | 0 |
| v3review-2 | H026–H050 | 21 | 4 | 0 |
| v3review-3 | H051–H075 | 24 | 1 | 0 |
| v3review-4 | H076–H100 | 24 | 1 | 0 |
| **Total** | **100** | **93** | **7** | **0** |

Reports: `eval/reviews/holdout_v3_review_1.md` … `_4.md`.

### Findings resolved

| ID | Finding | Resolution |
|---|---|---|
| H018 | Duplicate of H034 (same-year HSG certificate validity rule) | Kept H018; replaced H034 |
| H028 | `question_type=numeric` unsuitable for sanction question | Changed to `condition` |
| H030 | `question_type=condition` unsuitable for purpose question | Changed to `lookup` |
| H032 | Preamble leaked the year answer to second clause | Removed second clause and narrowed gold/quote to effective-date fact |
| H034 | Duplicate of H018 | Replaced with distinct XTTN diện 1.2 letter requirement (p.11); reviewer confirmed no overlap with H043/H037/seed |
| H055 | Question narrowed 26–30 triệu range to foreign-partner programs only | Widened question to the source's full category; type `numeric` |
| H100 | `question_type=version` unsuitable for eligibility lookup | Changed to `lookup` |

Post-fix distribution: lookup 27, condition 25, numeric 25, negation 13, version 10; labels 87 entailed / 13 contradicted.

## Human spot-check (completed)

- **30/30 OK**, no `Cần sửa` / `Loại bỏ`; reviewer export saved at `eval/human_review_holdout_v3_spotcheck30.json`; summary at `eval/holdout_v3_human_review_30.md`.
- Reviewed sheet: 30 items (`holdout_v3_human_spotcheck_30.md`), including all 2027 items, all AI-fixed items, and stratified 2025/2026 samples.
- H098 note: answer correct and matches 2026 program catalog (68/68 codes include K01); source URL and page 4 were verified (HTTP 200; page 4 in processed TTTS) and the note was appended to H098.
- The other 70 held-out items are AI-reviewed but not individually human-reviewed; the human spot-check requirement (20–30) is satisfied.

## Remaining limitations / next steps

- No `insufficient`-gold item is included in this 100-item set. It tests false abstention on answerable questions, but true abstention recall must be checked on seed-v2 Q026 or a separately authored missing-info subset.
- `HUST-2026-CAPNHAT` remains unindexed; 2026 facts were checked against indexed TTTS/QC/XTTN.
- Next: run clean ablations on held-out seed v3 (3B, 7B, v1, deterministic-only, v2/NLI); do not tune thresholds on this set.
- **Clean ablation completed (3B, 7B, verifier v3 deterministic, v2/NLI):** 7B strict 76; **verifier v3 = deterministic-only 80 (+4)**; v2 78 (+2). NLI gate did not beat deterministic-only on held-out. Full report: `eval/results/heldout_v3_ablation.report.md`; v1 was not rerun on held-out. Human answer-scoring spot-check pack: `eval/review_pack_answer_holdout_v3_30.html` (pending).

## Authoring/review artifacts

- Reviewer reports: `eval/reviews/holdout_v3_review_1.md` … `holdout_v3_review_4.md`.
- Human spot-check sheet: `eval/holdout_v3_human_spotcheck_30.md`.
