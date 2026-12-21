# Trạng thái v0 — cập nhật 21/12/2026

## Đã có

- Repo `admissions-rag`, schema `Constraint`, 13 test (đều pass).
- Corpus v0: **5 tài liệu HUST** (2025–2027), 306 chunks, mỗi chunk có doc_id/page/year/source_url.
- **33 câu hỏi seed** trong `eval/questions.jsonl`:
  - 32 câu có gold evidence (page + quote) + 1 câu `insufficient` (học phí 2027 không có trong phương án).
  - Bao gồm lookup, condition, negation, version, numeric, missing_info.
- BM25 retriever + lọc theo năm; script eval retrieval.
- `answer.py`: prompt v2, Pydantic `AnswerOut`, retry sửa JSON một lần, gọi Ollama; `tools/ask.py`; `tools/eval_answers.py`.
- Chunk overlap 250 ký tự giữa các chunk liên tiếp (sửa từ 21/12/2026) để điều kiện bị cắt không bị mất khỏi chunk kế tiếp.
- Citation check v0:
  - Runtime: `check_grounding()` kiểm tra số trong answer có xuất hiện ở evidence được cite (chỉ là kiểm tra số, chưa phải verifier ngữ nghĩa).
  - Eval: `tools/eval_answers.py` tính `citation_precision` (cited chunk có chứa câu trong gold evidence không) và
    `citation_gold_sentence_coverage`.

## Kết quả retrieval baseline (top-5, BM25Okapi, 32 câu có evidence)

| Cấu hình | Page hit@5 | Quote hit@5 | Quote MRR |
|---|---:|---:|---:|
| Không lọc năm | 93.75% | 90.63% | 0.774 |
| Có lọc theo `admission_year` | 100% | 96.88% | 0.824 |

- Nhóm `version` không lọc năm: page hit 6/8; có lọc năm: 8/8.
- Q005 vẫn không có toàn bộ gold quote trong một chunk (gold quote dài, trải nhiều câu), nhưng overlap giúp chunk kế tiếp
  chứa đủ cả 3 điều kiện; answer-level đã trả lời đủ 3 điều kiện.
- Q026 (`insufficient`) không tính vào retrieval v0; chỉ dùng để kiểm tra hành vi từ chối.

## Answer smoke v1 — trước chunk overlap (chỉ để so sánh)

- 7/7 output hợp lệ schema; 5/7 verdict khớp gold; 4/7 nội dung đúng hoàn toàn.
- Q005 thiếu điều kiện thứ 3, Q006 sai, Q018 sai; citation còn lỗi.
- Lưu ở `eval/results/answer_smoke_v1.jsonl`.

## Answer smoke v2 — sau chunk overlap + prompt v2 + AnswerOut (qwen2.5:3b, top_k=3)

Kết quả lưu ở `eval/results/answer_smoke_v2.jsonl` và `answer_smoke_v2.summary.json`.

- **7/7 output hợp lệ schema** (tất cả attempt 1; retry chưa kích hoạt).
- **6/7 verdict khớp gold** (chỉ Q018 wrong).
- Nội dung đúng hoàn toàn (chấm thủ công, bước đầu): **Q001, Q003, Q005, Q008, Q013 (5/7)**;
  - Q006 sai: gộp TROY-IT 5.5 và EET-AU 6.5 thành "cả hai 6.5".
  - Q018 sai: trả `contradicted`/"Không"; gold `entailed` (có ưu tiên nếu đăng ký).
- **Citation precision trung bình: 0.643** (per-question: Q001 1.0; Q003 0.5; Q005 1.0; Q006 0.5; Q008 0.5; Q013 0.0; Q018 1.0).
  - Q013 trả lời "Không" đúng nhưng cite E2 (chỉ là điều kiện chung) thay vì E1 (đoạn loại trừ FL1–FL4).
  - Q003/Q006/Q008 cite thêm một evidence không chứa câu trả lời.
- **Grounding warnings = 0**: numeric check không bắt được các lỗi Q006/Q013/Q018; cần verifier ngữ nghĩa/citation mạnh hơn.
- Thời gian: câu đầu 12.3 giây, các câu sau ~3.5–5.2 giây/câu trên RTX 3050 4 GB.

## Chưa có

- Dense embedding baseline, hybrid, reranker, NLI/rule verifier, semantic citation verifier.
- Văn bản Bộ GD&ĐT trong corpus (mới có văn bản HUST).
- 100+ câu benchmark, dual annotation, human eval.
- README/report bản tiếng Anh, demo UI.

## Ba việc tiếp theo

1. Sửa lỗi đọc bảng hai giá trị (Q006) và câu hỏi có/không (Q018): thử prompt kèm ví dụ, hoặc dùng model mạnh hơn (7B/API).
2. Citation verifier: kiểm tra E được cite có thực sự chứa nội dung trả lời, không chỉ numeric check; Q013 là ca thử.
3. Mở rộng benchmark lên 100 câu + kiểm tra chéo, rồi dựng dense/hybrid baseline.
