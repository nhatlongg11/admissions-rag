# When a number check overrides "I don't know": a failure case in a small RAG system

*Technical report. 2026-12-25. Author: Chu Phan Nhat Long. Text drafted by an AI assistant (Claude); see "Use of AI" in Section 6.*

## Summary

We built a small question-answering system over five Vietnamese university admission documents. A rule-based verifier chooses between the answers of a 7B and a 3B language model. When the 7B model abstains, the verifier may use the 3B answer instead, if every number in that answer appears in the retrieved evidence.

On 100 answerable questions, this looked harmless: it fixed 3 answers and broke none. On a second set with 30 unanswerable questions, it replaced 15 correct refusals with wrong answers. The 7B model was right on 25 of the 30, and the verifier on 10.

The reason is simple. Checking that the numbers in an answer appear in the evidence does not check that the evidence answers the question. A test set without unanswerable questions did not show the problem. Both ideas are known from earlier work; this report documents how they combined in one system.

## 1. System

- **Corpus.** Five documents of Hanoi University of Science and Technology (HUST) for 2025–2027, split into 306 chunks.
- **Retrieval.** BM25, filtered by admission year, top 5 chunks.
- **Generation.** `qwen2.5:7b` and `qwen2.5:3b`, run locally with Ollama at temperature 0. Each returns an answer and a verdict: `entailed`, `contradicted` or `insufficient`. We count `insufficient` as abstaining.
- **Verifier v3.** Fixed rules, no model call. It keeps the 7B answer by default. Its *rescue rule* applies when 7B abstains or returns invalid output: the 3B answer is used if 3B did not abstain and all its numbers occur in the evidence. An answer with no number passes this check automatically. Two smaller rules handle unfinished lists and the verdict of some negative answers.

The rescue rule had a real purpose. The 7B model often abstains when the answer is available, and the rule was meant to recover those cases.

## 2. Evaluation

**Question sets.** *Held-out v3* has 100 questions, all answerable. *Held-out v4* has 100 questions chosen on purpose to be hard: 55 about tables, 15 with a false premise ("negation"), and 30 that the documents do not answer.

**Score.** An answer is *strict* correct if its content is correct and its verdict matches the reference.

**A pipeline fault, and a rerun.** After the first results, we found that Ollama had cut long prompts at the 4096-token window: 8 of 100 prompts in v3 and 19 of 100 in v4. The cut removed the instructions and the question. Logs confirm this for v4; for v3 it is inferred. We generated all 400 answers again with a window of 8192 tokens and a longer timeout (600 instead of 180 seconds). Models, prompt, retrieval, questions and verifier stayed the same. No prompt was cut. This report uses the new numbers and shows the old ones beside them. None of the 30 unanswerable prompts had been cut.

**Labels.** Answers identical to the first run kept their old label. The author scored the other 82 answer cards, without system names. All analysis in this report is post-hoc: it was designed after the first v4 results were seen.

## 3. Results

**Table 1. Strict correct answers, new run (old run in brackets).**

| | 3B | 7B | Verifier v3 |
|---|---:|---:|---:|
| Held-out v3 /100 | 65 (59) | 82 (76) | 85 (80) |
| Held-out v4 /100 | 27 (18) | 50 (40) | 39 (28) |
| – unanswerable /30 | 5 (5) | **25 (25)** | **10 (10)** |
| – negation /15 | 0 (0) | 3 (1) | 3 (1) |
| – table /55 | 22 (13) | 22 (14) | 26 (17) |

**Held-out v3.** The verifier fixes 3 answers of the 7B model and breaks none. The difference is not statistically significant (exact McNemar test, p = 0.25).

**Held-out v4.** The verifier fixes 4 answers, all about tables, and breaks 15. All 15 are unanswerable questions, and they are the same 15 as in the first run. In total 7B abstained 58 times and the rescue rule replaced 34 of these abstentions. Only 4 of the 34 became strict correct. We give counts only for v4 and ran no significance test, because the set was not a random sample.

**What the number check contributes.** We changed only the rescue rule and applied it to the same saved answers.

**Table 2. Variants of the rescue rule on held-out v4.**

| Variant | Strict /100 | Unanswerable /30 | Fixed | Broken | Wrong abstentions /70 |
|---|---:|---:|---:|---:|---:|
| (a) No rescue | 50 | 25 | 0 | 0 | 33 |
| (b) Rescue, no number check | 33 | 4 | 4 | 21 | 12 |
| Verifier v3 | 39 | 10 | 4 | 15 | 14 |
| (c) Rescue, a number is required | 43 | 14 | 4 | 11 | 18 |

*Fixed and broken are relative to 7B. Wrong abstentions are on the 70 answerable questions.*

The number check helps: without it, 21 correct refusals are lost instead of 15. Requiring at least one number helps a little more. But 11 are still lost when every number is present in the evidence. On held-out v3, the verifier, (b) and (c) all score 85, so that set could not tell them apart.

**7B is not a perfect reference.** It abstained on 25 of 30 unanswerable questions, but also on 33 of 70 answerable ones. Fewer abstentions is therefore a reasonable goal. The table shows the cost of reaching it with this rule: wrong abstentions fall from 33 to 14, but only 4 more answers become strict correct.

## 4. Why the check fails

