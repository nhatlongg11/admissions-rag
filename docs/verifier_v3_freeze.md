# Verifier v3 — rule freeze

**Freeze date:** 22 December 2026  
**Code:** `src/admissions_rag/candidate_verifier_v3.py`  
**Tag:** `verifier-v3-frozen-2026-12-22`

## Status

The verifier v3 rules are **frozen**. No further rule or threshold changes are allowed against held-out seed v3 or seed v2. A future held-out set (for example seed v4) must be written **after** this freeze and must not reuse v3/v2 questions.

## Frozen rules

- Base: qwen2.5:7b; alternative: qwen2.5:3b; same prompt v3, BM25 top-5, year filter.
- Keep 7B by default. Choose 3B when `alt_ok` holds and either:
  1. the 7B answer is invalid or `insufficient` (false-abstention rescue), or
  2. the question is not a yes/no question, the 7B answer is non-empty, and its answer ends in a dangling connector (`hoặc`, `và`, `;`, `+`) (dangling-list completion).
- `alt_ok`: alternative is valid, non-empty, verdict != `insufficient`; every whole numeric token in its answer occurs as a whole numeric token in top-5 evidence; count questions need a digit after removing `Bảng/Table/STT` references.
- Polarity relabel: only for a yes/no question, final verdict `entailed`, answer **not** starting with `có`/`đúng`, and either (a) answer starts with a standalone `Không` followed by punctuation/end, or (b) answer contains `không` directly before the first words of the predicate after `có` in the question. Only the verdict label changes.
- Number regex: `\d+(?:[.,]\d+)*` (keeps `1.500.000` as one token).
- No NLI, no LLM rewriting, no gold labels at inference.

## Results at freeze (post-review)

| Split | Strict | Verdict match | Answer correct | Citation precision | Schema valid |
|---|---:|---:|---:|---:|---:|
| held-out seed v3 (post-review) | 80 | 96 | 80 | 0.6683 | 100 |
| seed v2 dev | 81 | 95 | 81 | 0.6338 | 98 |

Held-out sources: 7B 91, 3B 8, 7b+polarity 1. Seed v2: 7B 93, 3B 6, 7b+polarity 1.

The held-out seed v3 numbers are **post-review diagnostic**, not a pristine test: the polarity guard was narrowed after inspecting held-out cases. The pre-review numbers (strict 80, verdict 97, source 90/8/2) are preserved in git commit `c229da7`.

## Known limitations (accepted, not silently fixed)

1. The polarity guard is deliberately conservative. It misses paraphrased negations: question asks `có được … không?` and answer says `không được phép …`, or question asks `có xét … không?` and answer says `không sử dụng …`. This is the price of the stricter rule.
2. Numeric matching is exact-token matching. Format variants such as `5,0` vs `5.0` or `1.500.000` vs `1500000` are not normalised. This is also conservative.
3. The guard only parses question structures starting `có … không?`; more complex yes/no forms may not trigger.
4. This is candidate selection over 3B/7B, not pure 7B self-verification.

## Reproduce

The corpus is not committed (raw and processed data are gitignored). Rebuild it from the public manifest, then run the frozen verifier:

```powershell
python tools\build_corpus.py
python tools\run_verifier_v3.py --questions eval\questions_holdout_v3.jsonl --base eval\results\answer_holdout_v3_qwen2.5-7b.jsonl --alt eval\results\answer_holdout_v3_qwen2.5-3b.jsonl --out eval\results\verifier_v3_final_holdout_v3.jsonl --summary eval\results\verifier_v3_holdout_v3.summary.json
python tools\analyze_verifier_v3.py
```

`build_corpus.py` downloads the five PDFs from `data/sources_manifest.json` if raw files are missing and rebuilds 306 chunks. This needs network access to the HUST URLs.


Note: this public repository was rewritten to remove private notes, so commit hashes differ from the original. Commit dates are unchanged.
