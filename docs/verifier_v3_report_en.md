# Verifier v3: Deterministic Candidate Selection for Constraint-Aware RAG over HUST Admission Regulations

**Technical report — admissions-rag project — 22 December 2026**

## Abstract

Vietnamese university-admission regulations are multi-document, tabular, and revised frequently. We study answer verification in a constraint-aware retrieval-augmented question-answering pipeline over five official Hanoi University of Science and Technology (HUST) documents for the 2025–2027 admission cycles (306 indexed chunks). A qwen2.5:7b generator is a strong baseline, but LLM verifiers that rewrite its answers over-correct; a multilingual NLI gate also failed to improve a simpler policy on held-out data. We therefore freeze **Verifier v3**, a deterministic candidate selector over a qwen2.5:7b base answer and a qwen2.5:3b alternative. It never rewrites free text. It selects the alternative only when the base is invalid or abstains (or ends an open answer with a dangling list connector) and the alternative passes explicit number-grounding and count-answer constraints; one narrow yes/no polarity rule may change only the verdict label.

On a new 100-question held-out set, v3 improves **strict accuracy from 76.0 to 80.0**, verdict match from 89 to 96, and answer correctness from 77 to 80, with no strict regressions. The same +4 strict and +3 answer-correct improvements appear on the 100-question development set (77→81 strict). A blind, risk-focused human audit of 30 answer cards agrees with **all 30 AI labels** (v3 22/22, 7B 8/8). The strict gain is nevertheless not statistically significant at n=100 (exact paired McNemar p = 0.125); it is consistent in direction across two sets but needs a larger evaluation. The remaining 20 held-out failures are concentrated in table/list extraction (5), entity/date/scope/condition confusion (6), incomplete multi-part answers (4), negation/polarity (3), one low-information alternative selection, and one residual abstention. Four of the 20 failures coincide with top-5 retrieval misses, whereas the gold evidence page was retrieved for the other 16.

> **Post-review correction (22 December 2026).** The first v3 release used an over-broad yes/no polarity rule (any "không" not at the start) and substring number grounding. The rule is now limited to a standalone leading "Không" or a direct `không + question-predicate` match, and numbers are compared as whole numeric tokens. Corrected held-out results: strict 80 (unchanged), verdict match 96 (was 97), answer correct 80, and 9 changed items (8 3B selections, one polarity relabel; 91 keep 7B). H044 is no longer relabelled (its answer was already wrong). Seed v2 is unchanged (strict 81, verdict 95). Because this correction was prompted by inspecting held-out errors, the corrected v3 no longer has a pristine held-out set; a fresh benchmark is needed for a clean evaluation. The original pre-review values are preserved in git commit 05643e8.

> **Second review fix (22 December 2026).** Answers beginning with an affirmative "Có" or "Đúng" are never relabelled, even when a later subordinate clause contains "không". Numeric regex now keeps multiple separators in one token (`1.500.000`). Re-running all 200 dev/held-out rows produced no change in verdict or source; metrics are unchanged. Accepted limitations: paraphrased negations such as "không được phép …" after a question about "được phép …" are missed, and number formats are not normalised (`5,0` vs `5.0`). Rules are frozen under tag `verifier-v3-frozen-2026-12-22`; see `docs/verifier_v3_freeze.md`.

## 1. Introduction

Question answering over university admission regulations is high-stakes and structurally constrained. Answers depend on the admission year, the applicant's qualification route, numeric thresholds, exceptions, and tables whose rows associate a programme or subject with a value. Retrieval-augmented generation (RAG) can place the correct page in the prompt and still produce an answer with the wrong value, a missing condition, or an incorrect yes/no polarity.

Our project compares local generators and verifiers under one reproducible evaluation protocol. Earlier experiments had two lessons. First, larger generators do not dominate everywhere: qwen2.5:7b is stronger overall than qwen2.5:3b, but the 3B model remains correct on some questions where the 7B model fails. Second, adding an LLM or NLI verifier is not automatically beneficial. An aggressive qwen2.5:3b verifier corrected some failures but also flipped correct verdicts and truncated correct answers. A multilingual NLI gate raised development accuracy but failed to beat a simpler policy on held-out data. Self-verification is therefore treated as an empirical question rather than a safe add-on.

