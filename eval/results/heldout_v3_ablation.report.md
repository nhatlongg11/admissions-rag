# Held-out seed v3 — ablation after review correction

> **Post-review correction (22/12/2026):** condition `deterministic` is verifier v3 after the polarity-guard and whole-token number-grounding fixes. Its held-out result is now diagnostic (the correction inspected held-out cases); the pre-review numbers are in git commit c229da7. Corrected v3: strict 80, verdict 96, sources 7B 91 / 3B 8 / 7b+polarity 1. H044 is no longer polarity-relabelled.

Base prompt v3, BM25 top_k=5, year filtering. Three candidate conditions issued from qwen2.5:7b and qwen2.5:3b; deterministic/NLI verifier selects among those candidate answers and never rewrites answers. AI answer-correctness labels reused from the new 4-scorer base scoring. The original v3 was not tuned on this held-out set; the later review correction was informed by held-out cases.

## Results

| Condition | Answer correct | Partial | Incorrect | Verdict match | Strict | Schema valid | Citation precision |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3b | 59 | 12 | 29 | 85 | 59 | 98 | 0.6216 |
| 7b | 77 | 6 | 17 | 89 | 76 | 100 | 0.678 |
| deterministic | 80 | 4 | 16 | 96 | 80 | 100 | 0.6683 |
| v2 | 78 | 6 | 16 | 94 | 78 | 100 | 0.6667 |

## Comparison to 7B

### deterministic

- Strict fixed: H040, H063, H090, H093
- Strict regressed: (none)
- Answer-correct improved: H063, H090, H093
- Answer-correct regressed: (none)
- Sources: {'7b': 91, '7b+polarity': 1, '3b': 8}
- Triggers: {'none': 91, 'polarity': 1, 'false_abstention_rescue': 7, 'dangling_list_completion': 1}

### v2

- Strict fixed: H040, H090
- Strict regressed: (none)
- Answer-correct improved: H090
- Answer-correct regressed: (none)
- Sources: {'7b': 93, '7b+polarity': 2, '3b': 5}
- Triggers: {'none': 93, 'polarity': 2, 'dangling_list_completion': 1, 'false_abstention_rescue': 4}

## Verifier run summary

```json
{
  "n": 100,
  "nli_model": "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7",
  "nli_device": "cuda",
  "nli_model_load_s": 48.6,
  "source_counts": {
    "7b": 93,
    "7b+polarity": 2,
    "3b": 5
  },
  "trigger_counts": {
    "none": 93,
    "polarity": 2,
    "dangling_list_completion": 1,
    "false_abstention_rescue": 4
  },
  "valid_json": 100,
  "mean_elapsed_s": 1.79,
  "max_elapsed_s": 38.65,
  "nli_calls": 8
}
```

## Caveats

- Candidate selection (3B alternative) is an ensemble/reranker, not pure 7B self-verification.
- v2 NLI threshold was fixed on seed v2 and is applied unchanged here; no held-out tuning. On this held-out set deterministic-only selection outperforms NLI v2 (80 vs 78 strict), so the NLI gate did not generalize.
- Verifier v1 was not rerun in this clean ablation; its development result on seed v2 was strict 79. Rerunning v1 requires scoring newly generated verifier answers, which was outside this run.
- AI scorers may differ from human judgments. A later blind, risk-focused human audit of 30 answer cards matched all 30 AI labels; it is not a random sample.
- Held-out v3 has no gold `insufficient` items; abstention recall is not measured here.
