# CLAIMS: numbers and where they come from

# Step 1: starting numbers

Step 1 of the plan in `CLAUDE.md` (the project's working notes, not in the public repository). Checked on 2026-12-25 at commit `3a1e764`.
**Result: every starting number in `CLAUDE.md` was reproduced. No mismatch.**

No model was run. The script `paper/reproduce_claims.py` (written by Claude) reads saved
files only and writes `paper/claims_numbers.json`. The "Key" columns below are keys in that file.

## Commands (PowerShell, from the repository root)

Main check; standard library only:

```powershell
python paper/reproduce_claims.py
```

Optional: also rerun the frozen verifier on the saved 3B/7B answers and compare it with the
saved verifier output. Needs `requirements.txt` and the built corpus (`python tools/build_corpus.py`).
Results go to the temp folder, so no existing file is overwritten.

```powershell
python tools/run_verifier_v3.py --questions eval/questions_holdout_v3.jsonl --base eval/results/answer_holdout_v3_qwen2.5-7b.jsonl --alt eval/results/answer_holdout_v3_qwen2.5-3b.jsonl --out $env:TEMP/v3.jsonl --summary $env:TEMP/v3.summary.json
```

```powershell
python tools/run_verifier_v3.py --questions eval/questions_holdout_v4.jsonl --base eval/results/answer_holdout_v4_qwen2.5-7b.jsonl --alt eval/results/answer_holdout_v4_qwen2.5-3b.jsonl --out $env:TEMP/v4.jsonl --summary $env:TEMP/v4.summary.json
```

```powershell
python paper/reproduce_claims.py --rerun-v3 $env:TEMP/v3.jsonl --rerun-v4 $env:TEMP/v4.jsonl
```

## How "strict" is computed

An answer is strict-correct when all three hold: its JSON is valid, its answer label is `correct`,
and its verdict equals the question's `gold_label`. The script recomputes this from the questions,
predictions and labels, then checks it against the stored `strict_correct` fields
(`stored_field_problems`: none).

The answer labels themselves are **not** reproduced. They are saved AI or human judgements.

## Starting numbers

| ID | Claim | `CLAUDE.md` | Recomputed (3B / 7B / v3) | Match | Key |
|---|---|---|---|---|---|
| C1 | held-out v3, strict /100 | 59 / 76 / 80 | 59 / 76 / 80 | yes | `v3_strict` |
| C2 | held-out v4, strict /100 | 18 / 40 / 28 | 18 / 40 / 28 | yes | `v4_strict` |
| C3 | v4 unanswerable, correct /30 | 5 / 25 / 10 | 5 / 25 / 10 | yes | `v4_unanswerable_strict` |
| C4 | v3 vs 7B on held-out v3, exact McNemar | p = 0.125 | p = 0.125 (4 fixed, 0 broken) | yes | `v3_mcnemar_p`, `v3_fixed`, `v3_broken` |
| C5 | v4 composition: unanswerable / negation / table | 30 / 15 / 55 | 30 / 15 / 55 | yes | `v4_types` |

## Supporting numbers from the same run

| ID | Claim | Value | Key |
|---|---|---|---|
| S1 | Held-out v3 has no question with gold label `insufficient` | 87 entailed, 13 contradicted | `v3_gold_labels` |
| S2 | v4, verifier v3 against 7B | 3 fixed, 15 broken | `v4_fixed`, `v4_broken` |
| S3 | All 15 broken answers are unanswerable questions where 7B said `insufficient` and the rescue rule replaced it | 15 / 15 / 15 | `v4_broken_by_group`, `v4_broken_7b_verdict`, `v4_broken_by_trigger` |
| S4 | v4 without the unanswerable group, strict /70 (3B / 7B / v3) | 13 / 15 / 18 | `v4_other_strict` |
| S5 | Unique v4 answer cards; cards labelled by a person | 198; 88 | `v4_unique_cards`, `v4_human_cards` |
| S6 | Verifier rerun differs from saved output, ignoring run time | 0 rows on v3, 0 rows on v4 | `v3_rerun_differs`, `v4_rerun_differs` (only with the rerun options) |

## Input files

- Questions: `eval/questions_holdout_v3.jsonl`, `eval/questions_holdout_v4.jsonl`
- 3B and 7B answers: `eval/results/answer_holdout_{v3,v4}_qwen2.5-{3b,7b}.jsonl`
- Verifier output: `eval/results/verifier_v3_final_holdout_{v3,v4}.jsonl`
- AI labels: `eval/results/answer_scoring_holdout_v3_{3b,7b}.jsonl`,
  `eval/results/answer_scoring_holdout_v4_{3b,7b,v3}.jsonl`
- Human v4 labels: `review_holdout_v4_2026-12-23.json`,
  `review_holdout_v4_corrections_2026-12-23.json`, joined by `eval/holdout_v4_human_review_key.jsonl`
- Cross-check only: `eval/results/answer_scoring_holdout_v4_post_review_{3b,7b,v3}.jsonl`

## Points to state in the paper

1. **The v4 numbers depend on which labels are used.** C2 and C3 use the final labels.

   | Labels | Strict /100 (3B / 7B / v3) | Unanswerable /30 (3B / 7B / v3) | Key suffix |
   |---|---|---|---|
   | AI only | 18 / 39 / 28 | 5 / 24 / 10 | `_ai_only` |
   | Human labels before corrections | 19 / 41 / 30 | 5 / 25 / 10 | `_human_uncorrected` |
   | **Final: human labels after 3 corrections** | **18 / 40 / 28** | **5 / 25 / 10** | none |

   The 3 corrections (R005, R009, R010) were made after the key was joined. The recorded reason is
   a mis-click. The order 7B > v3 > 3B is the same in all three rows.
2. **The final v4 labels are mixed:** 88 cards have human labels and 110 keep AI labels.
3. **"About 75 of the 88 cards used AI suggestions" cannot be recomputed.** It is only a statement
   in `eval/holdout_v4_human_review_manifest.json`; no file marks which cards.
4. **Held-out v3 is not a clean test for verifier v3.** Its rules were changed after held-out cases
   were inspected (`docs/verifier_v3_freeze.md`), so C1 and C4 are diagnostic for v3.

---

# Step 2: rescue-rule variants, abstentions, retrieved evidence

Added on 2026-12-25. **All of this is post-hoc / diagnostic:** the variants were designed after the
v4 results were seen. No model was run and no answer was relabelled. Scripts written by Claude.
Numbers below are keys in `paper/ablation_numbers.json` and `paper/retrieval_v4.json`.

## Commands (PowerShell, from the repository root)

Both need `requirements.txt` and the built corpus.

```powershell
python tools/evaluate_retrieval.py --questions eval/questions_holdout_v4.jsonl --top-k 5 --out paper/retrieval_v4.json
```

```powershell
python paper/ablation.py
```

The script stops if BM25 no longer returns the pages saved with the answers, or if the unmodified
verifier no longer gives the saved verdicts and answers. v4 uses the final labels (see step 1).

## Variants

They differ from v3 only where 7B abstained or gave invalid JSON. Everything else in v3 is kept.

- **(a) no rescue:** keep the 7B output.
- **(b) no number check:** rescue without checking numbers. The other conditions stay: the 3B answer is
  valid, not empty, does not abstain, and has a digit when the question asks for a count.
- **(c) number required:** as v3, but also reject a 3B answer with no number. In v3 such an answer
  passes the check automatically because there is nothing to compare.

## Strict-correct, and changes against 7B

Held-out v4 (keys `v4.<system>.strict`, `strict_by_group`, `fixed_*`, `broken_*`, `rescued`, `unscored`):

| System | Strict /100 | Unanswerable /30 | Negation /15 | Table /55 | Rescues | Fixed | Broken | Unscored |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 3B | 18 | 5 | 0 | 13 | - | 6 | 28 | 0 |
| 7B | 40 | 25 | 1 | 14 | - | - | - | 0 |
| v3 | 28 | 10 | 1 | 17 | 31 | 3 | 15 | 0 |
| (a) no rescue | 40 | 25 | 1 | 14 | 0 | 0 | 0 | 0 |
| (b) no number check | 22 | 4 | 1 | 17 | 38 | 3 | 21 | 0 |
| (c) number required | 32 | 14 | 1 | 17 | 25 | 3 | 11 | 0 |

For v3, (b) and (c), all fixed answers are table questions (W046, W096, W098) and all broken answers
are unanswerable questions.

Held-out v3 (keys `v3.<system>`; no unanswerable questions):

| System | Strict /100 | Rescues | Fixed | Broken | Unscored |
|---|---:|---:|---:|---:|---:|
| 7B | 76 | - | - | - | 0 |
| v3 | 80 | 7 | 4 | 0 | 0 |
| (a) no rescue | 77 | 0 | 1 | 0 | 0 |
| (b) no number check | 80 | 8 | 4 | 0 | 0 |
| (c) number required | 80 | 6 | 4 | 0 | 0 |

## Abstentions

An abstention is verdict `insufficient`. It is correct when the gold label is also `insufficient`.
Invalid JSON has no verdict and is not counted as an abstention.
Keys `abstain_total`, `abstain_correct`, `abstain_wrong`, `abstain_wrong_by_group`, `invalid_json`.

Held-out v4 (30 unanswerable, 70 answerable):

| System | Abstentions | Correct | Wrong | Wrong: table /55 | Wrong: negation /15 | Invalid JSON |
|---|---:|---:|---:|---:|---:|---:|
| 3B | 19 | 5 | 14 | 8 | 6 | 5 |
| 7B | 51 | 25 | 26 | 21 | 5 | 1 |
| v3 | 20 | 10 | 10 | 7 | 3 | 1 |
| (a) no rescue | 51 | 25 | 26 | 21 | 5 | 1 |
| (b) no number check | 13 | 4 | 9 | 6 | 3 | 1 |
| (c) number required | 26 | 14 | 12 | 7 | 5 | 1 |

Held-out v3 has no unanswerable questions, so every abstention there is wrong:
3B 5, 7B 8, v3 1, (a) 8, (b) 0, (c) 2.

## Does the retrieved evidence contain the gold quote? (v4, 70 answerable questions)

A hit means the full gold quote is inside one of the top-5 chunks, on the gold page, ignoring
differences in whitespace. Each of these questions has exactly one gold quote.
Source: `paper/retrieval_v4.json`, `summary.by_question_type`.

| Group | Questions | Quote in top 5 | Quote missing | Gold page in top 5 |
|---|---:|---:|---:|---:|
| Table | 55 | 48 | 7 | 49 |
| Negation | 15 | 13 | 2 | 13 |
| **Total** | **70** | **61** | **9** | **62** |

Missing: W036, W043 (negation); W054, W057, W068, W080, W082, W087, W100 (table).
For W100 the gold page was retrieved, but no single chunk holds the whole quote.

Wrong abstentions, split by whether the quote was retrieved (key `v4_quote.abstain_wrong_split`):

| System | Wrong abstentions | Quote in top 5 | Quote missing |
|---|---:|---:|---:|
| 3B | 14 | 12 | 2 |
| 7B | 26 | 21 | 5 |
| v3 | 10 | 8 | 2 |
| (a) no rescue | 26 | 21 | 5 |
| (b) no number check | 9 | 8 | 1 |
| (c) number required | 12 | 10 | 2 |

## Limits of step 2

1. **Retrieved does not mean the model saw it.** 19 of the 100 v4 prompts were cut before generation.
   Step 3 measures this: the quote was in the top 5 for 61 questions but in the text the model
   received for only 48.
2. A missing quote does not prove the answer is absent; it may appear in other words or on another page.
3. A wrong abstention with the quote missing may be reasonable given what the model received.
4. Variant (c) is not a proposed fix. It was designed after seeing v4 and has no clean test set.

---

# Step 3: prompt length and truncation

Added on 2026-12-25; post-hoc / diagnostic. No answer was generated and no saved prediction changed.
Script written by Claude. Numbers are keys in `paper/prompt_tokens.json`.

## Command (PowerShell, from the repository root)

Needs Ollama with both models installed, and the built corpus.

```powershell
uv run --no-project --with-requirements requirements.txt --with "gguf==0.19.0" --with "tokenizers<1" python paper/prompt_tokens.py
```

## How tokens were counted

- Prompts were rebuilt with the original code and Qwen's chat template, then tokenized with the
  tokenizer stored in the model files. 3B and 7B share it, so each prompt has the same length in both.
- **v4 check:** the log of the original run (2026-12-23, Ollama 0.40.25) has 209 requests: 200 first
  attempts and 9 retries. The count and the cut/not cut status match for all 200 first attempts.
  The relevant log lines are saved in `paper/ollama_v4_log_extract.txt`.
- **v3 check:** no log of the original run is left. Four v3 prompts were sent to Ollama 0.40.25 with
  one output token: 3038 and 3921 tokens matched, and the log reported 4135 and 5185 for the two cut ones.

## What Ollama does (0.40.25, `llm/llama_server.go`)

With `num_ctx` 4096, a prompt over 4095 tokens is reduced to **2050 tokens: the first 4 and the last
2046**. The middle is dropped. Our prompt puts the rules and the question before the evidence, so a
cut prompt loses both. The code does not report this to the user; it is only a warning in the server log.

A prompt of 4095 tokens or fewer is kept whole. If prompt plus output then reaches 4096, Ollama drops
2045 older tokens while the answer is being written ("context shift").

## Counts (same for 3B and 7B)

| | held-out v3 | held-out v4 | Key |
|---|---:|---:|---|
| Tokens: min / median / max | 3038 / 3422 / 5185 | 2788 / 3703 / 5219 | `tokens_min_median_max` |
| Over 3840 (4096 minus 256 for output) | 16 | 38 | `over_3840` |
| **Over 4095: cut before generation** | **8** | **19** | `cut`, `cut_ids` |
| Of these: question lost | 8 | 19 | `cut_question_lost` |
| Of these: rules lost | 8 | 19 | `cut_rules_lost` |
| Of these: quote was retrieved | 7 | 18 | `cut_quote_retrieved` |
| Of these: retrieved quote lost | 6 | 13 | `cut_quote_lost_ids` |
| 3841-4095: not cut at the start | 8 | 19 | `near_limit_ids` |
| Of these: context shift while answering | unknown | 4 per model | `shift_ids` |

The v4 cut prompts are 14 table and 5 negation questions. **None is an unanswerable question.**
The v3 "lost" counts assume the 0.40.25 cutting rule; see limit 1.

## Results on cut and whole prompts, strict-correct (keys `strict_cut`, `strict_whole`, `strict_by_type_whole`)

| System | v3 cut /8 | v3 whole /92 | v4 cut /19 | v4 whole /81 |
|---|---:|---:|---:|---:|
| 3B | 0 | 59 | 0 | 18 |
| 7B | 0 | 76 | 0 | 40 |
| verifier v3 | 1 | 79 | 0 | 28 |

v4, whole prompts only:

| System | Unanswerable /30 | Negation /10 | Table /41 |
|---|---:|---:|---:|
| 3B | 5 | 0 | 13 |
| 7B | 25 | 1 | 14 |
| verifier v3 | 10 | 1 | 17 |

- On the 19 cut v4 prompts 7B gave `entailed` 18 times and invalid JSON once; it never abstained (`verdicts_cut`).
- The four v4 context-shift questions: W061 and W088 are strict-correct for all three systems;
  W036 and W043 are not strict-correct for any of them, and their quotes were not retrieved (`rows`).

## Does it change the main finding?

- **No for the abstention result.** All 30 unanswerable prompts were whole and had no context shift.
  All 3 fixed and 15 broken v4 answers are on whole prompts (`v3_fixed_broken_cut`).
- **No for 7B's 26 wrong abstentions.** All are on whole prompts, and in 21 the model received the full quote
  (`abstain_wrong`, `abstain_wrong_quote_seen`).
- **Yes for table and negation scores.** 19 of these 70 questions could not be answered fairly,
  because the model never received the question. They measure a pipeline fault, not table reading or negation.
- **Slightly for held-out v3.** One of the verifier's 4 fixes (H040) is on a cut prompt.

Quote in the text the model received (key `quote_seen_by_type`: seen, retrieved, questions):

| v4 group | Questions | Retrieved | Received by the model |
|---|---:|---:|---:|
| Table | 55 | 48 | 39 |
| Negation | 15 | 13 | 9 |
| **Total** | **70** | **61** | **48** |

## Limits of step 3

1. **The v3 cutting rule is inferred.** Held-out v3 was run by 2026-12-21, before Ollama was reinstalled
   on 2026-12-22, and the earlier version is unknown. The 8 prompts exceed the window under any version,
   but which part was dropped is not proven.
2. A cut prompt scoring 0 does not show it would be correct if whole. That needs a new run.

---

# Step 4: rerun with num_ctx 8192 (post-hoc)

`rerun_ctx8192.py` stops if `src/` differs from the original v4 run, so generating answers again needs commit `32f4d90`
or earlier for `src/`. The analysis scripts work on the current code.

Plan: `paper/RERUN_PLAN.md`. Run 2026-12-25; 400 answers, no prompt cut, no infrastructure error (`manifest.json`).
All values: `paper/rerun_ctx8192/numbers.json`; full old/new tables: `report.md` in the same folder.

```powershell
$env:PYTHONUTF8=1; uv run --no-project --with-requirements requirements.txt --with "gguf==0.19.0" --with "tokenizers<1" python paper/rerun_report.py
```

"Final" is the main result. It applies `review_corrections_2026-12-25.json`: five cards (R049, R063, R080, R086, R101)
go from correct to partial, because the answer is only "Không" and `SCORER_RUBRIC_V4.md` calls that partial.
"Submitted" is the author's file before this correction. That file is unchanged.

| Strict | Old | New (final) | New (submitted) |
|---|---:|---:|---:|
| v3 set: 3B / 7B / verifier | 59 / 76 / 80 | 65 / 82 / 85 | 66 / 82 / 85 |
| v4 set: 3B / 7B / verifier | 18 / 40 / 28 | 27 / 50 / 39 | 31 / 50 / 41 |
| v4 unanswerable /30 | 5 / 25 / 10 | 5 / 25 / 10 | 5 / 25 / 10 |
| v4 negation /15 | 0 / 1 / 1 | 0 / 3 / 3 | 4 / 3 / 5 |
| v4 table /55 | 13 / 14 / 17 | 22 / 22 / 26 | 22 / 22 / 26 |

- **Main finding kept under the rule fixed in the plan:** on the 30 unanswerable questions the verifier is still
  correct less often than 7B (10 against 25). The 15 questions it breaks are the same as before, all unanswerable.
- v4, verifier against 7B: fixes 4 (submitted: 6), breaks 15.
- Held-out v3, verifier against 7B: fixes 3, breaks 0, exact McNemar p = 0.25 (was 0.125). Not significant.
- 7B on v4 now abstains 58 times: 25 correct, 33 wrong (was 51: 25 and 26).
- Variants on v4, final (submitted): (a) 50 (50), (b) 33 (35), (c) 43 (43).
- Controls: 19 of 20 match the old label; R018 was partial, now incorrect.

## Limits of step 4

1. **Scoring source.** The author states (2026-12-25) that no AI was used for the 102 labels or the 39 notes.
   This is the author's declaration; no file in the repo can verify it.
2. The author knows the hypothesis and is not an independent scorer. Kept labels are mostly AI labels.
3. The saved v3-set labels treat a bare "Không" inconsistently (correct, partial and incorrect all occur).
4. The five corrections were made after unblinding, when the scores under both labels were known. Both are reported.
5. Answers also changed on prompts that were never cut: v3 set 4 per model; v4 set 6 (3B) and 16 (7B).