The present report freezes **Verifier v3**, the current system of record. The guiding questions are:

- **RQ1:** Can deterministic, constraint-based selection between two generated candidates improve strict answer accuracy over the 7B generator alone on held-out questions?
- **RQ2:** Which failure modes remain, and are they retrieval failures, table-reading failures, or other reasoning/selection failures?
- **RQ3:** Do earlier LLM and NLI verifiers add value compared with the simpler deterministic selector?

**Contributions.** (i) A new AI-reviewed, human-spot-checked 100-question held-out set with verified source quotes and year/type metadata. (ii) A deterministic candidate-selection verifier that uses no NLI model and no LLM at verification time. (iii) A held-out evaluation with paired statistics and a blind human answer-scoring audit. (iv) A structured error analysis of the 20 remaining failures. (v) An explicit negative result: the NLI design tested here does not generalise better than deterministic selection. (vi) A post-review correction log that separates the pre-review and corrected numbers.

## 2. Data and evaluation

### 2.1 Corpus and retrieval

The corpus contains five indexed HUST documents: 2025 and 2026 undergraduate admission information, the 2026 admission regulation, the 2026 talent-admission (XTTN) regulation, and the 2027 draft admission plan. It has 306 chunks. `HUST-2026-CAPNHAT`, a scanned update without a text layer, is not indexed and is a known coverage limitation.

All systems use BM25 retrieval with top_k = 5 and filtering by the question's admission year. Both generators receive the same prompt-v3 context format and answer schema. On the held-out set, the gold evidence page appears among the top-5 retrieved pages for **96/100** questions. The four top-5 page misses are H002, H088, H094, and H100; all four are among the v3 failures analysed in Section 5.

### 2.2 Development set: seed v2

Seed v2 contains 100 questions (Q001–Q100), 99 with gold evidence and one intentionally `insufficient` question. All 100 questions went through AI cross-review and full human question review. The set is small enough to inspect and was used to design the answer prompt, the earlier verifiers, and the v3 rules. It is a **development** set, not a clean test set.

Composition: 2025: 15, 2026: 68, 2027: 17. Question types: condition 45, numeric 25, lookup 15, version 9, negation 5, missing-info 1. Gold labels: entailed 93, contradicted 6, insufficient 1.

### 2.3 Held-out set: seed v3

The held-out set contains 100 new questions (H001–H100) written from the same five documents. It was authored after seed-v2 experiments and was not used to design the original v3 rules or prompts. Four AI reviewers independently reviewed all 100 items; their 7 findings were resolved before freezing (duplicate H018/H034, three question-type errors, one answer-leaking preamble, and one scope/evidence mismatch). The final set has **127 gold-evidence quotes**, all verified against their cited page. A 30-question human spot-check found 30/30 OK (one note on H098 was checked and documented). The other 70 items are AI-reviewed but were not individually human-reviewed. Selected held-out cases were inspected during the 22 December polarity-guard correction, so the corrected v3 metrics are post-review rather than pristine.

| Property | Held-out seed v3 |
|---|---:|
| Questions | 100 |
| 2025 / 2026 / 2027 | 25 / 70 / 5 |
| Question types | lookup 27, condition 25, numeric 25, negation 13, version 10 |
| Gold labels | entailed 87, contradicted 13 |
| Gold `insufficient` items | 0 |
| Evidence quotes verified | 127/127 |
| AI question review | 100/100 |
| Human question spot-check | 30/30 OK |

The held-out set is independent of the development questions, but shares the document collection, language, and broad task distribution. Its 2027 coverage is limited by the small 2027 plan. It contains no gold-`insufficient` item, so true abstention recall cannot be measured from this set; false abstention on answerable questions can be observed.

### 2.4 Answer scoring protocol