One question (W014) asks for the maximum number of **points** for each criterion in the admission interview. The documents do not say. 7B correctly abstained. 3B answered "at most 15 points". The evidence does contain the number 15, but in the sentence that each candidate has at most 15 **minutes**. The check found 15 in the evidence and accepted the answer.

The check compares the answer with the evidence. It never looks at the question. Whether the evidence is enough to answer is a property of the question and the evidence together, which Joren et al. [1] call *sufficient context*. The abstention of 7B carried information about exactly that, and the rule discarded it.

Answers without numbers are a second gap. Another question (W029) asks for the language of the interview, which the documents do not state. 3B answered "Vietnamese", which contains no number, so there was nothing to check.

## 5. Related work

The parts of this finding are not new. A check that a number appears somewhere in the source accepted 87–95% of misattributed numbers in papers written by AI agents [2], and "context mismatch" is a known type of numeric error [3]. SQuAD 2.0 [4] and UAEval4RAG [5] argue that systems must also be tested on unanswerable questions. In DeclineCraft [6], extra retrieval rounds lowered the rate of correct abstention with almost no gain in accuracy. There is also evidence in the other direction: Krishnan [7] reports a large drop in abstention without more hallucination, on a small test.

In a short search we did not find a study of this exact setup, where a number check lets a weaker model override the abstention of a stronger one. We do not claim to be the first.

## 6. Limitations

**Scope**

- One system, one university, five documents, two models of one family. One scanned 2026 update is not indexed, and the 2027 document is a draft plan. The results may not hold elsewhere.
- The main result rests on 30 unanswerable questions, chosen on purpose. The rates do not estimate how often real users would meet this failure.
- Each window size was run only once. Some answers changed between the two runs even for prompts that had not been cut (v4: 6 for 3B, 16 for 7B).

**Design**

- All analysis here is post-hoc. The v4 plan did note, before the models were run, that the rescue rule might pick a wrong 3B answer on unanswerable questions, but this was not a formal hypothesis.
- Held-out v3 is not a clean test of the verifier: two rules were changed after some of its questions had been inspected. v4 has now been inspected too.
- We did not test a check that also reads the question. This report shows a failure, not a solution.

**Labels**

- A person read all 100 v4 questions, but only 30 of the 100 v3 questions; the rest of v3 was mostly produced or checked by AI.
- The author scored the new answers and knew the hypothesis. Nobody independent checked the scores, or checked that the 30 questions really have no answer in the documents. The main result depends directly on that second check.
- Most labels kept from the first run come from AI. In the first v4 run, 88 of 198 answer cards were checked by a person, mostly with AI suggestions in view.
- Of 20 control cards with a kept label, the author's new score matched 19.
- After system names were revealed, five cards that only said "No" were changed from correct to partial, to follow the written rubric. Without this change, v4 is 31 / 50 / 41 (3B / 7B / verifier) and 3B on held-out v3 is 66. The unanswerable group does not change.

**Measurement**

- The cause of the prompt cut in held-out v3 is inferred, because the logs of that run no longer exist and the Ollama version is unknown. Differences between old and new v3 numbers may partly come from that version.
- For 9 of the 70 answerable v4 questions, the reference quote was not found in the top 5 chunks. Some errors are therefore retrieval errors.
- The literature search was short, mostly on arXiv and in English. Several cited papers are preprints. An AI assistant read the abstracts and the relevant passages, not the full papers; the author had not read them when this report was published.

**Use of AI.** An AI assistant (Claude) wrote the text of this report, the literature notes and the scripts for the rerun and the analysis. AI tools also helped with the rest of the code, the questions and part of the labels. The author chose the topic, made the decisions about the rerun and the scoring, and scored the new answer cards; the author states that this scoring was done without AI. The author approved publication without a full review of the text. The numbers in the tables were checked by script against the saved results.

## 7. Conclusion

In this system, a rule meant to recover missing answers removed most of the stronger model's ability to say "I don't know". The rule checked numbers against evidence and ignored the question. The problem stayed hidden until the test set contained unanswerable questions. For a similar system, we would report correct and wrong abstentions separately before letting any rule override a refusal.

## References

1. Joren et al. Sufficient Context: A New Lens on Retrieval Augmented Generation Systems. ICLR 2025. https://arxiv.org/abs/2411.06037
2. Alfaqeeh et al. Beyond fabrication: Misattributed numbers in papers written by AI research agents. 2026. https://arxiv.org/abs/2610.38691
3. Cao et al. Characterizing Multimodal Long-form Summarization: A Case Study on Financial Reports. 2024. https://arxiv.org/abs/2404.06162
4. Rajpurkar, Jia, Liang. Know What You Don't Know: Unanswerable Questions for SQuAD. ACL 2018. https://arxiv.org/abs/1806.03822
5. Peng et al. Unanswerability Evaluation for Retrieval Augmented Generation. 2024. https://arxiv.org/abs/2412.12300
6. Thakur, Saparov, Ribeiro. DeclineCraft: A RAG Abstention Benchmark for Jointly Measuring Combined Retrieval and Parametric Knowledge. 2026. https://arxiv.org/abs/2610.28340
7. Krishnan. Beyond Component Strength: Synergistic Integration and Adaptive Calibration in Multi-Agent RAG Systems. 2025. https://arxiv.org/abs/2511.21729
