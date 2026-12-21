# Cross-review seed v2 (21/12/2026)

## Phạm vi và phương pháp

- 100 câu (`eval/questions.jsonl`, Q001–Q100), gồm 99 câu có gold evidence + Q026 `insufficient`.
- **4 AI reviewer độc lập** (context mới, read-only), mỗi người 25 câu:
  - reviewer-1: Q001–Q025
  - reviewer-2: Q026–Q050
  - reviewer-3: Q051–Q075
  - reviewer-4: Q076–Q100
- Mỗi reviewer kiểm tra: gold answer vs evidence; label theo quy ước có/không; quote đúng trang/tài liệu; năm/version; trùng lặp; câu hỏi có trả lời được chỉ từ evidence không.
- Kiểm tra tự động bổ sung: ID tuần tự Q001–Q100; không trùng câu hỏi sau chuẩn hóa; field bắt buộc đầy đủ; nhãn các câu hỏi có/không (13 câu) khớp hướng trả lời; Q090 bị heuristic đánh dấu "echo" nhưng đã kiểm tra lại, không phải lỗi.
- Đây là **AI cross-review**, không phải người thứ hai; vẫn cần human review trước khi dùng làm benchmark chính thức.

## Kết quả

| Reviewer | Batch | BLOCKER | SHOULD-FIX | Clean |
|---|---|---:|---:|---:|
| reviewer-1 | Q001–Q025 | 0 | 4 | 21 |
| reviewer-2 | Q026–Q050 | 0 | 0 | 25 |
| reviewer-3 | Q051–Q075 | 0 | 0 | 25 |
| reviewer-4 | Q076–Q100 | 0 | 0 | 25 |

### Các lỗi đã sửa (từ reviewer-1)

1. **Q002** — `question_type` từ `condition` → `lookup` (câu liệt kê phương thức, không phải điều kiện).
2. **Q005** — gold quote dài bị giữa chunk; đã tách thành 2 sub-quote (nhóm VSTEP/IELTS và điều kiện THPT 6.5), mỗi quote nằm gọn trong 1 chunk, answer/label giữ nguyên.
3. **Q009** — quote cũ thiếu chủ ngữ "Chương trình đào tạo Tài năng"; đã mở rộng quote từ "Chương trình đào tạo Tài năng:" đến hết câu "Tổng thời gian đào tạo 05 năm...".
4. **Q013** — quote cũ chỉ là ô bảng; đã mở rộng gồm "Bảng 1. Quy định ... HSG" + hàng "1 Toán ... trừ 4 chương trình Ngôn ngữ ..." để tự chứng minh phạm vi loại trừ.

Sau khi sửa, generator xác nhận cả 4 quote hợp lệ trên đúng trang; Q005 mỗi sub-quote nằm trong đúng 1 chunk.

## Caveat còn lại

- **HUST-2026-CAPNHAT** (QĐ 6888/QĐ-ĐHBK, ký số 25/06/2026) là PDF scan, không có text layer, đã bị loại khỏi corpus (`ingest:false`). Reviewer-3 lưu ý các câu dùng HUST-2026-TTTS có thể bị ảnh hưởng nếu văn bản cập nhật thay đổi phí/điều kiện/công thức; chưa kiểm chứng được.
- Các PDF 2026 TTTS/QC có trường ngày/ký để trống trong bản tải về; cần đối chiếu bản ký chính thức.
- Cần human reviewer xem lại 100 câu (đặc biệt các câu vừa sửa Q002/Q005/Q009/Q013).

## Status sau review

- `status` từng câu: `seed_v2_ai_cross_reviewed_human_review_pending`.
- Chưa tuyên bố đây là benchmark đã được con người kiểm chứng.
