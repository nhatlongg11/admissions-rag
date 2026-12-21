# Phạm vi dữ liệu — v0 (đã chốt)

## 1. Quyết định phạm vi

- **Trường:** Đại học Bách khoa Hà Nội (HUST), mã cơ sở đào tạo BKA.
- **Năm tuyển sinh:** 2025, 2026, 2027 (2027 là phương án **dự kiến**, chưa phải quyết định cuối).
- **Tài liệu tải về:** 6 PDF chính thức; **5 tài liệu được index trong v0**.
- **Quy mô v0:** 306 chunks; 100 câu hỏi seed v2 (99 câu có gold evidence + 1 câu `insufficient`).
- **Ngày chốt:** 20/12/2026.

## 2. Danh mục tài liệu

| doc_id | Tài liệu | Năm | Trang | Trạng thái index | Ghi chú |
|---|---|---|---|---|---|
| HUST-2025-TTTS | Thông tin tuyển sinh đại học năm 2025 (QĐ 5919/QĐ-ĐHBK ngày 10/6/2025) | 2025 | 76 | Có | Bản PDF có text layer |
| HUST-2026-TTTS | Thông tin tuyển sinh đại học năm 2026 | 2026 | 51 | Có | PDF có trường ngày/ký hiệu trống; trang nguồn cập nhật 03/06/2026 — cần xác minh bản ký |
| HUST-2026-QC | Quy chế tuyển sinh đại học năm 2026 (QĐ 4740/QĐ-ĐHBK) | 2026 | 19 | Có | PDF có trường ngày/ký hiệu trống; trang nguồn cập nhật 06/05/2026 |
| HUST-2026-XTTN | Quy định phương thức Xét tuyển tài năng 2026 (QĐ 3030/QĐ-ĐHBK ngày 17/3/2026) | 2026 | 12 | Có | Bản PDF có text layer |
| HUST-2026-CAPNHAT | Quyết định 6888/QĐ-ĐHBK cập nhật thông tin tuyển sinh 2026 | 2026 | 9 | **Không** | PDF scan, không có lớp text; bỏ khỏi index v0 đến khi OCR |
| HUST-2027-PLAN | Phương án tuyển sinh đại học chính quy dự kiến năm 2027 | 2027 | 4 | Có | Ngày 01/12/2026; là phương án dự kiến, chưa phải quyết định cuối |

URL gốc của từng tài liệu nằm trong `data/sources_manifest.json` và `eval/sources.csv`.

## 3. Nguồn chính thức đã dùng

- Bộ GD&ĐT — Văn bản QPPL: https://moet.gov.vn/van-ban/van-ban-quy-pham-phap-luat
- Trang tuyển sinh HUST: https://hust.edu.vn/vi/tuyen-sinh/dai-hoc/
- CSDL quốc gia về văn bản pháp luật: https://vbpl.vn/

## 4. Còn thiếu so với phạm vi đầy đủ (làm tiếp)

- Bổ sung văn bản của Bộ GD&ĐT (ví dụ Thông tư 08/2022/TT-BGDĐT, Thông tư 06/2025/TT-BGDĐT,
  Thông tư 06/2026/TT-BGDĐT — đều được nhắc trong các văn bản HUST; cần kiểm tra hiệu lực
  và tải bản chính thức).
- Lấy bản ký có ngày/ký hiệu của HUST-2026-TTTS và HUST-2026-QC nếu có.
- OCR HUST-2026-CAPNHAT (nếu nội dung thực sự cần cho câu hỏi).
- Mở rộng benchmark lên 100+ câu, gán nhãn kép và kiểm tra chéo.
