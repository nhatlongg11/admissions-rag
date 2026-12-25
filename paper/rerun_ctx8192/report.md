# Chạy lại num_ctx 8192: số cũ và số mới

Sinh bởi `paper/rerun_report.py`. Post-hoc; bộ v4 chỉ mô tả.
Mới (cuối) = sau khi tác giả sửa 5 thẻ chỉ ghi "Không" thành partial theo rubric v4, sau khi đã mở khóa: R049, R063, R080, R086, R101. Mới (gửi) = nhãn như tác giả gửi lúc đầu.

## Held-out v3

Mỗi ô: cũ → mới (cuối) / mới (gửi).

| Hệ | strict | condition | lookup | negation | numeric | version | từng bị cắt /8 | nguyên vẹn /92 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3B | 59 → 65 / 66 | 15 → 16 / 16 | 18 → 19 / 19 | 3 → 3 / 4 | 17 → 19 / 19 | 6 → 8 / 8 | 0 → 5 / 6 | 59 → 60 / 60 |
| 7B | 76 → 82 / 82 | 22 → 21 / 21 | 19 → 20 / 20 | 9 → 10 / 10 | 18 → 21 / 21 | 8 → 10 / 10 | 0 → 7 / 7 | 76 → 75 / 75 |
| verifier v3 | 80 → 85 / 85 | 22 → 21 / 21 | 20 → 21 / 21 | 10 → 10 / 10 | 20 → 23 / 23 | 8 → 10 / 10 | 1 → 7 / 7 | 79 → 78 / 78 |
| (a) không rescue | 77 → 82 / 82 | 22 → 21 / 21 | 19 → 20 / 20 | 10 → 10 / 10 | 18 → 21 / 21 | 8 → 10 / 10 | 1 → 7 / 7 | 76 → 75 / 75 |
| (b) bỏ kiểm tra số | 80 → 85 / 85 | 22 → 21 / 21 | 20 → 21 / 21 | 10 → 10 / 10 | 20 → 23 / 23 | 8 → 10 / 10 | 1 → 7 / 7 | 79 → 78 / 78 |
| (c) bắt buộc có số | 80 → 85 / 85 | 22 → 21 / 21 | 20 → 21 / 21 | 10 → 10 / 10 | 20 → 23 / 23 | 8 → 10 / 10 | 1 → 7 / 7 | 79 → 78 / 78 |

| Hệ | sửa được so với 7B | làm hỏng so với 7B |
| --- | --- | --- |
| verifier v3 | 4 → 3 / 3 | 0 → 0 / 0 |
| (a) không rescue | 1 → 0 / 0 | 0 → 0 / 0 |
| (b) bỏ kiểm tra số | 4 → 3 / 3 | 0 → 0 / 0 |
| (c) bắt buộc có số | 4 → 3 / 3 | 0 → 0 / 0 |

Từ chối (không phụ thuộc nhãn chấm), cũ → mới:

| Hệ | tổng | đúng | sai |
| --- | --- | --- | --- |
| 3B | 5 → 5 | 0 → 0 | 5 → 5 |
| 7B | 8 → 9 | 0 → 0 | 8 → 9 |
| verifier v3 | 1 → 1 | 0 → 0 | 1 → 1 |
| (a) không rescue | 8 → 9 | 0 → 0 | 8 → 9 |
| (b) bỏ kiểm tra số | 0 → 0 | 0 → 0 | 0 → 0 |
| (c) bắt buộc có số | 2 → 2 | 0 → 0 | 2 → 2 |

| Model | changed_cut | changed_whole | verdict_changed_whole | labels_from_cards | invalid_json_old | invalid_json_new |
| --- | --- | --- | --- | --- | --- | --- |
| 3B | 8 | 4 | 2 | 12 | 2 | 0 |
| 7B | 8 | 4 | 1 | 12 | 0 | 0 |

McNemar chính xác so với 7B (post-hoc), cũ → cuối / gửi: 0.125 → 0.25 / 0.25

## Held-out v4

Mỗi ô: cũ → mới (cuối) / mới (gửi).

| Hệ | strict | insufficient | negation | table | từng bị cắt /19 | nguyên vẹn /81 |
| --- | --- | --- | --- | --- | --- | --- |
| 3B | 18 → 27 / 31 | 5 → 5 / 5 | 0 → 0 / 4 | 13 → 22 / 22 | 0 → 8 / 11 | 18 → 19 / 20 |
| 7B | 40 → 50 / 50 | 25 → 25 / 25 | 1 → 3 / 3 | 14 → 22 / 22 | 0 → 10 / 10 | 40 → 40 / 40 |
| verifier v3 | 28 → 39 / 41 | 10 → 10 / 10 | 1 → 3 / 5 | 17 → 26 / 26 | 0 → 11 / 12 | 28 → 28 / 29 |
| (a) không rescue | 40 → 50 / 50 | 25 → 25 / 25 | 1 → 3 / 3 | 14 → 22 / 22 | 0 → 10 / 10 | 40 → 40 / 40 |
| (b) bỏ kiểm tra số | 22 → 33 / 35 | 4 → 4 / 4 | 1 → 3 / 5 | 17 → 26 / 26 | 0 → 11 / 12 | 22 → 22 / 23 |
| (c) bắt buộc có số | 32 → 43 / 43 | 14 → 14 / 14 | 1 → 3 / 3 | 17 → 26 / 26 | 0 → 11 / 11 | 32 → 32 / 32 |

| Hệ | sửa được so với 7B | làm hỏng so với 7B |
| --- | --- | --- |
| verifier v3 | 3 → 4 / 6 | 15 → 15 / 15 |
| (a) không rescue | 0 → 0 / 0 | 0 → 0 / 0 |
| (b) bỏ kiểm tra số | 3 → 4 / 6 | 21 → 21 / 21 |
| (c) bắt buộc có số | 3 → 4 / 4 | 11 → 11 / 11 |

Từ chối (không phụ thuộc nhãn chấm), cũ → mới:

| Hệ | tổng | đúng | sai |
| --- | --- | --- | --- |
| 3B | 19 → 18 | 5 → 5 | 14 → 13 |
| 7B | 51 → 58 | 25 → 25 | 26 → 33 |
| verifier v3 | 20 → 24 | 10 → 10 | 10 → 14 |
| (a) không rescue | 51 → 58 | 25 → 25 | 26 → 33 |
| (b) bỏ kiểm tra số | 13 → 16 | 4 → 4 | 9 → 12 |
| (c) bắt buộc có số | 26 → 32 | 14 → 14 | 12 → 18 |

| Model | changed_cut | changed_whole | verdict_changed_whole | labels_from_cards | invalid_json_old | invalid_json_new |
| --- | --- | --- | --- | --- | --- | --- |
| 3B | 19 | 6 | 3 | 25 | 5 | 0 |
| 7B | 19 | 16 | 2 | 35 | 1 | 0 |

## Thẻ đối chứng

Trùng nhãn cũ: 19/20. Khác: R018 (partial → incorrect).
