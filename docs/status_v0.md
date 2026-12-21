# Trạng thái v0 — cập nhật 21/12/2026

## Đã có

- Repo `admissions-rag`, schema `Constraint`, **18 test pass**.
- Corpus v0: **5 tài liệu HUST** (2025–2027), **306 chunks**, overlap 250 ký tự; mỗi chunk có doc_id/page/year/source_url.
- **33 câu hỏi seed** (`eval/questions.jsonl`): 32 câu có gold evidence + 1 câu `insufficient`.
- Retriever:
  - BM25 + lọc năm.
  - Dense `bge-m3` qua Ollama (`src/admissions_rag/dense.py`, cache `data/processed/chunk_embeddings_bge_m3.npy`, 306 vectors × 1024 chiều).
  - Hybrid RRF BM25 + dense; `--retriever bm25|dense|hybrid` trong `tools/evaluate_retrieval.py` và `tools/ask.py`.
- `answer.py`: prompt v3 (few-shot cho nhiều giá trị và câu hỏi có/không + đoạn trích gợi ý), Pydantic `AnswerOut`, retry sửa JSON một lần.
- `verify.py`: semantic citation verifier bằng LLM (gọi local model), kèm `--verify-citations` trong `tools/ask.py` và `tools/eval_answers.py`.
- `check_grounding()`: kiểm tra số trong câu trả lời có trong evidence được cite (bỏ qua năm 19xx–21xx).
- `tools/build_embeddings.py`, `tools/eval_answers.py` lưu JSONL kết quả.

## Retrieval baseline (32 câu có evidence, lọc theo năm, top-5)

| Retriever | Page hit@5 | Quote hit@5 | Quote MRR |
|---|---:|---:|---:|
| BM25 | 100% | 96.88% | 0.824 |
| Dense bge-m3 | 84.38% | 81.25% | 0.695 |
| Hybrid RRF (BM25 + dense) | 93.75% | 90.63% | 0.754 |

Kết luận tạm thời: trên seed nhỏ này, BM25 vẫn tốt nhất; dense yếu hơn; RRF fusion chưa có lợi thế. Cần điều chỉnh trọng số/retrieval trước khi dùng hybrid làm mặc định.
Chi tiết: `eval/results/retrieval_seed_v0_*_filtered.json`.

## Answer smoke v3 — qwen2.5:3b, prompt v3, top_k=3 (7 câu)

Kết quả: `eval/results/answer_smoke_v3.jsonl` + `answer_smoke_v3.summary.json`.

- **7/7 output hợp lệ schema**; **6/7 verdict khớp gold** (chỉ Q013 sai).
- Nội dung đúng hoàn toàn (chấm thủ công): **Q001, Q003, Q006, Q008, Q018 (5/7)**;
  - Q005: đúng một phần — nêu VSTEP B1 và IELTS 5.0 và ngưỡng 6.5 nhưng không nêu rõ môn ngoại ngữ tương ứng;
  - Q013: sai — lặp lại câu hỏi với verdict `entailed` thay vì "Không"/`contradicted`.
- Q006 đã sửa (TROY-IT 5.5; EET-AU 6.5). Q018 đã sửa ("Có, nếu đăng ký") nhờ đoạn trích gợi ý + quy tắc phủ định điều kiện.
- Citation precision trung bình: **0.762**; numeric grounding warnings: 1 (cảnh báo năm 2026; đã bỏ qua năm 19xx–21xx sau lần chạy).
- Semantic verifier (3B): chỉ 5/7 trả về JSON hợp lệ; 2 lỗi evidence_id (model trả doc_id); trong 5 báo cáo chỉ 1 `overall_supported=true`, và một số phán quyết sai (ví dụ Q003/Q018 bị đánh dấu unsupported dù được bằng chứng ủng hộ).
  ⇒ Verifier 3B **chưa đáng tin** để tự động gate; cần model mạnh hơn/NLI hoặc chỉnh prompt.
- **qwen2.5:7b (đã pull) test riêng Q013:** trả đúng `contradicted`, cite E1 (đoạn loại trừ FL1–FL4); chưa chạy toàn bộ 7 câu với 7B vì 4 GB VRAM sẽ chậm.

## Chưa có / cần làm

- Benchmark mới có **33/100 câu curated**; expansion lên 100 cần annotation và review chéo, chưa nên sinh hàng loạt không kiểm chứng.
- Semantic verifier chưa ổn định; nên thử 7B/API hoặc NLI.
- Hybrid retrieval chưa vượt BM25; cần tinh chỉnh fusion / kiểm tra theo nhóm câu hỏi.
- Dense/hybrid answer-level chưa chạy (mới chạy retrieval).
- Văn bản Bộ GD&ĐT chưa có trong corpus; mới có văn bản HUST.
- Human eval, báo cáo tiếng Anh, demo UI.

## Việc tiếp theo

1. Mở rộng benchmark lên 100 câu bằng quy trình annotation (không tự động hóa nhãn); thêm 30–50 câu đã review trước.
2. Thử semantic verifier với `qwen2.5:7b` hoặc API; soạn lại prompt verifier để không trả doc_id thay E id.
3. Đánh giá lại hybrid và dense với trọng số/embedding khác; dùng BM25 làm baseline chính.