Each generated answer was scored by four AI scorers for its 100-question set, with each scorer handling a disjoint 25-question batch. Each score has `answer_correct` ∈ {correct, partial, incorrect}, a short reason, and error tags. Scoring is content-based: a correct answer with a wrong verdict can still have `answer_correct = correct`. A paired verdict-match flag is computed separately against the benchmark gold label.

We report:

- **Answer correct** — semantic correctness of the content.
- **Verdict match** — whether the predicted verdict equals the gold verdict label.
- **Strict correct** — answer is correct **and** verdict matches. This is the primary metric.
- **Schema valid** — valid answer object with expected fields.
- **Citation precision** — fraction of cited evidence chunks that contain at least one gold sentence; answers with no citations are excluded from the mean.

The AI labels were audited by a blind human scoring pack of 30 answer cards. Cards were chosen risk-focusedly: the 10 v3 answers for the changed questions, the 8 base-7B answers for the answer-changing subset, all 4 v3 partial answers, and 8 random v3 answers (30 cards total). The model source and AI label were hidden. The human agreed with **30/30** AI labels; all 13 correct, 6 partial, and 11 incorrect labels matched. This is strong evidence that the specific labels used in the comparison are not artifacts of AI scoring, although the non-random sample cannot estimate overall scorer error.

The main comparison is v3 against the 7B base on the same 100 held-out questions. Paired significance is reported using the exact two-sided McNemar test. The development set is reported for consistency, not as independent evidence.

## 3. Candidate generators and verifier v3

### 3.1 Candidate generators

Candidates come from two local qwen2.5 models, each retrieved with BM25 top-5 and year filtering and prompted with prompt v3:

- **Base:** qwen2.5:7b.
- **Alternative:** qwen2.5:3b.

Both generate a JSON answer object with `verdict`, `answer`, `evidence_ids`, `missing`, and `year`; invalid JSON is retried once. The answer prompt uses few-shot examples, evidence snippets, and explicit reminders about exclusion rules and JSON-only output. All candidates are generated before verification. Verifier v3 does not access gold labels or gold answers.

### 3.2 Verifier v3: deterministic candidate selection

Verifier v3 is intentionally small. For a question q, base candidate b (7B), and alternative a (3B), define `alt_ok(a)` as the conjunction of:

1. a is a valid answer object with non-empty `answer` and `verdict ≠ insufficient`;
2. every numeric token in a.answer occurs somewhere in the top-5 evidence; and
3. if q asks a count ("bao nhiêu"), a.answer contains a digit after removing table references such as `Bảng 1`, `Table 1`, and `STT 1`.

The decision policy is:

1. **False-abstention rescue:** if b is invalid or has `verdict = insufficient`, and `alt_ok(a)`, use a.
2. **Dangling-list completion:** else, if q is not a yes/no question, b has answered, b.answer ends with a dangling connector (`hoặc`, `và`, `;`, `+`), and `alt_ok(a)`, use a.
3. **Narrow polarity label guard:** after selection, if the question is yes/no, the final verdict is `entailed`, the answer does not start with "có"/"đúng", and the answer directly negates the question — either it starts with a standalone "Không" followed by punctuation/end, or it contains "không" immediately followed by the first words of the predicate after "có" in the question — set the verdict to `contradicted` without changing the answer text. An arbitrary occurrence of "không" (for example "được đăng ký không quá 5 nguyện vọng" or "Có, nhưng không …") is not sufficient.
4. Otherwise keep b.

The rule changes 9/100 held-out items: 8 items switch to the 3B alternative (7 false-abstention rescues and 1 dangling-list completion) and 1 item keeps the 7B answer but changes its polarity label; 91 items remain 7B. Number grounding was also corrected to compare whole numeric tokens rather than substrings; this did not change any selected candidate in the held-out or development predictions. The verifier reads no gold data, uses no NLI, does not call an LLM, and takes about 0.006 s per question excluding candidate generation. It is therefore cheap and fully auditable.

**Important scope statement.** This is a **candidate selector / reranker over two generators**, not a pure self-verifier of the 7B answer. The alternative 3B generator is part of the system. Its cost and failure modes are part of the method.

### 3.3 Earlier verifiers and the role of NLI

