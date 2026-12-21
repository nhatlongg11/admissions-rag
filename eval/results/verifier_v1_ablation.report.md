# Constraint-Aware Verifier v1 — ablation (100 câu seed v2)

Base: qwen2.5:7b, prompt v3, BM25 top_k=5. Verifier: qwen2.5:3b verifier (prompt v2) + conservative acceptance guardrails v1.

- Base: correct 78 / partial 8 / incorrect 14; verdict match 89; strict 77; valid 98.
- V1: correct 79 / partial 7 / incorrect 14; verdict match 91; strict 79; valid 98.
- Accepted changes: Q027 (polarity label guard), Q049 (false-abstention rescue).
- Strict fixed: Q027, Q049; strict regressed: none.
- Raw aggressive verifier: 92/100 verified, 8 fallback; changed answer in 5 cases, verdict in 9 cases. Most aggressive changes were unsafe and rejected; see guardrails below.
- Scoring: unchanged items reuse the base 7B 4-AI-scorer labels; the two accepted changes were checked against gold in `tools/finalize_verifier_v1.py`. Q074 = partial remains from the full 7B scoring.

## Guardrail policy

- Keep base answers unchanged for answered items.
- False-abstention rescue: only use a valid verifier answer when base was `insufficient`/invalid and the verifier gives a supported answer.
- Yes/no polarity guard: fix only the case where base verdict is `entailed`, the base answer explicitly negates the proposition and does not start with an affirmative marker, and the verifier verdict is `contradicted`.
- All other aggressive LLM-verifier changes were rejected after pilot inspection (Q002, Q010, Q015, Q018, Q035, Q045, Q050, Q061, Q079, Q090 etc.).

## Result

- Gain on this dataset is small: **strict +2** (Q027 verdict, Q049 answer/verdict). The LLM verifier did not independently deliver broad improvement; most aggressive changes were unsafe.
- The 7B-as-verifier pilot was stopped early after over-correction (e.g., Q002/Q010 changed wrong); 3B verifier completed full 100 but also required strict guardrails.
- Specific examples of rejected aggressive changes in the 3B full run:
  - Q015, Q018, Q035, Q050, Q061, Q090: base was correct; verifier flipped the verdict wrongly.
  - Q045, Q079: base had the full condition/value; verifier removed part of it.
  - Q013: verifier flipped verdict but base answer content was still wrong (no strict gain).
- The only accepted verifier changes were Q027 (base answer content already correct; verdict fixed) and Q049 (base abstained; verifier supplied the correct answer).

## Caveats

- Only two changed outputs were adjudicated in this finalizer; unchanged outputs reuse the base 4-scorer labels.
- Human spot-check / independent verification of Q027/Q049 and verifier behavior is still recommended.

## Files

- Raw verifier run: `eval/results/verifier_v1_qwen2.5-3b.jsonl`
- Final v1 predictions: `eval/results/verifier_v1_final.jsonl`
- Scored ablation: `eval/results/verifier_v1_ablation.scored.jsonl`
- Summary: `eval/results/verifier_v1_ablation.summary.json`
