# Constraint-Aware / NLI Verifier v2

Verifier v2 thay cho LLM correction của v1 bằng **deterministic constraints + multilingual NLI**, chọn giữa hai candidate đã sinh (qwen2.5:7b và qwen2.5:3b). Mục tiêu là kiểm tra support của candidate thay vì để LLM tự viết lại câu trả lời.

## Đầu vào / đầu ra

- Base: qwen2.5:7b, prompt v3, BM25 top_k=5.
- Alternative: qwen2.5:3b cùng retrieval/prompt.
- Verifier không dùng gold labels/answers. Ground truth chỉ dùng để chấm ablation.
- NLI model: `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7` (mDeBERTa-v3 XNLI, hỗ trợ tiếng Việt).
- Evidence: top-5 BM25 chunks; NLI pair = (evidence chunk, candidate answer); lấy max entailment probability.

## Deterministic constraints

1. **Number grounding**: mọi số trong candidate answer (trừ tham chiếu bảng như "Bảng 1"/"Table 1") phải xuất hiện trong evidence được truy xuất.
2. **Count-answer constraint**: câu hỏi "bao nhiêu" phải có câu trả lời là một con số, không chỉ dẫn chiếu bảng.
3. **Dangling/incomplete list**: câu trả lời mở kết thúc bằng "hoặc", "và", ";", "+" được xem là danh sách chưa hoàn chỉnh.
4. **Yes/no polarity guard**: với câu có/không, nếu answer đã trả lời nhưng verdict `entailed` trong khi answer phủ định mệnh đề (có "không", không mở đầu bằng "có"/"đúng"), sửa verdict thành `contradicted`.

## NLI decision policy

- **False-abstention rescue**: nếu base invalid/`insufficient`, chọn 3B khi:
  - 3B valid, verdict ≠ `insufficient`;
  - số của 3B grounded và (nếu là câu hỏi số lượng) có số trả lời;
  - NLI support của 3B ≥ 0.20;
  - nếu base là `insufficient` còn nội dung: NLI support 3B ≥ NLI support base + 0.10.
- **Dangling completion**: nếu base là câu hỏi mở đã trả lời và answer kết thúc dangling, chọn 3B khi 3B valid, grounded, NLI support 3B ≥ NLI support base.
- Mọi trường hợp khác giữ 7B.
- Threshold là heuristic được chốt trước khi chạy full 100; không tune theo gold của từng câu.

## Kết quả 100 câu

| Metric | Base 7B | Verifier v2 |
|---|---:|---:|
| Answer correct | 78 | 81 |
| Partial | 8 | 7 |
| Incorrect | 14 | 12 |
| Verdict match | 89 | 93 |
| Strict correct | 77 | 81 |
| JSON schema valid | 98 | 98 |
| Citation precision avg | 0.6646 | 0.6452 |

- Strict fixed: Q005 (dangling list), Q027 (polarity label), Q039/Q049 (false-abstention rescue); không có regression strict.
- Q088 được chọn nhưng vẫn partial.
- Q056/Q057 vẫn invalid; Q098-style rescue bị chặn nhờ so sánh NLI với base.
- Citation precision giảm (0.6646 → 0.6452): ứng viên 3B được chọn còn cite evidence chưa khớp gold sentence; cần cải thiện citation selection.
- v2 vẫn chưa đạt mục tiêu 85 strict; các lỗi còn lại gồm Q036, Q065, Q079, Q058 và Q074 (partial).

## Hạn chế

- Đây là **candidate verifier/reranker** trên output của 3B và 7B, không phải self-verification thuần của 7B. Kết quả cần được đọc trong setup đó.
- NLI model chạy CPU rất chậm; báo cáo dùng CUDA. Khi chạy CPU, nên giảm trigger hoặc dùng batch nhỏ.
- Threshold/guardrails được thiết kế trên 100 câu hiện có; cần benchmark held-out để kiểm tra generalization.
- Answer correctness của candidate được tái sử dụng từ 4 AI scorer baseline vì answer text không đổi (trừ Q027 chỉ đổi verdict).

## Chạy

```powershell
# Cài dependency NLI (xem requirements-nli.txt), sau đó:
F:\admissions-rag\.venv\Scripts\python.exe tools\run_verifier_v2.py
F:\admissions-rag\.venv\Scripts\python.exe tools\score_verifier_v2.py
```

File kết quả:

- `eval/results/verifier_v2_final.jsonl`
- `eval/results/verifier_v2_ablation.scored.jsonl`
- `eval/results/verifier_v2_ablation.summary.json`
- `eval/results/verifier_v2_ablation.report.md`
- `eval/results/verifier_v2.summary.json`
