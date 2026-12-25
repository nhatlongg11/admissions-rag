# admissions-rag

Retrieval-augmented question answering over Vietnamese university admission regulations, with a study of how to verify and select answers from small local language models.

Given a question and an admission year, the system retrieves passages from official documents of Hanoi University of Science and Technology (HUST) and returns a JSON answer with a verdict (`entailed`, `contradicted` or `insufficient`) and cited evidence.

## Pipeline

1. **Corpus:** five HUST documents covering 2025–2027, split into 306 page-aware chunks with table context. The 2027 document is a draft plan.
2. **Retrieval:** BM25, filtered by admission year, top 5.
3. **Generation:** `qwen2.5:7b` and `qwen2.5:3b` through Ollama, with a fixed prompt and schema validation.
4. **Verifier v3:** deterministic rules that keep the 7B answer by default and switch to the 3B answer only in narrow, auditable cases (for example, when 7B abstains and every number in the 3B answer appears in the evidence). A separate rule corrects the verdict label of some negative yes/no answers. It calls no model and never rewrites an answer.

## Results

**These numbers replace the earlier ones (2026-12-25).** With `num_ctx=4096`, Ollama truncated 8/100 (v3) and 19/100 (v4) prompts and dropped the question (confirmed by logs for v4, inferred for v3). All 400 answers were generated again with `num_ctx=8192`, with the same models, prompt, retrieval and frozen verifier; no prompt was truncated. This was done after the first results were known, so it is a post-hoc correction, not a new test.

*Strict* means the answer content is correct **and** the verdict matches.

| Strict | Held-out v3, old | Held-out v3, new | Held-out v4, old | Held-out v4, new |
|---|---:|---:|---:|---:|
| qwen2.5:3b | 59 | **65** | 18 | **27** |
| qwen2.5:7b | 76 | **82** | 40 | **50** |
| Verifier v3 (rules) | 80 | **85** | 28 | **39** |

Each set has 100 questions. Verifier v2 and the other metrics were not re-measured. Reports under `docs/` and `eval/results/` still contain the old numbers.

### Held-out v3 (100 questions, all answerable)

Against qwen2.5:7b, v3 fixes 3 strict answers and breaks none. **This gain is not statistically significant** (exact McNemar, p = 0.25, post-hoc).

### Held-out v4 (100 questions, 30 unanswerable)

| Group | qwen2.5:3b | qwen2.5:7b | Verifier v3 |
|---|---:|---:|---:|
| Unanswerable /30 | 5 | **25** | 10 |
| Negation /15 | 0 | 3 | 3 |
| Table /55 | 22 | 22 | 26 |

**Verifier v3 is worse than 7B on this set.** It fixes 4 answers and breaks 15. In all 15, its rescue rule replaced 7B's correct refusal with a wrong 3B answer. The rule checks that the numbers in the answer appear in the evidence, not that the evidence answers the question. 7B is not a perfect reference either: it also refuses 33 of the 70 answerable questions.

This set is deliberately constructed (55 table, 15 negation, 30 insufficient; one 2027 question), not a random sample. The counts are descriptive and no significance test was performed.

**Scoring of the new run:** answers identical to the old run kept their old label, and most of those labels come from AI. The author scored the other 82 answer cards without system names. Five cards that only said "Không" ("No") were changed from correct to partial after unblinding, to follow the written rubric; without that change v4 is 31 / 50 / 41 and 3B on held-out v3 is 66. The author is not an independent scorer. The outputs, labels and scripts are in [`paper/`](paper/), with a short [technical report](paper/REPORT.md) ([PDF](paper/REPORT.pdf)). The report text was written by an AI assistant and was not fully reviewed by the author.

### Retrieval (development set, 99 questions with evidence)

| Retriever | Page hit@5 | Quote hit@5 | MRR |
|---|---:|---:|---:|
| BM25 | 97.98% | 95.96% | 0.784 |
| Dense (bge-m3) | 87.88% | 82.83% | 0.635 |
| Hybrid (RRF) | 95.96% | 93.94% | 0.727 |

## Limitations

- **The held-out numbers for v3 are no longer a clean test.** Two rules were tightened after a review that inspected held-out cases. The numbers before that change are in commit `c229da7`. The rules are now frozen at tag `verifier-v3-frozen-2026-12-22`.
- One university and five documents. One scanned 2026 update is not indexed.
- Held-out v3 has no unanswerable questions; abstention is only measured on v4.
- `src/admissions_rag/answer.py` now sets `num_ctx=8192` (it was 4096 up to commit `32f4d90`, which the old numbers used). The longest prompt in both held-out sets is 5,219 tokens, but the code does not check prompt length, so a much longer prompt could still be truncated. The larger window needs more memory.
- For the original v3 run, questions and answer scores were mostly produced or checked by AI. A person checked 30 of the 100 held-out questions, and audited 30 answer cards (all matched the AI labels). The cards were chosen for risk, not at random. For v4, a person reviewed all 100 questions by reading them. In the original v4 run, 88 of 198 answer cards were checked by a person, mostly with AI suggestions in view; the other 110 kept AI labels.
- v3 needs answers from both models, so it costs more to run than 7B alone.
- Code was written with AI assistance.

## Error analysis (v3, original run)

This analysis was not repeated for the new run. The 20 held-out failures at that time: wrong entity, date or scope (6), table or list extraction (5), incomplete multi-part answers (4), negation (3), and selection or abstention errors (2). Details are in the [full report](docs/verifier_v3_report_en.md).

**Next:** improve table reading and abstention, then evaluate on a new question set; v4 has now been inspected and should be treated as a development set.

## Reproduce

Commands are for Windows PowerShell.

```powershell
uv venv
.venv\Scripts\Activate.ps1
uv pip install -r requirements.txt
pytest -q

# Download the source PDFs and build the corpus
python tools\build_corpus.py

# Re-run verifier v3 on the saved predictions (no model needed)
python tools\run_verifier_v3.py --questions eval\questions_holdout_v3.jsonl --base eval\results\answer_holdout_v3_qwen2.5-7b.jsonl --alt eval\results\answer_holdout_v3_qwen2.5-3b.jsonl --out eval\results\verifier_v3_final_holdout_v3.jsonl --summary eval\results\verifier_v3_holdout_v3.summary.json
python tools\analyze_verifier_v3.py
```

To ask a question, install [Ollama](https://ollama.com), then:

```powershell
ollama pull qwen2.5:7b
python tools\ask.py "Năm 2027, chương trình liên kết quốc tế yêu cầu IELTS bao nhiêu?" --year 2027 --model qwen2.5:7b
```

Verifier v2 also needs `requirements-nli.txt`.

## Repository layout

| Path | Contents |
|---|---|
| `src/admissions_rag/` | Ingestion, retrieval, generation, verifiers |
| `tools/` | Command-line scripts |
| `eval/` | Question sets, reviews, predictions and results |
| `docs/` | Specifications and reports |
| `paper/` | Technical report, claims with commands, rerun outputs and analysis scripts |
| `tests/` | Unit tests |

## Data and use

Source PDFs and extracted text are not redistributed; `data/sources_manifest.json` lists their URLs. This is a research project, not an official admissions service. Always check the university's own announcements.