- **v1 — LLM correction.** A qwen2.5:3b verifier was asked to correct the 7B answer from evidence; a conservative acceptance layer kept only safe changes. On seed v2 it reached strict 79 (vs 77). It was not rerun on held-out data.
- **v2 — deterministic constraints + NLI.** A multilingual mDeBERTa-v3 XNLI model scored candidate answers against evidence chunks; rescue and dangling selections required NLI support thresholds fixed on seed v2. v2 reached strict 81 on seed v2 but only 78 on held-out v3, where it missed rescues that v3 accepted and did not outperform deterministic selection.

The v2 NLI implementation is retained as an archive, not as the default. We do not conclude that NLI is useless; we conclude that this max-entailment gate with seed-v2 thresholds did not generalise to the held-out set.

## 4. Results

### 4.1 Held-out seed v3 (post-review results; see correction note)

| System | Answer correct | Partial | Incorrect | Verdict match | Strict | Schema valid | Citation precision |
|---|---:|---:|---:|---:|---:|---:|---:|
| qwen2.5:3b | 59 | 12 | 29 | 85 | 59 | 98 | 0.6216 |
| qwen2.5:7b | 77 | 6 | 17 | 89 | 76 | 100 | 0.6780 |
| **Verifier v3 (post-review)** | **80** | **4** | **16** | **96** | **80** | **100** | **0.6683** |
| v2 (NLI, reference) | 78 | 6 | 16 | 94 | 78 | 100 | 0.6667 |

Verifier v3 adds four strict-correct answers to the 7B base (H040, H063, H090, H093) and changes no strict-correct answer to incorrect. It improves answer correctness by three items (77→80) and verdict match by seven (89→96). Citation precision decreases slightly (0.6780→0.6683), and schema validity is unchanged at 100.

### 4.2 Development seed v2 (design set)

| System | Answer correct | Partial | Incorrect | Verdict match | Strict | Schema valid | Citation precision |
|---|---:|---:|---:|---:|---:|---:|---:|
| qwen2.5:3b | 70 | 6 | 24 | 86 | 69 | 99 | 0.5104 |
| qwen2.5:7b | 78 | 8 | 14 | 89 | 77 | 98 | 0.6646 |
| **Verifier v3** | **81** | **8** | **11** | **95** | **81** | **98** | **0.6338** |
| v2 (NLI) | 81 | 7 | 12 | 93 | 81 | 98 | 0.6452 |

On the development set, v3 fixes Q005, Q027, Q039, and Q049, with no strict regressions. The +4 strict change is the same magnitude as on held-out v3, although the absolute baseline and candidate behaviours differ (3B is much weaker on held-out data). This consistency suggests the rule is not purely a seed-v2 artefact, but the set is still only 100 questions.

### 4.3 Where the gains come from

| Trigger | Held-out n | Strict-correct v3 | Strict gains vs 7B |
|---|---:|---:|---|
| None (7B kept) | 90 | 75 | — |
| False-abstention rescue | 7 | 3 | H063, H090, H093 |
| Dangling-list completion | 1 | 1 | none (H064 was already strict-correct in 7B) |
| Polarity label guard | 1 | 1 | H040 |
| **Total** | **100** | **80** | **4** |

The four strict gains are:

- **H040** — a yes/no question where the 7B answer content was correct but its verdict was `entailed`; the polarity guard corrected the label.
- **H063** — the 7B answer said the evidence did not state a maximum scholarship; the 3B candidate correctly gave the 30 million VND value and 5 billion VND annual budget.
- **H090** — the 7B answer abstained on a tuition question; the 3B candidate gave the correct 68 million VND/year value.
- **H093** — the 7B answer was an English, self-contradictory response with an `insufficient` verdict; the 3B candidate gave the correct "end of third year" answer.

The false-abstention trigger is not high-precision: 4 of its 7 activations selected an incorrect 3B answer (H046, H079, H092, H098). Because the corresponding 7B answers were also non-strict, none of these selections caused a strict regression. The rule is thus a safe recovery mechanism on this sample, not a calibrated confidence estimator. One dangling-list trigger (H064) selected an alternative that was also strict-correct; it did not change the score.

