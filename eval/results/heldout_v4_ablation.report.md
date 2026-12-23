# Held-out v4 — kết quả chấm mô tả (ẩn tên hệ khi chấm)

> Chấm theo mục 6 và mục 10 của `docs/heldout_v4_plan.md`. Đây là số đếm mô tả trên bộ 100 câu được chọn có chủ đích; không kiểm định ý nghĩa thống kê, không p-value, không suy rộng.
> Báo cáo đã cập nhật sau khi ghép nhãn người kiểm: số AI chấm ban đầu được giữ nguyên; số sau khi kiểm được báo cáo riêng.

Người kiểm chấm 88 thẻ, kiểm tra độc lập.

Các thẻ ngoài mẫu vẫn là nhãn AI.

## Cách chấm và ghép nhãn người kiểm

- Gộp đúng bộ ba `(question, verdict, answer)` của 3B, 7B và verifier v3: 300 dòng đầu ra còn **198 thẻ nội dung duy nhất** (bỏ trùng 102 dòng).
- Xáo trộn bằng seed `20261223`, gán mã thẻ `C001`–`C198`, ẩn hoàn toàn tên hệ; chia thành 8 lô và chấm `answer_correct` **một lần** cho mỗi thẻ.
- `answer_correct` chỉ xét nội dung câu trả lời. Với `gold_label = insufficient`, câu nói đúng là tài liệu chưa nêu/chưa công bố/sẽ thông báo sau được tính `correct` **không phụ thuộc verdict** (mục 10).
- `verdict_match` được tính riêng; `strict_correct` chỉ đúng khi `valid_json = true`, `answer_correct = correct` và `verdict = gold_label`.
- JSON sai/thiếu trường bị tính `incorrect` (`schema`). Không sửa câu hỏi, gold hay verifier.
- Nhãn người kiểm được nhập từ `review_holdout_v4_2026-12-23.json` (exported_at `2026-12-23T06:19:28.771Z`), ghép với khóa riêng `eval/holdout_v4_human_review_key.jsonl`. Ánh xạ: `ok` → `correct`, `fix` → `partial`, `reject` → `incorrect`.
- Trong 198 thẻ nội dung duy nhất: **88 thẻ có nhãn người kiểm** (toàn bộ mẫu đã xuất: 58 thẻ thuộc 29 cặp v3–7B khác điểm + 30 thẻ ngẫu nhiên), **110 thẻ ngoài mẫu vẫn là nhãn AI**. Một thẻ nội dung đã gộp có thể đại diện cho nhiều hệ; nhãn cuối của thẻ được áp dụng cho mọi hệ dùng cùng bộ ba.
- Số AI chấm ban đầu vẫn nằm trong `eval/results/answer_scoring_holdout_v4_*.jsonl` và `answer_scoring_holdout_v4_unique.jsonl`; nhãn sau khi kiểm nằm trong các tệp `*_post_review_*.jsonl`.

### Đối chiếu nhãn trên mẫu người kiểm

- Số thẻ người kiểm: **88/88**; độc lập với nhãn AI và tên hệ khi chấm.
- Trên mẫu 88 thẻ, AI ban đầu: 24 correct / 2 partial / 62 incorrect.
- Trên mẫu 88 thẻ, người kiểm: 28 correct / 0 partial / 60 incorrect (quyết định thô: {'ok': 28, 'reject': 60}).
- Đồng thuận: **83/88**; lệch nhãn: **5 thẻ** (incorrect → correct: 3; partial → incorrect: 1; partial → correct: 1).
- Các thẻ ngoài mẫu không được người kiểm chấm lại và vẫn giữ nhãn AI.

## Số AI chấm ban đầu

| Hệ | Correct | Partial | Incorrect | Verdict match | Strict | JSON hợp lệ | Citation precision TB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3B | 19 | 3 | 78 | 49 | 18 | 95 | 0.2362 |
| 7B | 39 | 4 | 57 | 61 | 39 | 99 | 0.3768 |
| v3 | 28 | 4 | 68 | 60 | 28 | 99 | 0.3364 |

### Phân rã mô tả — AI ban đầu

#### Theo loại câu hỏi

| Ô | Hệ | n | Correct | Partial | Incorrect | Verdict match | Strict |
|---|---|---:|---:|---:|---:|---:|---:|
| insufficient | 3B | 30 | 5 | 0 | 25 | 5 | 5 |
| insufficient | 7B | 30 | 24 | 1 | 5 | 25 | 24 |
| insufficient | v3 | 30 | 10 | 0 | 20 | 10 | 10 |
| negation | 3B | 15 | 1 | 1 | 13 | 1 | 0 |
| negation | 7B | 15 | 1 | 2 | 12 | 3 | 1 |
| negation | v3 | 15 | 1 | 2 | 12 | 3 | 1 |
| table | 3B | 55 | 13 | 2 | 40 | 43 | 13 |
| table | 7B | 55 | 14 | 1 | 40 | 33 | 14 |
| table | v3 | 55 | 17 | 2 | 36 | 47 | 17 |

#### Theo năm tuyển sinh

