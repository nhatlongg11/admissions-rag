# Trạng thái v0 — cập nhật 21/12/2026

## Đã có

- Repo `admissions-rag`, schema `Constraint`, **19 test pass**.
- Corpus v0: **5 tài liệu HUST** (2025–2027), **306 chunks**, overlap 250 ký tự; mỗi chunk có doc_id/page/year/source_url.
- **100 câu hỏi seed** (`eval/questions.jsonl`, seed v2; Q051–Q100 thêm 21/12/2026): 99 câu có gold evidence + 1 câu `insufficient`.
  Trạng thái từng câu: **98 câu** `seed_v2_human_reviewed_ok`; **Q026** `seed_v2_human_reviewed_intentional_insufficient`; **Q030** `seed_v2_human_reviewed_fix_applied_pending_recheck`.
  AI cross-review 100/100 (4 reviewer độc lập). Human review 100/100: round 1 (Q001–Q064) + round 2 (Q065–Q100, tất cả OK); kết quả 98 OK, Q026/Q030 gắn cờ. Chi tiết: `eval/human_review_round2.md`; export gốc: `eval/review_round2_human.json`.
  - Q026 giữ nguyên vì là câu `insufficient` có chủ đích (phương án 2027 không nêu học phí).
  - Q030 đã sửa theo góp ý: nguồn dùng "được tiếp tục", không dùng "phải"; chờ xác nhận lại.
- Table-context retrieval: chunk continuation của bảng qua trang được ghép context "Bảng .../STT ..." từ cuối trang trước (500 ký tự). Q056–Q058 (bảng số lượng chương trình theo môn) đã được retrieve đúng trang/quote (page_rank=quote_rank=3).
  Test answer generation: qwen2.5:3b vẫn đọc sai bảng (Q056 trả 1 chương trình; Q058 chỉ nêu "Ngôn ngữ"); qwen2.5:7b trả đúng Q056 (18 chương trình) nhưng Q058 vẫn sai (verdict contradicted). Vấn đề generation bảng còn mở.
- Retriever:
  - BM25 + lọc năm.
  - Dense `bge-m3` qua Ollama (`src/admissions_rag/dense.py`, cache `data/processed/chunk_embeddings_bge_m3.npy`, 306 vectors × 1024 chiều).
  - Hybrid RRF BM25 + dense; `--retriever bm25|dense|hybrid` trong `tools/evaluate_retrieval.py` và `tools/ask.py`.
- `answer.py`: prompt v3 (few-shot cho nhiều giá trị và câu hỏi có/không + đoạn trích gợi ý), Pydantic `AnswerOut`, retry sửa JSON một lần.
- `verify.py`: semantic citation verifier bằng LLM (gọi local model), kèm `--verify-citations` trong `tools/ask.py` và `tools/eval_answers.py`.
- `check_grounding()`: kiểm tra số trong câu trả lời có trong evidence được cite (bỏ qua năm 19xx–21xx).
- `tools/build_embeddings.py`, `tools/eval_answers.py` lưu JSONL kết quả.

## Retrieval baseline (99 câu có evidence, seed v2, lọc theo năm, top-5)

| Retriever | Page hit@5 | Quote hit@5 | Quote MRR |
|---|---:|---:|---:|
| BM25 | 97.98% | 95.96% | 0.784 |
| Dense bge-m3 | 87.88% | 82.83% | 0.635 |
| Hybrid RRF (BM25 + dense) | 95.96% | 93.94% | 0.727 |

- Kết quả sau khi thêm table-context (Q005 cũng đã được tách gold quote thành 2 sub-quote; Q056–Q058 đều page_rank=3, quote_rank=3).
- BM25 không lọc năm (99 câu): page 93.94%, quote 91.92%, MRR 0.720.
- BM25 filtered còn miss page Q038, Q080; miss quote thêm Q073, Q093.
- Kết luận tạm thời: trên 100 câu seed v2, BM25 vẫn tốt nhất; dense yếu hơn; RRF fusion chưa có lợi thế. Cần điều chỉnh trọng số/retrieval trước khi dùng hybrid làm mặc định.
- Chi tiết: `eval/results/retrieval_seed_v2_tablectx_*`; bản trước table-context ở `retrieval_seed_v2_*_filtered.json`.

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

- Đã có **100 câu seed v2** (Q001–Q100), AI cross-review 100/100 và human review 100/100 (98 OK; Q026 giữ insufficient; Q030 đã sửa); còn human eval và mục tiêu 200–400 câu.
- Semantic verifier chưa ổn định; nên thử 7B/API hoặc NLI.
- Hybrid retrieval chưa vượt BM25; cần tinh chỉnh fusion / kiểm tra theo nhóm câu hỏi.
- Dense/hybrid answer-level chưa chạy (mới chạy retrieval).
- Văn bản Bộ GD&ĐT chưa có trong corpus; mới có văn bản HUST.
- Human eval, báo cáo tiếng Anh, demo UI.

## Việc tiếp theo

1. Xác nhận Q030 sau khi sửa (hoặc giữ `Q030` flag nếu chưa đồng ý); Q026 giữ làm câu `insufficient` trừ khi bổ sung nguồn học phí 2027.
2. Thử semantic verifier với `qwen2.5:7b` hoặc API; soạn lại prompt verifier để không trả doc_id thay E id.
3. Đánh giá lại hybrid và dense với trọng số/embedding khác; dùng BM25 làm baseline chính.