### 4.4 Per-type comparison on held-out data

| Question type | n | 3B strict | 7B strict | v3 strict |
|---|---:|---:|---:|---:|
| condition | 25 | 15 | 22 | 22 |
| lookup | 27 | 18 | 19 | 20 |
| numeric | 25 | 17 | 18 | 20 |
| negation | 13 | 3 | 9 | 10 |
| version | 10 | 6 | 8 | 8 |
| **All** | **100** | **59** | **76** | **80** |

Gains are concentrated in numeric (+2), lookup (+1), and negation (+1) questions. Condition and version accuracy are unchanged. The held-out set is dominated by 2026 questions (70); by year, v3 strict accuracy is 24/25 (2025), 51/70 (2026), and 5/5 (2027). The retained errors are therefore mainly in the larger 2026 regulatory documents.

### 4.5 Statistical uncertainty and candidate ceiling

Paired exact McNemar tests for v3 versus 7B on held-out v3 give:

- **Strict:** 4 wins, 0 losses, two-sided p = 0.125.
- **Answer content:** 3 wins, 0 losses, p = 0.25.
- **Verdict match:** 7 wins, 0 losses, p = 0.0156.

The strict gain is therefore suggestive but not statistically significant at n=100. The verdict improvement is statistically larger because label-only fixes accumulate more discordant pairs. The development set shows the same pattern (strict p = 0.125, verdict p = 0.031, content p = 0.25).

A perfect selector over the two candidate answers would reach strict 84/100 on held-out data (the union of 3B-strict and 7B-strict answers), while v3 reaches 80. v3's four strict gains include H040, a polarity fix outside that candidate union. Five 3B-only strict answers remain unused by v3: H016, H018, H023, H047, H052. These include answerable policy facts and partial multi-part answers that would require a richer selector than the three v3 triggers. On seed v2, the corresponding union is 83 and v3 reaches 81, with Q036, Q065, and Q079 left unused. The candidate pool is a substantial ceiling; improving selection remains possible without changing the generators.

### 4.6 Human validation

1. **Question quality.** Four AI reviewers scored the held-out questions; all findings were resolved. A human reviewer independently checked 30 questions and marked 30/30 OK (one note on H098 was checked against the source and both URLs returned HTTP 200). This is question-level, not answer-level, validation.
2. **Answer-label quality.** A blind 30-card audit agreed with the AI labels on 30/30 cards: 13 correct, 6 partial, 11 incorrect; v3 22/22 and 7B 8/8. The audit includes all v3-changed questions, all partial answers, and 8 random answers. It supports the labels used for the headline comparison, but is risk-focused rather than a uniform random sample of all 100 answers.

## 5. Error analysis

Verifier v3 leaves **20 non-strict held-out questions**: 16 answer-incorrect and 4 partial. The distribution below assigns one primary failure mode per case; many cases also carry multiple AI error tags (wrong fact, incomplete, off-topic, table reading, polarity, and wrong verdict).

| Primary failure mode | n | IDs | What failed |
|---|---:|---|---|
| Table/list extraction | 5 | H003, H005, H006, H007, H078 | Requested table cell or row was not extracted; output was generic or a copied wrong-row fragment. |
| Wrong entity / date / scope / condition | 6 | H002, H014, H016, H018, H092, H098 | Wrong decision number/date, wrong training track, wrong eligibility condition, wrong threshold, or K01 scope restricted to BKA. |
| Incomplete multi-part answer | 4 | H023, H047, H052, H100 | Answered one part but omitted XTTN method, interview-score procedure, degree information, or the right participation criterion. |
| Negation / polarity | 3 | H044, H079, H094 | Remaining yes/no polarity failures; H044 is an irrelevant condition list and its 7B verdict is entailed. |
| Low-information alternative selection | 1 | H046 | A 3B rescue produced only "Hình thức phỏng vấn" instead of the two interview formats. |
| Residual abstention | 1 | H088 | 7B said the fee was not in evidence although it is in the documents. |

