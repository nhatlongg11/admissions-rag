# Trạng thái v0 — 20/12/2026

## Đã có

- Repo `admissions-rag`, schema `Constraint`, 4 test (đều pass).
- Corpus v0: **5 tài liệu HUST** (2025–2027), **306 chunks**, mỗi chunk có doc_id/page/year/source_url.
- **33 câu hỏi seed** trong `eval/questions.jsonl`:
  - 32 câu có gold evidence (page + quote) + 1 câu `insufficient` (học phí 2027 không có trong phương án).
  - Bao gồm lookup, condition, negation, version, numeric, missing_info.
- BM25 retrieves + lọc theo năm; script eval retrieval.
- `answer.py` + `tools/ask.py` sẵn sàng gọi Ollama (chưa chạy vì máy chưa cài Ollama).

## Kết quả retrieval baseline (top-5, BM25Okapi, 32 câu có evidence)

| Cấu hình | Page hit@5 | Quote hit@5 | Quote MRR |
|---|---:|---:|---:|
| Không lọc năm | 93.75% | 90.63% | 0.757 |
| Có lọc theo `admission_year` | 100% | 96.88% | 0.814 |

- Nhóm `version` không lọc năm: page hit 6/8; có lọc năm: 8/8 → tín hiệu ban đầu cho thấy lọc năm quan trọng.
- Q026 (insufficient) không tính vào retrieval v0; chỉ dùng để kiểm tra hành vi từ chối.
- Q005 (điều kiện ngoại ngữ) tìm đúng trang nhưng quote trải trên nhiều chunk → quote hit 0; cần cải thiện chunk/citation.
- Đây là seed nhỏ, một người viết, chưa gán nhãn kép; chưa phải kết quả nghiên cứu cuối cùng.

## Chưa có

- Sinh câu trả lời bằng LLM (Ollama/Qwen) và đánh giá answer-level.
- Dense embedding baseline, hybrid, reranker, NLI/rule verifier.
- Văn bản Bộ GD&ĐT trong corpus (mới có văn bản HUST).
- 100+ câu benchmark, dual annotation, human eval.
- README/report bản tiếng Anh, demo UI.

## Ba việc tiếp theo

1. Cài Ollama + pull `qwen2.5:3b`; chạy `tools/ask.py` trên 10 câu seed; ghi lại lỗi.
2. Bổ sung 3–5 văn bản Bộ GD&ĐT (Thông tư 08/2022, 06/2025, 06/2026) và liên kết version.
3. Mở rộng benchmark lên 100 câu, kiểm tra chéo 30 câu, rồi dựng dense/hybrid baseline.
