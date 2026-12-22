# Verifier v3 — deterministic candidate selection

**Chốt hướng:** verifier v3 dùng **deterministic constraint gate** để chọn giữa candidate 7B (base) và 3B (alternative). Không dùng NLI, không gọi LLM để sửa/viết lại câu trả lời.

## Cấu hình

- Base: qwen2.5:7b, prompt v3, BM25 top_k=5, lọc năm.
- Alternative: qwen2.5:3b, cùng retrieval/prompt.
- Candidate answers đã sinh sẵn; verifier chỉ chọn candidate hoặc đổi verdict label theo luật.
- Không dùng gold labels/answers ở inference.

## Luật chọn (v3)

Gọi `alt_ok` khi tất cả điều kiện sau đúng:

1. Alternative là JSON valid, answer không rỗng, verdict ≠ `insufficient`.
2. Mọi số trong answer alternative đều xuất hiện trong top-5 evidence.
3. Nếu câu hỏi hỏi số lượng (“bao nhiêu”), answer phải có một con số sau khi bỏ các tham chiếu kiểu `Bảng 1` / `Table 1` / `STT 1`.

Quyết định:

- **False-abstention rescue:** nếu base invalid hoặc `insufficient` và `alt_ok` → chọn 3B.
- **Dangling-list completion:** nếu base là câu hỏi mở, đã trả lời, nhưng answer kết thúc bằng “hoặc”, “và”, “;”, “+” (danh sách dở) và `alt_ok` → chọn 3B.
- **Polarity label guard:** nếu câu trả lời cuối là câu có/không, verdict `entailed`, answer có “không” và không mở đầu bằng “có”/“đúng” → đổi verdict thành `contradicted` (chỉ đổi label, không đổi nội dung answer).
- Trường hợp khác: giữ 7B.

Không có NLI threshold, không có LLM rewriting. Không tune luật/threshold trên held-out v3.

## Kết quả

### Held-out seed v3 (test độc lập, 100 câu)

| Condition | Correct | Partial | Incorrect | Verdict match | Strict | Schema valid | Citation precision |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3B | 59 | 12 | 29 | 85 | 59 | 98 | 0.6216 |
| 7B | 77 | 6 | 17 | 89 | 76 | 100 | 0.6780 |
| **v3 (deterministic)** | **80** | **4** | **16** | **97** | **80** | **100** | **0.6683** |
| v2 (NLI, tham chiếu) | 78 | 6 | 16 | 94 | 78 | 100 | 0.6667 |

- v3: **+4 strict so với 7B**, 0 strict regression; strict fixed: H040, H063, H090, H093.
- Verifier v3 dùng 3B cho 8 câu, đổi polarity label cho 2 câu; 90 câu giữ 7B.
- NLI v2 chỉ +2 và thua v3 trên held-out; NLI gate không được dùng trong v3.
- Held-out schema 100/100; citation precision giảm nhẹ so với 7B (0.6780 → 0.6683).
- v3 inference: mean 0.007s/câu, max 0.014s (không tính thời gian sinh 3B/7B); so với v2 NLI phải load model NLI.

### Seed v2 (dev, chỉ để tham khảo)

- 7B: strict 77, answer correct 78, verdict 89, schema valid 98.
- v3: **strict 81**, answer correct 81, verdict 95, schema valid 98, citation 0.6338.
- Strict fixed: Q005, Q027, Q039, Q049; 0 strict regression.
- v3 đạt cùng strict 81 với v2 NLI trên dev nhưng đơn giản hơn và không cần torch/transformers.

## Hạn chế / cần làm

- Đây là **candidate selection/reranker 3B+7B**, không phải self-verification thuần 7B. Kết quả phải được đọc trong setup đó.
- v1 chưa rerun trên held-out; cần sinh/scoring câu trả lời mới.
- **Human answer-scoring spot-check đã làm (2026-12-22):** 30/30 thẻ đồng thuận với AI scorer (v3 22/22, 7B 8/8; 13 correct / 6 partial / 11 incorrect). Mẫu risk-focused gồm tất cả câu v3 thay đổi, mọi câu partial và 8 câu random; không phải random toàn bộ 100. Chi tiết: `eval/holdout_v3_human_answer_review_30.md`.
- Human evaluation toàn bộ 100 câu / human eval độc lập vẫn chưa có.
- Held-out v3 không có câu `insufficient`; không đo được abstention recall.
- Citation precision của v3 giảm nhẹ; cần cải thiện citation selection nếu muốn báo cáo citation.
- Luật được thiết kế trên seed v2; không tune trên held-out v3.

## Artifacts

- **Full English report + error analysis:** `docs/verifier_v3_report_en.md`
- Report statistics: `eval/results/verifier_v3_analysis.json`
- Code: `src/admissions_rag/candidate_verifier_v3.py`, `tools/run_verifier_v3.py`
- Held-out v3 final predictions: `eval/results/verifier_v3_final_holdout_v3.jsonl`
- Held-out v3 run summary: `eval/results/verifier_v3_holdout_v3.summary.json`
- Held-out v3 clean ablation: `eval/results/heldout_v3_ablation.summary.json` / `.report.md` (condition `deterministic` = v3)
- Dev seed v2 final predictions: `eval/results/verifier_v3_final_seed_v2.jsonl`; summary: `eval/results/verifier_v3_seed_v2.summary.json`