| Ô | Hệ | n | Correct | Partial | Incorrect | Verdict match | Strict |
|---|---|---:|---:|---:|---:|---:|---:|
| 2025 | 3B | 39 | 11 | 1 | 27 | 22 | 11 |
| 2025 | 7B | 39 | 15 | 2 | 22 | 22 | 15 |
| 2025 | v3 | 39 | 14 | 1 | 24 | 25 | 14 |
| 2026 | 3B | 60 | 7 | 2 | 51 | 26 | 6 |
| 2026 | 7B | 60 | 23 | 2 | 35 | 38 | 23 |
| 2026 | v3 | 60 | 13 | 3 | 44 | 34 | 13 |
| 2027 | 3B | 1 | 1 | 0 | 0 | 1 | 1 |
| 2027 | 7B | 1 | 1 | 0 | 0 | 1 | 1 |
| 2027 | v3 | 1 | 1 | 0 | 0 | 1 | 1 |

#### Theo văn phong (applicant = thí sinh; formal = trang trọng)

| Ô | Hệ | n | Correct | Partial | Incorrect | Verdict match | Strict |
|---|---|---:|---:|---:|---:|---:|---:|
| applicant | 3B | 50 | 7 | 2 | 41 | 22 | 7 |
| applicant | 7B | 50 | 19 | 3 | 28 | 30 | 19 |
| applicant | v3 | 50 | 10 | 3 | 37 | 27 | 10 |
| formal | 3B | 50 | 12 | 1 | 37 | 27 | 11 |
| formal | 7B | 50 | 20 | 1 | 29 | 31 | 20 |
| formal | v3 | 50 | 18 | 1 | 31 | 33 | 18 |

## Số sau khi người kiểm

> Nhãn người kiểm thay thế nhãn AI trên 88 thẻ đã kiểm; 110 thẻ ngoài mẫu vẫn là nhãn AI. `verdict_match` và `strict_correct` được tính lại từ nhãn cuối; verdict của hệ không đổi.

| Hệ | Correct | Partial | Incorrect | Verdict match | Strict | JSON hợp lệ | Citation precision TB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3B | 21 | 2 | 77 | 49 | 19 | 95 | 0.2362 |
| 7B | 41 | 3 | 56 | 61 | 41 | 99 | 0.3768 |
| v3 | 31 | 3 | 66 | 60 | 30 | 99 | 0.3364 |

### Phân rã mô tả — sau khi người kiểm

#### Theo loại câu hỏi

| Ô | Hệ | n | Correct | Partial | Incorrect | Verdict match | Strict |
|---|---|---:|---:|---:|---:|---:|---:|
| insufficient | 3B | 30 | 6 | 0 | 24 | 5 | 5 |
| insufficient | 7B | 30 | 25 | 0 | 5 | 25 | 25 |
| insufficient | v3 | 30 | 11 | 0 | 19 | 10 | 10 |
| negation | 3B | 15 | 1 | 1 | 13 | 1 | 0 |
| negation | 7B | 15 | 1 | 2 | 12 | 3 | 1 |
| negation | v3 | 15 | 1 | 2 | 12 | 3 | 1 |
| table | 3B | 55 | 14 | 1 | 40 | 43 | 14 |
| table | 7B | 55 | 15 | 1 | 39 | 33 | 15 |
| table | v3 | 55 | 19 | 1 | 35 | 47 | 19 |

#### Theo năm tuyển sinh

| Ô | Hệ | n | Correct | Partial | Incorrect | Verdict match | Strict |
|---|---|---:|---:|---:|---:|---:|---:|
| 2025 | 3B | 39 | 12 | 1 | 26 | 22 | 11 |
| 2025 | 7B | 39 | 16 | 1 | 22 | 22 | 16 |
| 2025 | v3 | 39 | 15 | 1 | 23 | 25 | 14 |
| 2026 | 3B | 60 | 8 | 1 | 51 | 26 | 7 |
| 2026 | 7B | 60 | 24 | 2 | 34 | 38 | 24 |
| 2026 | v3 | 60 | 15 | 2 | 43 | 34 | 15 |
| 2027 | 3B | 1 | 1 | 0 | 0 | 1 | 1 |
| 2027 | 7B | 1 | 1 | 0 | 0 | 1 | 1 |
| 2027 | v3 | 1 | 1 | 0 | 0 | 1 | 1 |

#### Theo văn phong (applicant = thí sinh; formal = trang trọng)

| Ô | Hệ | n | Correct | Partial | Incorrect | Verdict match | Strict |
|---|---|---:|---:|---:|---:|---:|---:|
| applicant | 3B | 50 | 9 | 1 | 40 | 22 | 8 |
| applicant | 7B | 50 | 20 | 2 | 28 | 30 | 20 |
| applicant | v3 | 50 | 12 | 2 | 36 | 27 | 11 |
| formal | 3B | 50 | 12 | 1 | 37 | 27 | 11 |
| formal | 7B | 50 | 21 | 1 | 28 | 31 | 21 |
| formal | v3 | 50 | 19 | 1 | 30 | 33 | 19 |

## Các thẻ lệch nhãn (5/88)