### 5.1 Retrieval coverage

The top-5 page hit rate on held-out v3 is 96/100. The four misses (H002, H088, H094, H100) are all failures in v3. For the other 16 failures, the gold page was retrieved; these failures are in generation, answer selection, table use, or multi-part completeness rather than retrieval recall alone. Retrieval recall measured at page level is not a perfect proxy for answerability, but the distinction matters: improving table handling and candidate selection should address most remaining errors without rebuilding the retriever.

### 5.2 Failure patterns

- **Table and list extraction (5).** H003 asks for the full name of ME-GU from Bảng 2; the model returns a general statement about talent admission. H005, H006, and H007 ask for cells from the XTTN tables (bonus points, ACT formula, specialised-class score) and receive generic descriptions of XTTN instead. H078 copies a table fragment (`K01) 55 MS2 ...`) rather than the MS2 score requirement (top 25% in the combination and top 20% in Mathematics). These cases had the gold page in top-5, so the bottleneck is likely table-aware prompting/extraction rather than page retrieval. The structured "table hints" from our earlier verifier are not part of v3; this is the largest single error family.
- **Entity / date / scope / condition confusion (6).** H002 gives Decision 2797/QĐ-ĐHBK instead of 3030/QĐ-ĐHBK, and H014 gives 5730/QĐ-ĐHBK (a 2025 regulation) instead of 2466/QĐ-ĐHBK. H016 answers the ĐHCQ general conditions instead of the ĐTTX conditions. H018 lists the units that organise/issue certificates instead of the rule that the student must be under the managing unit. H092 substitutes "11 điểm" for the ĐTTX entry requirement (completion of a college/university programme with a diploma or pending-diploma confirmation). H098 says K01 applies only to BKA rather than to all admission codes. These errors require checking the exact target entity and qualifier, not merely lexical overlap.
- **Incomplete multi-part answers (4).** H023 gives only 2 of 3 ĐTTX admission methods (omits XTTN). H047 gives the maximum interview score (20) but not the averaging/rounding procedure. H052 gives the three programme models and durations but omits the degrees. H100 gives current graduation criteria rather than the criterion "participated in the 2026 THPT examination organised by the Ministry/Departments". The human audit agreed with the `partial` labels. These are likely best addressed with explicit required-slot decomposition rather than a tolerance relaxation.
- **Negation / polarity (3).** H079 says PFIEV/EEEP uses D01, and H094 says students may apply directly to talent programmes; both gold answers are "Không". H044 is a "Rô bốt và máy thông minh/IT1" exclusion question; its answer is an irrelevant condition list and its 7B verdict remains entailed. The corrected polarity guard no longer relabels H044 because its "không" is part of "không quá 3 năm", not a direct denial of the question's predicate. The guard can only relabel direct negative answers; it cannot repair a wrong positive claim emitted by the chosen candidate. One of the three (H079) is among the 8 alternative selections made by v3.
- **Selection artifacts and abstention (2).** H046 is a low-information 3B answer selected by false-abstention rescue. H088 is a residual false abstention with no alt selected (and a retrieval miss). The alternative-selection trigger is useful when the 3B answer is actually correct but has low precision: 3 of 7 false-abstention triggers fixed a strict error, while 4 selected incorrect alternatives (no strict regressions because the 7B candidate was already wrong).

### 5.3 Development-set residual errors

On seed v2, v3 has 19 non-strict items: 11 incorrect and 8 partial. The families overlap with held-out: missing required conditions (e.g. Q036, Q065), wrong facts (Q074, Q079), schema failures Q056/Q057, and polarity/abstention cases. Three 3B-only strict candidates remain unused (Q036, Q065, Q079). Development data also contain one intentional `insufficient` question (Q026), which v3 labels correctly; held-out v3 does not test gold-insufficient behaviour.

## 6. Discussion

### 6.1 What v3 is and is not

