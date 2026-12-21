# Answer-level evaluation — full seed v2 (qwen2.5:3b)

- Cấu hình: `qwen2.5:3b`, prompt v3, BM25, `top_k=5`, lọc theo năm, không bật semantic verifier.
- Bộ câu: 100 câu seed v2 (99 câu có gold evidence + Q026 `insufficient`), human review đã chốt.
- Kết quả gốc: `eval/results/answer_full_100_seed_v2_qwen2.5-3b.jsonl`
- Summary: `eval/results/answer_full_100_seed_v2_qwen2.5-3b.summary.json`

## Chỉ số tự động

| Chỉ số | Kết quả |
|---|---:|
| Câu trả lời pass JSON schema | 99/100 |
| Verdict khớp gold_label | 86/100 |
| Citation precision trung bình | 0.51 |
| Câu có numeric grounding warning | 4 |
| Lỗi gọi model | 0 |

- Q091 là câu duy nhất fail schema: model trả JSON có `answer: ""` sau retry (bị validate `string_too_short`).
- **86/100 verdict match không đồng nghĩa 86% câu trả lời đúng**; nhiều câu có verdict đúng nhưng answer sai hoặc thiếu (xem phần dưới). Cần chấm answer correctness thủ công/AI judge.

## Theo loại câu hỏi

| Loại | n | JSON hợp lệ | Verdict khớp gold | Citation precision TB |
|---|---:|---:|---:|---:|
| condition | 45 | 44 | 42 | 0.536 |
| lookup | 15 | 15 | 14 | 0.382 |
| numeric | 25 | 25 | 23 | 0.635 |
| version | 9 | 9 | 6 | 0.281 |
| negation | 5 | 5 | 1 | 0.567 |
| missing_info | 1 | 1 | 0 | 0.000 |

## Các lỗi nổi bật

- **Q026 (abstention):** gold `insufficient` (phương án 2027 không nêu học phí), model bịa "400 triệu đồng", verdict `entailed`. Đây là lỗi từ chối trả lời quan trọng.
- **Q070, Q071 (phí):** model trả `insufficient` dù nguồn có phí; bỏ sót evidence.
- **Q080, Q099:** model trả `insufficient` dù nguồn có câu trả lời.
- **Q066:** model trả `insufficient` dù nguồn liệt kê môn HSG cấp tỉnh.
- **Q056–Q058 (bảng số lượng theo môn):** câu trả lời lạc đề/tiếng Anh/không nêu số/chương trình; vấn đề đọc bảng.
- **Q013, Q015, Q018, Q023, Q027, Q090:** verdict sai so với gold label (chủ yếu yes/no và phủ định).
- **Q091:** fail schema (answer rỗng).
- **Citation:** precision trung bình 0.51; nhiều câu cite thêm chunk không phải gold (Q004, Q019, Q026, Q031, Q038...).
- **Grounding warnings:** Q026 (số 400), Q039 (500.000), Q041 (ngày/giờ), Q049 (số 11) — các citation không chứa con số trong câu trả lời.

## Đọc kết quả

- Negation và version là hai nhóm yếu nhất theo verdict match (1/5 và 6/9).
- Model 3B trả lời đúng một phần đáng kể các câu điều kiện/số học, nhưng độ tin cậy citation thấp và dễ bịa khi thiếu dữ kiện.
- Bước tiếp theo: chấm answer correctness (thủ công/AI judge), phân loại lỗi constraint/version/abstain, rồi thử qwen2.5:7b trên toàn bộ 100 câu hoặc trên tập lỗi.
