# Holdout seed v3 — human spot-check 30 câu

- Người review: user (export từ HTML review pack)
- Ngày export: 2026-12-21T14:43:42.512Z
- File kết quả gốc: `eval/human_review_holdout_v3_spotcheck30.json`
- Phạm vi: 30 câu được chọn trong `eval/holdout_v3_human_spotcheck_30.md` / `eval/review_pack_holdout_v3_30.html`.
- Kết quả: **30/30 OK**; không có câu `Cần sửa` hoặc `Loại bỏ`.
- Ghi chú duy nhất: **H098** — đáp án đúng, khớp Danh mục CTĐT 2026 (68/68 mã có K01); yêu cầu kiểm tra lại link và trang của bằng chứng `HUST-2026-TTTS`.

## Xử lý ghi chú H098

- Đã kiểm tra bằng chứng trong `data/processed/HUST-2026-TTTS.txt`: quote nằm ở page 4 và nêu K01 dùng cho tất cả các mã tuyển sinh.
- Đã kiểm tra HTTP HEAD ngày 2026-12-21:
  - nguồn `HUST-2026-TTTS`: https://hust.edu.vn/uploads/sys/tuyen-sinh/2023_06/thong-tin-tuyen-sinh-dai-hoc-2026f.pdf → HTTP 200.
  - danh mục CTĐT 2026 trong ghi chú: https://hust.edu.vn/uploads/sys/tuyen-sinh/2026_05/danh-muc-chuong-trinh-dao-tao-2026.pdf → HTTP 200.
- Không cần sửa gold answer/evidence; đã bổ sung ghi chú human spot-check vào notes của H098.

## Trạng thái benchmark

- Cả 100 câu H001–H100: `status = holdout_v3_ai_reviewed_human_spotcheck30_ok`.
- 30 câu đã human spot-check OK; 70 câu còn lại mới qua AI review độc lập, chưa được human review riêng.
- AI review: 4 reviewer độc lập, 100% câu, 7 findings đã xử lý (xem `eval/holdout_v3_review_summary.md`).

## Việc tiếp theo

Chạy ablation sạch trên held-out seed v3: 3B, 7B, v1, deterministic-only, v2/NLI; không tune threshold trên bộ này.