| Thẻ kiểm | Câu | Hệ dùng cùng bộ ba | Nhãn AI ban đầu | Nhãn người kiểm | Quyết định thô | Ghi chú người kiểm |
|---|---|---|---|---|---|---|
| R005 | W002 | 3B, v3 | `incorrect` | `correct` | `ok` | (không ghi chú) |
| R009 | W092 | 7B, v3 | `incorrect` | `correct` | `ok` | (không ghi chú) |
| R010 | W057 | 3B, v3 | `incorrect` | `correct` | `ok` | (không ghi chú) |
| R035 | W097 | 3B, v3 | `partial` | `incorrect` | `reject` | Chỉ lấy cận dưới (40), bỏ khoảng 40 - 50. |
| R066 | W002 | 7B | `partial` | `correct` | `ok` | (không ghi chú) |

Ghi chú: các thẻ `ok` không kèm ghi chú trong tệp người kiểm; nhãn người kiểm được giữ đúng theo tệp, không tự suy diễn lại.

## So sánh mô tả verifier v3 với 7B

### AI ban đầu

- Strict sửa được: W046, W096, W098
- Strict làm hỏng: W006, W008, W009, W011, W012, W014, W016, W019, W021, W022, W024, W026, W029, W030
- `answer_correct` tốt hơn: W046, W096, W098
- `answer_correct` kém đi: W006, W008, W009, W011, W012, W014, W016, W019, W021, W022, W024, W026, W029, W030
- `verdict_match` tốt hơn: W046, W054, W057, W063, W070, W071, W077, W078, W083, W084, W087, W096, W097, W098
- `verdict_match` kém đi: W002, W006, W008, W009, W011, W012, W014, W016, W019, W021, W022, W024, W026, W029, W030
- Các câu khác nhau theo từng chỉ số: strict = W006, W008, W009, W011, W012, W014, W016, W019, W021, W022, W024, W026, W029, W030, W046, W096, W098; answer_correct = W002, W006, W008, W009, W011, W012, W014, W016, W019, W021, W022, W024, W026, W029, W030, W046, W096, W097, W098; verdict_match = W002, W006, W008, W009, W011, W012, W014, W016, W019, W021, W022, W024, W026, W029, W030, W046, W054, W057, W063, W070, W071, W077, W078, W083, W084, W087, W096, W097, W098.
- Nguồn câu trả lời cuối của v3: `{'7b': 67, '3b': 33}`; trigger: `{'none': 67, 'false_abstention_rescue': 31, 'dangling_list_completion': 2}`.

### Sau khi người kiểm

- Strict sửa được: W046, W057, W096, W098
- Strict làm hỏng: W002, W006, W008, W009, W011, W012, W014, W016, W019, W021, W022, W024, W026, W029, W030
- `answer_correct` tốt hơn: W046, W057, W096, W098
- `answer_correct` kém đi: W006, W008, W009, W011, W012, W014, W016, W019, W021, W022, W024, W026, W029, W030
- `verdict_match` tốt hơn: W046, W054, W057, W063, W070, W071, W077, W078, W083, W084, W087, W096, W097, W098
- `verdict_match` kém đi: W002, W006, W008, W009, W011, W012, W014, W016, W019, W021, W022, W024, W026, W029, W030
- Các câu khác nhau theo từng chỉ số: strict = W002, W006, W008, W009, W011, W012, W014, W016, W019, W021, W022, W024, W026, W029, W030, W046, W057, W096, W098; answer_correct = W006, W008, W009, W011, W012, W014, W016, W019, W021, W022, W024, W026, W029, W030, W046, W057, W096, W098; verdict_match = W002, W006, W008, W009, W011, W012, W014, W016, W019, W021, W022, W024, W026, W029, W030, W046, W054, W057, W063, W070, W071, W077, W078, W083, W084, W087, W096, W097, W098.
- Nguồn câu trả lời cuối của v3: `{'7b': 67, '3b': 33}`; trigger: `{'none': 67, 'false_abstention_rescue': 31, 'dangling_list_completion': 2}`.

Chênh lệch chỉ được báo cáo mô tả. Bộ 100 câu được chọn có chủ đích, một câu 2027, 15 negation, 30 insufficient; không có kiểm định ý nghĩa thống kê và không suy rộng.

## Lưu ý về nhãn và gold

- Không ghi nhận nghi vấn gold nào trong quá trình chấm; không có câu hỏi, gold answer/label/evidence hay verifier nào bị sửa.
- Người kiểm chấm 88 thẻ, kiểm tra độc lập. Đây là kiểm tra độc lập trên mẫu 88 thẻ đã xuất (gồm toàn bộ thẻ của các cặp v3–7B khác điểm và 30 thẻ ngẫu nhiên), không phải chấm lại toàn bộ 198 thẻ.
- Các thẻ ngoài mẫu vẫn là nhãn AI. Cụ thể, 110/198 thẻ nội dung ngoài mẫu giữ nguyên nhãn AI ban đầu.
- Nhãn AI ban đầu vẫn được lưu và báo cáo riêng; bảng sau khi kiểm chỉ thay nhãn `answer_correct` của các thẻ có người kiểm.
