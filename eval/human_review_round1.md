# Human review — round 1

> Đã được round 2 thay thế/cập nhật: xem `eval/human_review_round2.md` (100/100 câu).

- File nhận: `review_seed_v2_2026-12-21 (2).json`, lưu tại `eval/review_round1_human.json`.
- Thời điểm export: 2026-12-21T08:05:48Z.
- Số câu đã review: **64** (Q001–Q064); export ghi `reviewed: 64`.
- **Q065 không có trong export** (dù người review nói "65 câu đầu"); Q065–Q100 chưa được human review.
- Kết quả: **62 OK**, **2 cần sửa**: Q026, Q030.

## Xử lý 2 câu bị gắn cờ

### Q026 — ghi chú "Lack of information"

- Câu hỏi: "Theo Phương án tuyển sinh dự kiến năm 2027 của HUST, mức học phí đối với chương trình Cử nhân là bao nhiêu?"
- Gold label hiện tại: `insufficient`; gold answer: "Không đủ dữ kiện: Phương án 2027 không nêu mức học phí; cần văn bản học phí riêng."
- Phương án 2027 không có mục học phí; HUST-2026-CAPNHAT là PDF scan chưa index. Không có nguồn nào trong corpus trả lời được câu này.
- ⇒ **"Lack of information" là hành vi đúng của câu `insufficient` có chủ đích.** Giữ nguyên câu hỏi và nhãn; đã thêm ghi chú vào `notes` của câu. Không sửa dữ liệu.

### Q030 — ghi chú về "phải" khác "được"

- Người review đúng: nguồn HUST-2026-QC p.10 ghi "thí sinh ... **được** tiếp tục tham dự phỏng vấn đánh giá năng lực", không ghi "**phải**".
- Đã sửa:
  - Câu hỏi: "Theo Quy chế tuyển sinh năm 2026 của HUST, thí sinh diện 1.3 sau khi đạt yêu cầu về điểm hồ sơ năng lực được tiếp tục làm gì để kết thúc quá trình xét tuyển?"
  - Gold answer: "Thí sinh được tiếp tục tham dự phỏng vấn đánh giá năng lực để kết thúc quá trình xét tuyển."
  - Gold label giữ nguyên `entailed`; evidence giữ nguyên.
- Cần người review xem lại Q030 sau khi sửa (chưa có xác nhận OK lần 2).

## Còn lại

- Q065–Q100: chưa có human review trong export này.
- Q030: chờ xác nhận sau sửa.
- Q026: đề xuất giữ làm câu `insufficient`; nếu người review muốn thay bằng câu trả lời được thì cần bổ sung nguồn học phí 2027.
- Cảnh báo nguồn 2026: HUST-2026-CAPNHAT (QĐ 6888, 25/06/2026) là scan chưa index; cần kiểm tra bản cập nhật trước khi chốt các câu 2026.

## Trạng thái tổng

- AI cross-review: 100/100 đã qua (4 reviewer độc lập); xem `eval/review_seed_v2.md`.
- Human review: 64/100 đã xem; 62 OK + 2 flag; **chưa hoàn tất**.
- Các câu đã sửa sau human review: **Q030** (thay đổi câu hỏi/gold answer; cần re-review).
