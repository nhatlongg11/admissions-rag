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

## Answer smoke v1 — qwen2.5:3b, top_k=3 (21/12/2026)

Chạy `tools/eval_answers.py` trên 7 câu; kết quả lưu ở `eval/results/answer_smoke_v1.jsonl` và
`eval/results/answer_smoke_v1.summary.json`. Output LLM được validate bằng Pydantic (`AnswerOut`);
nếu schema sai sẽ retry một lần bằng `build_repair_prompt`.

- **7/7 output hợp lệ schema**, không cần retry lần nào.
- **5/7 verdict khớp gold**: Q001, Q003, Q005, Q008, Q013.
- Nội dung đúng hoàn toàn (chấm thủ công, bước đầu): **Q001, Q003, Q008, Q013 (4/7)**.
  - Q005: đúng một phần — nêu VSTEP B1 và IELTS 5.0 nhưng thiếu điều kiện thứ ba
    (điểm thi tốt nghiệp THPT môn tiếng Anh/Trung/Hàn ≥ 6.5).
  - Q006: sai — trả `contradicted` với "Không yêu cầu IELTS academic tối thiểu 6.5..." (nguồn: TROY-IT 5.5, EET-AU 6.5).
  - Q018: sai — trả `contradicted`/"Không"; gold `entailed` (có ưu tiên nếu đăng ký).
- **Citation vẫn còn lỗi**: Q013 chỉ cite E2 (câu điều kiện chung), trong khi điều kiện loại trừ FL1–FL4 nằm ở E1;
  Q003 cite E1–E3 (thừa); Q005 cite E1 nhưng bằng chứng điều kiện thứ ba bị tách sang E2.
  Q001 đã cite đúng E1. Lỗi Q005 cho thấy cần overlap/parent context cho chunk.
- Thời gian: câu đầu ~26 giây (nạp model), các câu sau ~3–4 giây/câu trên RTX 3050 4 GB.

## Chưa có

- Dense embedding baseline, hybrid, reranker, NLI/rule verifier.
- Văn bản Bộ GD&ĐT trong corpus (mới có văn bản HUST).
- 100+ câu benchmark, dual annotation, human eval.
- README/report bản tiếng Anh, demo UI.
- Retry path của schema chưa được kích hoạt trong 7 câu này (mới test bằng unit test).

## Ba việc tiếp theo

1. Cài Ollama + pull `qwen2.5:3b`; chạy `tools/ask.py` trên 10 câu seed; ghi lại lỗi.
2. Bổ sung 3–5 văn bản Bộ GD&ĐT (Thông tư 08/2022, 06/2025, 06/2026) và liên kết version.
3. Mở rộng benchmark lên 100 câu, kiểm tra chéo 30 câu, rồi dựng dense/hybrid baseline.
