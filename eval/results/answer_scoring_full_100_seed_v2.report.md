# Answer correctness scoring — full seed v2 (qwen2.5:3b)

- Cấu hình: 100 câu seed v2, qwen2.5:3b, prompt v3, BM25 top_k=5, không semantic verifier.
- Rubric: correct/partial/incorrect cho **nội dung câu trả lời**; verdict label được chấm riêng.
- Strict correct = answer_correct == correct **và** verdict khớp gold_label.
- Chấm bởi 4 AI scorer độc lập, cùng rubric; đây là AI judgment, cần human spot-check.

## Tổng hợp

| Chỉ số | Giá trị |
|---|---:|
| Answer correct | 70/100 |
| Answer partial | 6/100 |
| Answer incorrect | 24/100 |
| Verdict match gold | 86/100 |
| **Strict correct** (answer correct + verdict đúng) | **69/100 (69%)** |

- **17 câu verdict khớp gold nhưng answer chưa đúng**: Q028, Q031, Q032, Q052, Q056, Q057, Q058, Q068, Q073, Q074, Q088, Q089, Q094, Q095, Q096, Q098, Q100.
- **Q090**: answer đúng nội dung nhưng verdict `entailed` thay vì `contradicted`.
- Verdict match 86/100 cao hơn answer correctness 70/100 — không dùng verdict match làm accuracy.

## Theo loại câu hỏi

| Loại | n | correct | partial | incorrect | verdict match | strict correct |
|---|---:|---:|---:|---:|---:|---:|
| condition | 45 | 35 | 5 | 5 | 42 | 35 |
| lookup | 15 | 10 | 1 | 4 | 14 | 10 |
| missing_info | 1 | 0 | 0 | 1 | 0 | 0 |
| negation | 5 | 2 | 0 | 3 | 1 | 1 |
| numeric | 25 | 19 | 0 | 6 | 23 | 19 |
| version | 9 | 4 | 0 | 5 | 6 | 4 |

## Theo năm

| Năm | n | correct | partial | incorrect | verdict match | strict correct |
|---|---:|---:|---:|---:|---:|---:|
| 2025 | 15 | 6 | 3 | 6 | 13 | 6 |
| 2026 | 68 | 51 | 3 | 14 | 59 | 50 |
| 2027 | 17 | 13 | 0 | 4 | 14 | 13 |

## Error types

- `wrong_verdict`: 14
- `incomplete`: 12
- `wrong_fact`: 6
- `wrong_polarity`: 5
- `off_topic`: 5
- `abstention_error`: 5
- `table_reading`: 3
- `hallucination`: 1
- `schema`: 1

## Câu answer đúng nhưng verdict sai

Q090

## Câu verdict đúng nhưng answer chưa đúng

Q028, Q031, Q032, Q052, Q056, Q057, Q058, Q068, Q073, Q074, Q088, Q089, Q094, Q095, Q096, Q098, Q100

## Danh sách đầy đủ

- **Correct (70):** Q001, Q002, Q003, Q005, Q006, Q007, Q008, Q009, Q010, Q011, Q012, Q014, Q016, Q017, Q019, Q020, Q021, Q022, Q024, Q025, Q029, Q030, Q033, Q034, Q035, Q036, Q037, Q038, Q039, Q040, Q041, Q042, Q043, Q044, Q045, Q046, Q047, Q048, Q049, Q050, Q051, Q053, Q054, Q055, Q059, Q060, Q061, Q062, Q063, Q064, Q065, Q067, Q069, Q072, Q075, Q076, Q077, Q078, Q079, Q081, Q082, Q083, Q084, Q085, Q086, Q087, Q090, Q092, Q093, Q097.
- **Partial (6):** Q068, Q073, Q088, Q094, Q096, Q100.
- **Incorrect (24):** Q004, Q013, Q015, Q018, Q023, Q026, Q027, Q028, Q031, Q032, Q052, Q056, Q057, Q058, Q066, Q070, Q071, Q074, Q080, Q089, Q091, Q095, Q098, Q099.

## Nhận xét chính

- **Negation:** 2/5 correct, strict 1/5 — yếu nhất; các câu Q013, Q015, Q018, Q023 sai hướng.
- **Version:** 4/9 correct (2025: 6/15 strict so với 2026: 50/68, 2027: 13/17).
- **Numeric:** 19/25 correct; lỗi ở Q070, Q071 (abstain sai), Q074 (công thức) và Q096 (thiếu điều kiện).
- **Table:** Q056–Q058 incorrect cả 3; cần table-aware generation, không chỉ retrieval.
- **Abstention:** Q026 bịa học phí; Q066/Q070/Q071/Q080/Q099 abstain sai khi nguồn có thông tin.
- **Citation:** answer sai thường đi kèm cite sai; cần semantic citation verifier trước khi tin câu trả lời.

## File

- Chi tiết từng câu: `eval/results/answer_scoring_full_100_seed_v2.jsonl`
- Summary máy đọc: `eval/results/answer_scoring_full_100_seed_v2.summary.json`
- Điểm từng batch (audit): `eval/scoring/batch_1.json` … `batch_4.json`
