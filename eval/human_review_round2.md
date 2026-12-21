# Human review — final round (round 2)

- File nhận: `review_seed_v2_2026-12-21 (2) (1).json`, lưu tại `eval/review_round2_human.json`.
- Thời điểm export: 2026-12-21T08:25:18Z.
- Số câu đã review: **100/100**; file ghi `reviewed: 100`.
- Q065–Q100 mới được thêm ở round này; tất cả đều `ok`.
- Không có thay đổi quyết định/ghi chú của Q001–Q064 so với round 1.
- Kết quả: **98 OK**, **2 cần sửa** (Q026, Q030), **0 loại bỏ**.

## Trạng thái các câu bị gắn cờ

### Q026 — "Lack of information"

- Giữ nguyên câu `insufficient`: Phương án tuyển sinh dự kiến 2027 không có mức học phí; đây là câu kiểm tra hành vi từ chối trả lời.
- Không sửa gold label/evidence. `notes` đã ghi rõ đây là câu `insufficient` có chủ đích.
- Nếu muốn thay Q026 bằng một câu trả lời được, cần bổ sung nguồn học phí 2027 (hiện chưa có).

### Q030 — "phải" khác "được"

- Đã sửa sau flag round 1:
  - Câu hỏi: "Theo Quy chế tuyển sinh năm 2026 của HUST, thí sinh diện 1.3 sau khi đạt yêu cầu về điểm hồ sơ năng lực được tiếp tục làm gì để kết thúc quá trình xét tuyển?"
  - Gold answer: "Thí sinh được tiếp tục tham dự phỏng vấn đánh giá năng lực để kết thúc quá trình xét tuyển."
  - Evidence giữ nguyên (`HUST-2026-QC` p.10); nhãn giữ nguyên `entailed`.
- Flag Q030 trong export round 2 vẫn còn vì file được xuất từ trạng thái review cũ; người review đã xác nhận bản sửa ("Good") ngày 21/12/2026.
- Q026: người review đã xác nhận giữ nguyên câu `insufficient` ("Okay") ngày 21/12/2026.

## Các câu OK

- **98 câu** còn lại được human review đánh dấu `ok`; status tương ứng trong benchmark: `seed_v2_human_reviewed_ok`.
- Q065–Q100: toàn bộ 36 câu `ok`.

## Trạng thái benchmark

- AI cross-review: 100/100 (4 reviewer AI độc lập) — `eval/review_seed_v2.md`.
- Human review: 100/100 đã xem; **98 OK**, Q026 giữ `insufficient` có chủ đích, Q030 đã sửa — cả hai đã được người review xác nhận ngày 21/12/2026.
- Trạng thái benchmark: **100/100 `seed_v2_human_reviewed_ok`**.
- Lưu ý nguồn: `HUST-2026-CAPNHAT` (QĐ 6888/QĐ-ĐHBK, 25/06/2026) là PDF scan chưa được index.
