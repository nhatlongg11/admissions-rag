# Annotation Guideline v0

> Chưa phải bản cuối. Cập nhật khi phát sinh quy tắc mới; ghi changelog ở cuối file.

## 1. Định nghĩa nhãn kết luận

- **entailed:** văn bản nguồn đủ căn cứ để khẳng định câu trả lời (trong phạm vi năm/trường đã nêu).
- **contradicted:** văn bản nguồn đủ căn cứ phủ định câu trả lời.
- **insufficient:** thiếu văn bản, thiếu dữ kiện, hoặc có xung đột chưa giải quyết được bằng thứ bậc.

Quy ước cho câu hỏi dạng có/không: `entailed` nếu câu trả lời đúng là **có**; `contradicted` nếu câu trả lời đúng là **không**;
`insufficient` nếu không đủ dữ kiện. Với câu hỏi mở: `entailed` nếu bằng chứng trả lời trực tiếp; `insufficient` nếu không.
Bộ 100 câu seed hiện tại là v2 do một người viết; đã được 4 AI reviewer độc lập rà soát (xem `eval/review_seed_v2.md`) nhưng vẫn cần người thứ hai kiểm tra trước khi dùng làm benchmark chính thức. Có thể tick trực tiếp trên `eval/review_pack_seed_v2.html` (mở bằng trình duyệt, tự lưu đánh dấu, xuất JSON kết quả).

Cảnh báo nguồn 2026: `HUST-2026-CAPNHAT` (QĐ 6888/QĐ-ĐHBK, 25/06/2026) là PDF scan không có text layer nên chưa được index; cần kiểm tra bản cập nhật/PDF ký chính thức trước khi chốt các câu 2026 về phí, điều kiện và công thức.

## 2. Evidence

- Trích `evidence_quote` nguyên văn, tối thiểu câu chứa điều kiện/ngoại lệ liên quan.
- Ghi rõ `doc_id`, năm, Điều/Khoản/Điểm (nếu có); `source_span` là vị trí ký tự trong văn bản đã chuẩn hóa.
- Không tóm tắt thay câu chữ gốc trong `evidence_quote`.
- Với câu hỏi phủ định/ngoại lệ, phải trích cả câu khẳng định gốc nếu cần để hiểu ngữ cảnh.

## 3. Năm / phiên bản / thứ bậc

- Mỗi câu hỏi phải nêu rõ năm tuyển sinh; không trộn văn bản giữa các năm.
- Nêu rõ văn bản nào đang được dùng: quy chế/thông tư của Bộ hay đề án của trường.
- Nếu văn bản cấp trên và cấp dưới mâu thuẫn: ghi nhận xung đột; xử lý theo thứ bậc; nếu không giải quyết được → `insufficient` và dẫn cả hai.
- Nếu văn bản được sửa đổi: ghi giá trị trước/sau và nguồn sửa đổi.

## 4. Viết câu hỏi

- Câu hỏi phải trả lời được từ tài liệu trong corpus (trừ câu `insufficient` có chủ đích).
- Mỗi câu gắn `question_type`: lookup / condition / negation / exception / version / numeric / false_premise / missing_info / conflict.
- Không dùng câu hỏi mơ hồ kiểu “quy định thế nào?” nếu không có phạm vi.
- Với cặp đối chứng: đổi đúng một yếu tố, ghi `counterfactual_group` chung.

## 5. Quy trình & chất lượng

- Gán nhãn độc lập tối thiểu 50 câu (nếu có thể); ghi bất đồng và người phân xử.
- 10% mẫu được kiểm tra lại; tính Cohen's kappa khi có hai người gán.
- Không dùng LLM làm nhãn vàng duy nhất; LLM chỉ hỗ trợ soạn nháp và bạn phải kiểm tra từng nhãn/trích dẫn.
- Không chỉnh sửa test set sau khi xem kết quả final; mọi thay đổi ghi changelog.

## Changelog

- 2026-12-20: bản v0, tạo cùng repo.