V3 is an **ensemble/reranker** with a simple, auditable decision policy. It is not a self-verifier of the 7B answer, and it cannot repair errors that both generators make. Its main advantages are interpretability, negligible inference overhead, and no dependence on an LLM judge. Its main weakness is low selection precision beyond the narrow trigger cases. Of 10 held-out items where v3 changed the source, four became strict-correct, one verdict was fixed while content remained wrong, one alternative was also correct, and four alternatives were wrong. The absence of strict regressions is reassuring but does not imply that arbitrary source changes are safe.

### 6.2 Why NLI did not become the main system

The NLI gate used maximum entailment over top-5 evidence with thresholds fixed on seed v2. On held-out v3 it reached strict 78 versus 80 for v3 and 76 for 7B. It missed rescue cases such as H063 and H093, where unconditional deterministic rescue found correct 3B answers. This is a narrow evaluation of one NLI design, but it is enough to justify the frozen decision: do not use the NLI gate as the main verifier. A future NLI experiment should operate on decomposed claims, be calibrated on a separate dataset, and be evaluated as a selector with explicit abstention rather than as a rewriter.

### 6.3 Statistical and evaluation limitations

- **Sample size and power.** Strict gains of +4 on each of two 100-question sets are consistent, but neither is significant at 0.05 (p = 0.125). The verdict gain is larger because label fixes are more frequent. We report the effect as modest and provisional.
- **Single university, small source set.** Five HUST documents and one school; 2027 has only five held-out items. Results may not transfer to other universities or document collections.
- **Scoring.** Each 100-answer set was judged by four AI scorer batches, 25 questions each; it is not four independent judges per item. The blind human audit agrees on 30/30 cards but is risk-focused and covers only 30 answer cards; there is no full human evaluation of all 100.
- **Question human review.** Thirty held-out questions were human spot-checked; 70 were AI-reviewed only. The question-level human sample is separate from the answer-label audit.
- **Coverage.** `HUST-2026-CAPNHAT` is an unindexed scan; all 2026 answers depend on the indexed TTTS/QC/XTTN texts. The 2027 plan is a draft. There are no Ministry of Education documents in the corpus.
- **Benchmark composition.** Held-out v3 has no gold-insufficient items, so it tests false abstention but not true abstention recall. Cross-year parallel items exist by design. The pre-review v3 ablation used this set without tuning; the post-review polarity correction inspected held-out cases, so the corrected numbers are diagnostic rather than a pristine holdout.
- **Cost.** Candidate generation dominates. In this local 4GB-VRAM setup, held-out 7B generation averaged 53.7 s/question (median 53.3 s) and 3B generation averaged 7.1 s; v3 verification was 0.007 s/question excluding generation. These times are hardware- and prompt-dependent.

### 6.4 Future work

The error analysis suggests concrete next steps: (i) table-aware retrieval and prompting, including row/cell spans, for H003/H005/H006/H007/H078; (ii) explicit required-slot decomposition for multi-part questions; (iii) deterministic verification of decision numbers, dates, and scope; (iv) calibrated selection with a larger held-out set and human answer review across all 100 questions; (v) an NLI design that verifies atomic claims and is calibrated on separate data. The candidate-pool ceiling (84 strict on held-out union of 3B and 7B) shows that better selection can add value even before changing generators.

## 7. Conclusion

Verifier v3 is frozen as the main system: a deterministic, NLI-free candidate selector that recovers grounded 3B answers when the 7B baseline abstains or leaves a dangling list, and applies a narrow polarity label rule. On held-out v3 (post-review) it improves strict accuracy from 76 to 80, answer correctness from 77 to 80, and verdict match from 89 to 96, with no strict regressions. The same +4 strict improvement appears on seed v2. A blind human audit supports the AI labels on 30/30 answer cards. The gain is small and not statistically significant at n=100; the remaining errors are dominated by table/list extraction, entity/date/scope confusion, incomplete multi-part answers, and negation. V3 is a useful, auditable baseline for constraint-aware RAG, not a solved verifier.

---

## Appendix A. Remaining held-out v3 failures (20 items)

