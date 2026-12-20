# Phạm vi dữ liệu — cần điền trước khi thu thập

## 1. Quyết định phạm vi

- **Trường:** [điền tên trường, ví dụ Trường Đại học ...]
- **Năm tuyển sinh:** [ví dụ 2024, 2025, 2026] (2–3 năm, nên có ít nhất một thay đổi quy định)
- **Số tài liệu mục tiêu:** 10–15 tài liệu chính
- **Ngày điền:** [YYYY-MM-DD]

Tiêu chí chọn trường:

- Có đề án tuyển sinh/bản PDF hoặc HTML chính thức cho từng năm, dễ tải.
- Có ít nhất 2 phương thức xét tuyển và nhiều điều kiện/ưu tiên/ngoại lệ.
- Tên tài liệu và năm rõ ràng; không phải bản tổng hợp từ blog.

## 2. Danh mục tài liệu cần kiểm tra/thu thập

| doc_id | Loại | Cơ quan ban hành | Năm | Tên tài liệu / URL | Ngày tải | Trạng thái hiệu lực | Ghi chú |
|---|---|---|---|---|---|---|---|
| MOET-TT-08-2022 | thông tư | Bộ GD&ĐT | — | Thông tư 08/2022/TT-BGDĐT ban hành Quy chế tuyển sinh đại học, tuyển sinh cao đẳng ngành Giáo dục Mầm non | | cần xác minh | văn bản nền |
| MOET-TT-95-2026 | thông tư | Bộ GD&ĐT | 2026 | Thông tư 95/2026/TT-BGDĐT sửa đổi một số thông tư về xác định số lượng tuyển sinh, chương trình đào tạo, tuyển sinh và đào tạo… | | cần xác minh | ví dụ văn bản sửa đổi |
| SCHOOL-DEAN-[N1] | đề án | [TRƯỜNG] | [N1] | Đề án tuyển sinh năm [N1] | | | |
| SCHOOL-DEAN-[N2] | đề án | [TRƯỜNG] | [N2] | Đề án tuyển sinh năm [N2] | | | |
| SCHOOL-DEAN-[N3] | đề án | [TRƯỜNG] | [N3] | Đề án tuyển sinh năm [N3] | | | |
| SCHOOL-NOTICE-... | thông báo | [TRƯỜNG] | | Thông báo hướng dẫn tuyển sinh... | | | nếu có |

> **Quan trọng:** kiểm tra lại số hiệu, ngày ban hành và hiệu lực trên nguồn chính thức
> (`moet.gov.vn`, `vbpl.vn`, trang của trường). Bảng trên là danh sách cần kiểm tra, không phải
> khẳng định các văn bản còn hiệu lực tại thời điểm làm.

## 3. Nguồn chính thức cần dùng

- Bộ GD&ĐT — Văn bản QPPL: https://moet.gov.vn/van-ban/van-ban-quy-pham-phap-luat
- Cổng thông tin Bộ GD&ĐT: https://moet.gov.vn/
- Cổng thông tin tuyển sinh: https://tuyensinh.moet.gov.vn/ (kiểm tra trạng thái hoạt động)
- CSDL quốc gia về văn bản pháp luật: https://vbpl.vn/
- Trang tuyển sinh chính thức của trường: [URL]
- Không dùng blog, bài tổng hợp, fanpage, video tư vấn làm bằng chứng.

## 4. Ngoài phạm vi (MVP)

- Nhiều trường, nhiều năm ngoài cửa sổ đã chọn.
- Quy chế thi tốt nghiệp THPT, chính sách học bổng/học phí (chỉ mở rộng sau MVP).
- Dự đoán điểm chuẩn/đỗ trượt, xếp hạng trường, tư vấn chọn ngành.
- Dữ liệu cá nhân của thí sinh.

## 5. Bản quyền & lưu trữ

- Lưu tài liệu gốc trong `data/raw/` (không commit nếu bản quyền/điều khoản không cho).
- Ghi `source_url`, `fetched_at`, `content_hash` trong `eval/sources.csv`.
- Chỉ phát hành câu hỏi, nhãn, trích dẫn ngắn + URL khi chia sẻ benchmark.
