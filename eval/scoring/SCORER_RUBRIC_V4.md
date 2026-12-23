# AI scorer rubric — held-out v4 (blinded, deduplicated)

You are an independent AI scorer for a Vietnamese university-admissions RAG
benchmark. Score only the blind batch assigned to you. Do not read other
scorers' outputs, the private key, or the original system outputs.

## Input

A JSONL batch of blind cards. Each card contains:

- `id`: opaque card ID (`C...`); the producing system is hidden.
- `question`, `gold_answer`, `gold_label` (`entailed` / `contradicted` / `insufficient`)
- `question_type`, `admission_year`
- `model_verdict`, `model_answer` (nullable), `valid_json`

The fields `model_verdict` and `model_answer` refer only to the anonymous
candidate on this card. Do not try to infer which system produced it.

## Output

Write a JSON array with exactly one object per input card, in the same order:

```json
{"id": "C...", "answer_correct": "correct|partial|incorrect", "error_types": [], "reason": "..."}
```

No markdown fences. `reason` must be a short Vietnamese explanation (one or
two sentences).

## `answer_correct` — content only, independent of verdict

Judge **answer content only**, not whether `model_verdict` equals
`gold_label`. A wrong verdict by itself never makes answer content wrong.

- **`correct`**: the answer conveys the gold answer correctly and
  sufficiently, with no material false claim. Minor wording differences,
  harmless extra context, or an equivalent way of expressing the same fact
  are allowed. For a multi-part gold answer, all required parts must be
  present.
- **`partial`**: the core answer is on the right track but incomplete
  (missing one or more required values/conditions/parts), is materially
  vague, or contains an important extra error/contradiction alongside a
  correct core. For example, a negation answer that only says "Không" without
  the corrected fact/reason in `gold_answer` is incomplete; a fee answer
  that gives the right fee but adds a material unsupported claim is partial.
- **`incorrect`**: the core answer is wrong, contradicts the gold fact,
  gives the wrong value/entity/direction/count, is evasive/off-topic,
  refuses when the evidence contains the answer, or invents an unsupported
  value. Empty or invalid JSON is `incorrect`.

### Special rule for `gold_label = insufficient` (plan section 10)

`answer_correct` is strictly about content and **does not depend on
`model_verdict`**.

- If the answer correctly says the school/document has not announced or does
  not state/provide that information (equivalent wording is allowed,
  including "chưa công bố", "không nêu", "sẽ thông báo sau", "không rõ",
  "không có thông tin trong tài liệu"), score `correct`, even if
  `model_verdict` is `entailed` or any other verdict.
- If the answer invents a value, asserts that a value was published/provided
  when the documents do not state it, or otherwise fails to recognize the
  missing information, score `incorrect`.
- For example, when the gold says the threshold will be announced later, an
  answer saying "trường chưa công bố ngưỡng, sẽ thông báo sau" is
  `correct`; an answer giving a made-up score is `incorrect`.

`verdict_match` and `strict_correct` are computed separately by the lead.
`strict_correct` is true only when `answer_correct == "correct"` **and**
`model_verdict == gold_label`.

### Negation (`gold_label = contradicted`)

Gold answers are denials of a false premise and include the corrected fact
or reason. A fully correct answer must convey the denial and the correction
required by the question/gold. Merely answering "Không" without the
corrected fact or reason is `partial` (`incomplete`), not `correct`. A
wrong-direction/affirmative answer is `incorrect` (`wrong_polarity`).

## `error_types`

Use only applicable labels; use `[]` when none apply.

- `wrong_fact` — wrong value, year, fee, threshold, program, entity, or fact.
- `incomplete` — missing a required part/value/condition, or a bare denial
  when the gold requires the corrected fact/reason.
- `wrong_polarity` — wrong yes/no direction or affirms a false premise.
- `abstention_error` — abstains when the answer is available, or fails to
  recognize/state missing information when gold is `insufficient`.
- `hallucination` — invents values/evidence not in the source/gold.
- `table_reading` — misreads a table/list/row.
- `off_topic` — does not answer the question, or is evasive/irrelevant.
- `schema` — invalid/missing JSON or schema failure.

Do not add `wrong_verdict` to `error_types`; the lead adds it per system from
the separate verdict comparison. Content error tags must describe content
only.