| ID | Type | Answer | Primary failure mode | Short diagnosis |
|---|---|---|---|---|
| H002 | lookup | incorrect | entity/date | Decision 2797/QĐ-ĐHBK instead of 3030/QĐ-ĐHBK; top-5 page miss. |
| H003 | lookup | incorrect | table | Does not name ME-GU; gives general talent-admission statement. |
| H005 | numeric | incorrect | table | No 48-point IELTS→SAT bonus cell; generic XTTN description. |
| H006 | numeric | incorrect | table | No ACT formula; generic XTTN statement. |
| H007 | numeric | incorrect | table | No 20-point specialised-class value; unrelated certificate text. |
| H014 | version | incorrect | entity/date | Decision 5730/QĐ-ĐHBK (2025) instead of 2466/QĐ-ĐHBK. |
| H016 | condition | incorrect | scope/condition | Answers ĐHCQ conditions, not ĐTTX general conditions. |
| H018 | condition | incorrect | scope/condition | Lists issuing units instead of certificate-validity rule. |
| H023 | lookup | partial | incomplete | Omits XTTN from the three ĐTTX methods. |
| H044 | negation | incorrect | negation/polarity | Answer is an irrelevant condition list; its 7B `entailed` verdict is wrong too. |
| H046 | lookup | incorrect | low-info candidate | 3B rescue selected only "Hình thức phỏng vấn". |
| H047 | numeric | partial | incomplete | Gives 20 points but not the averaging/rounding procedure. |
| H052 | lookup | partial | incomplete | Three models/durations but no degree information. |
| H078 | version | incorrect | table | Copies a table fragment instead of MS2 score requirements. |
| H079 | negation | incorrect | negation/polarity | Says PFIEV/EEEP uses D01; gold is "Không" (A00/A01/K01 only). |
| H088 | numeric | incorrect | residual abstention | Says fee missing; gold 150,000 VND non-refundable. |
| H092 | condition | incorrect | wrong fact | Says 11-point threshold; gold is diploma/completion requirement. |
| H094 | negation | incorrect | negation/polarity | Says direct application allowed; gold is "Không". |
| H098 | lookup | incorrect | wrong scope | Says K01 only for BKA; gold is all admission codes. |
| H100 | lookup | partial | incomplete | Uses "graduated from THPT" rather than participation in the 2026 exam. |

Top-5 page misses among these 20: **H002, H088, H094, H100**. All other 16 had the gold page retrieved.

## Appendix B. Reproduction and artifacts

### V3 final-path command

```powershell
python tools\run_verifier_v3.py `
  --questions eval\questions_holdout_v3.jsonl `
  --base eval\results\answer_holdout_v3_qwen2.5-7b.jsonl `
  --alt eval\results\answer_holdout_v3_qwen2.5-3b.jsonl `
  --out eval\results\verifier_v3_final_holdout_v3.jsonl `
  --summary eval\results\verifier_v3_holdout_v3.summary.json
```

### Key artifacts

- `src/admissions_rag/candidate_verifier_v3.py` — deterministic decision logic.
- `tools/run_verifier_v3.py` — held-out/dev runner.
- `docs/verifier_v3_spec.md` — short specification and result summary.
- `eval/questions_holdout_v3.jsonl` — 100 held-out questions and evidence.
- `eval/results/heldout_v3_ablation.report.md` — full ablation report (pre-review numbers; see correction note).
- `eval/results/verifier_v3_analysis.json` — report statistics, per-type/year breakdowns, paired tests, failure lists.
- `eval/holdout_v3_human_answer_review_30.md` — blind human answer-label audit.
- `eval/results/answer_scoring_spotcheck30_agreement.json` — AI/human agreement details.

### Primary sources

- HUST. *Thông tin tuyển sinh đại học năm 2025*.
- HUST. *Thông tin tuyển sinh đại học năm 2026*.
- HUST. *Quy chế tuyển sinh đại học năm 2026*.
- HUST. *Quy định xét tuyển tài năng năm 2026*.
- HUST. *Phương án tuyển sinh đại học chính quy dự kiến năm 2027*.

The source URLs and per-question evidence pages are stored in `eval/questions_holdout_v3.jsonl` and `data/sources_manifest.json`.
