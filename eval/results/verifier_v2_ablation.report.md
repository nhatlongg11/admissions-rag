# Constraint/NLI verifier v2 — ablation (100 câu seed v2)

Base: qwen2.5:7b, prompt v3, BM25 top_k=5. Verifier v2: deterministic constraints + multilingual NLI over a 3B/7B candidate pool.

## Kết quả

| Metric | Base 7B | v2 | Δ |
|---|---:|---:|---:|
| Answer correct | 78 | 81 | +3 |
| Partial | 8 | 7 | -1 |
| Incorrect | 14 | 12 | -2 |
| Verdict match | 89 | 93 | +4 |
| Strict correct | 77 | 81 | +4 |
| JSON schema valid | 98 | 98 | +0 |
| Citation precision avg | 0.6646 | 0.6452 | -0.0194 |

- Nguồn cuối: {'7b': 95, '3b': 4, '7b+polarity': 1}
- Trigger: {'none': 95, 'dangling_list_completion': 1, 'polarity': 1, 'false_abstention_rescue': 3}
- Chọn 3B: Q005, Q039, Q049, Q088
- Strict fixed: Q005, Q027, Q039, Q049
- Strict regressed: (none)
- Answer-correct improved: Q005, Q039, Q049, Q088
- Answer-correct regressed: (none)

## Cấu hình verifier

- Deterministic constraints: number grounding, schema validity, dangling/incomplete answer detection, yes/no polarity guard.
- NLI: multilingual mDeBERTa-v3 XNLI model; entailment probability per retrieved evidence chunk, max over top-5. GPU: cuda.
- Candidate policy: if the 7B answer is invalid/insufficient, accept the 3B candidate only when it is valid, all its numbers are grounded, the NLI support is ≥ 0.20, and for an insufficient base the alternative beats the base's own NLI support by ≥ 0.10; if a 7B answer is an open-ended dangling list, prefer 3B when its NLI support ≥ 7B's. Count questions must receive a number, not just a table reference. Otherwise keep 7B.
- Verifier overhead: NLI model load 11.0s; NLI scored 6 questions; mean verify time 0.044s/answer excluding model load.

## Diễn giải

- v2 cải thiện strict từ 77 lên 81 (+4) và verdict match lên 93.
- Các cải thiện strict: Q005, Q027, Q039, Q049. Không có regression strict.
- Q088 được chọn nhưng vẫn chỉ ở mức partial (không tính strict). Q098-style false rescues được chặn nhờ so sánh NLI với base; Q056/Q057 vẫn invalid vì candidate 3B không đưa ra con số (bị count-answer constraint loại).
- Schema vẫn 98/100; không có schema gain. Citation precision giảm 0.6646 → 0.6452, vì ứng viên 3B được chọn ở Q039/Q049/Q088 cite evidence chưa khớp gold sentence hoặc base trước đó không có citation; đây là tradeoff cần xử lý riêng.
- v2 vẫn còn sai Q036, Q065, Q079, Q058, Q074 (partial) và các câu khác; không nên tuyên bố đạt mục tiêu 85.
- v2 dùng candidate pool 3B + 7B; đây là verifier/reranker trên hai output đã sinh, không phải self-verification thuần 7B. Nhãn answer_correct được tái sử dụng từ 4 AI scorer của baseline vì answer không đổi; riêng Q027 chỉ đổi verdict.
- So với v1 (strict 79; verdict 91): v2 +2 strict, +2 verdict; khác biệt chính là NLI/constraint candidate selection thay cho LLM correction.

## File

- Predictions: `eval/results/verifier_v2_final.jsonl`
- Scored ablation: `eval/results/verifier_v2_ablation.scored.jsonl`
- Summary: `eval/results/verifier_v2_ablation.summary.json`
- Run summary: `eval/results/verifier_v2.summary.json`
