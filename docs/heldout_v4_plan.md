# Held-out v4: kế hoạch đánh giá (ghi trước khi chạy)

## 1. Câu hỏi nghiên cứu
Verifier v3 đã đóng băng có điểm strict cao hơn qwen2.5:7b trên 300 câu hỏi mới hay không?

## 2. Hệ được đánh giá
- Mã: tag `verifier-v3-frozen-2026-12-22` (`f83bf0c`).
- Truy xuất: BM25, top-5, lọc theo năm. Sinh: qwen2.5:3b và qwen2.5:7b, prompt v3.
- Trước khi chạy, ghi lại digest hai model (`ollama list`), phiên bản Ollama, tham số sinh và hash của `chunks.jsonl`.
- Không sửa luật, prompt, retriever hay corpus cho đến khi có kết quả.

## 3. Bộ dữ liệu (V001–V300)
| Loại | Số câu |
|---|---:|
| lookup | 73 |
| condition | 68 |
| numeric | 67 |
| negation | 35 |
| version | 27 |
| insufficient | 30 |
| **Tổng** | **300** |

- Năm (mục tiêu): 2025: 75, 2026: 210, 2027: 15.
- Câu `insufficient`: cùng chủ đề tuyển sinh nhưng 5 tài liệu không trả lời được. Người review tìm trong toàn bộ tài liệu của năm đó, không chỉ top-5.
- Người hoặc AI viết câu chỉ được xem tài liệu nguồn, không xem câu trả lời của model, mã verifier hay phân tích lỗi.
- Không trùng và không diễn đạt lại câu trong seed v2 hoặc held-out v3.

## 4. Review và đóng băng dữ liệu
- **AI review 300/300** trước khi tag.
- **Human review tối thiểu 125 câu (bắt buộc):** toàn bộ 30 câu insufficient, toàn bộ 35 câu negation, và ít nhất 60 câu ngẫu nhiên khác. 60 câu này lấy ngẫu nhiên từ **235 câu còn lại** (không phải từ cả 300), có seed cố định và lưu danh sách ID; phân tầng theo loại/năm nếu có thể. Nếu người review đủ sức làm cả 300, thay mức 125 bằng 300/300 trước khi tag.
- **Phân biệt AI review và human review:** assistant có thể làm AI review 300/300 nhưng không phải người kiểm tra, không được tính thay cho 125 câu human review.
- Mọi quote phải khớp đúng trang nguồn.
- Commit và tag bộ câu hỏi **trước** khi sinh câu trả lời.

## 5. Chỉ số
- **Chính:** strict correct (nội dung đúng và verdict đúng), v3 so với 7B, trên cả 300 câu.
- **Kiểm định:** McNemar chính xác hai phía, alpha = 0.05. Báo cáo số câu được sửa, số câu bị làm hỏng và chênh lệch điểm.
- **Phụ (mô tả):** answer correct, verdict match, citation precision, kết quả theo loại câu; riêng nhóm insufficient và nhóm trả lời được.
- JSON sai schema tính là sai.

## 6. Chấm điểm
- Gộp các bộ (câu hỏi, verdict, answer) trùng nhau, xáo trộn, ẩn tên hệ, chấm một lần.
- Người kiểm tra mọi cặp mà v3 và 7B khác điểm, cộng 30 thẻ ngẫu nhiên. Ghi lại mọi nhãn bị người sửa.

## 7. Quy tắc dừng
- Chạy một lần. Chỉ chạy lại câu lỗi do hạ tầng (crash, timeout), không chạy lại vì câu trả lời sai.
- Nếu phát hiện câu hỏi hoặc gold sai sau khi chạy: ghi lý do, áp dụng cho cả hai hệ, báo cáo kết quả cả trước và sau.
- Báo cáo kết quả dù có ý nghĩa thống kê hay không.

## 8. Giới hạn biết trước
- Vẫn một trường và 5 tài liệu cũ: chỉ kiểm tra trên câu hỏi mới.
- Ở nhóm insufficient, luật "cứu" câu 7B từ chối trả lời có thể chọn nhầm câu 3B, làm v3 bị giảm điểm.

---

## Sửa đổi

**Ngày sửa đổi:** 22/12/2026. Mục này thay thế các mục 1, 3, 4, 5, 7 và 8 của kế hoạch 300 câu phía trên; mục 2 (hệ được đánh giá) và mục 6 (chấm điểm) giữ nguyên. Nội dung cũ được giữ lại để truy vết.

### Lý do sửa đổi

Hai vòng kiểm kê dữ kiện chưa được câu nào hỏi cho thấy 5 tài liệu hiện tại không đủ dữ kiện không trùng để lập 300 câu đúng phân bố: trần trên chỉ có 18 câu negation so với 35 cần (2025: 8, 2026: 10; kế hoạch cần 9/26), và tài liệu 2027 chỉ có 4 fact chưa hỏi (đều lookup) so với 15 câu cần (thiếu 6 condition và 5 version). Đây là các trần trên trước khi dedupe và review. Kế hoạch 300 câu vì vậy được thay bằng kế hoạch 100 câu dưới đây. **Chưa chạy model nào cho bộ 100 câu này**; chưa có bộ câu hỏi nào được commit hay tag.

### 1. Câu hỏi nghiên cứu (thay thế)

Trên một bộ 100 câu mới (55 câu bảng, 15 câu phủ định, 30 câu thiếu dữ kiện), verifier v3 đã đóng băng cho kết quả **mô tả** thế nào so với qwen2.5:7b?

Đây là so sánh mô tả trên một bộ câu được chọn có chủ đích; **không kiểm định ý nghĩa thống kê, không p-value, không suy rộng** ra toàn bộ câu hỏi tuyển sinh HUST.

### 3. Bộ dữ liệu (W001–W100) (thay thế)

| Loại | 2025 | 2026 | 2027 | Tổng |
|---|---:|---:|---:|---:|
| insufficient | 7 | 22 | 1 | 30 |
| negation | 7 | 8 | 0 | 15 |
| table | 20 | 35 | 0 | 55 |
| **Tổng** | **34** | **65** | **1** | **100** |

- **table (55):** câu trả lời lấy từ một ô hoặc một hàng cụ thể của bảng trong tài liệu năm tương ứng; `gold_evidence` phải trích đúng hàng/cột bảng làm căn cứ. Không dùng câu hỏi đọc hiểu chung không gắn với bảng.
- **negation (15):** câu hỏi có/không có đáp án đúng là **Không**; `gold_label = contradicted`. Cả 15 câu đều có đáp án "Không".
- **insufficient (30):** câu cùng chủ đề tuyển sinh nhưng **không tài liệu nào của năm đó** trả lời được. Người review phải tìm trong toàn bộ tài liệu của năm, không chỉ top-5.
- Chỉ dùng 5 tài liệu HUST hiện có; không dùng `HUST-2026-CAPNHAT`.
- Không trùng và không diễn đạt lại câu trong seed v2 hoặc held-out v3.
- Không tái sử dụng 300 câu nháp v4 (bản 300 câu đã bị loại vì trùng lặp).
- Mọi quote phải khớp đúng trang nguồn.

### 4. Review và đóng băng dữ liệu (thay thế)

- **AI review 100/100** trước khi tag.
- **Human review 100/100:** toàn bộ 100 câu phải qua người kiểm tra. Ưu tiên làm 30 câu insufficient trước, rồi 15 câu negation, rồi 55 câu table.
- **Phân biệt AI review và human review:** assistant có thể làm AI review 100/100 nhưng không phải người kiểm tra, không được tính thay cho human review 100/100.
- **Điều kiện tiên quyết:** sau review phải còn đủ 100 câu không trùng đúng bảng phân bố. Nếu thiếu bất kỳ ô nào — đặc biệt 15 câu negation, vốn chỉ có 18 candidate chưa hỏi ở trần trên — **dừng và báo**, không tự đổi phân bố.
- Commit và tag bộ câu hỏi **trước** khi sinh bất kỳ câu trả lời nào.

### 5. Chỉ số (thay thế)

- **Chính:** strict correct (nội dung đúng và verdict đúng) cho cả 100 câu; báo cáo số đếm và tỷ lệ %.
- **Phụ:** answer correct, verdict match, citation precision; kết quả riêng cho table 55, negation 15, insufficient 30 và theo từng năm 2025/2026/2027.
- Báo cáo số câu v3 sửa được, số câu làm hỏng và chênh lệch điểm — chỉ là thống kê mô tả.
- **Không dùng McNemar, không p-value, không ngưỡng alpha, không tuyên bố ý nghĩa thống kê.** Không suy rộng từ 100 câu này ra toàn bộ không gian câu hỏi.
- JSON sai schema tính là sai.
- Nhóm `insufficient` phải báo cáo riêng; không sửa luật v3 vì kết quả nhóm này.

### 7. Quy tắc dừng (thay thế)

- Chạy một lần. Chỉ chạy lại câu lỗi do hạ tầng (crash, timeout), không chạy lại vì câu trả lời sai.
- Nếu phát hiện câu hỏi hoặc gold sai sau khi chạy: ghi lý do, áp dụng cho cả hai hệ, báo cáo cả trước và sau.
- Báo cáo kết quả dù thế nào.
- **Không kiểm định ý nghĩa thống kê.** Mẫu 100 câu không có đủ power để kết luận; mọi so sánh chỉ mang tính mô tả/chẩn đoán.

### 8. Giới hạn biết trước (thay thế)

- 100 câu, chọn có chủ đích (45 câu insufficient/negation + 55 câu table), không phải mẫu ngẫu nhiên đại diện; không suy rộng và không tuyên bố ý nghĩa thống kê.
- 2027 chỉ có 1 câu (insufficient); không có table hoặc negation 2027.
- **Cả 15 câu negation đều có đáp án "Không"** (đều là `contradicted`), nên bộ này chỉ kiểm tra một phía của câu hỏi có/không, không đo được khả năng nhận diện câu trả lời "Có".
- Nguồn negation chưa hỏi rất mỏng: trần trên 8 câu cho 2025 (kế hoạch dùng 7) và 10 câu cho 2026 (kế hoạch dùng 8); sau dedupe và review có thể không đủ 15.
- Nhóm insufficient phụ thuộc tìm kiếm toàn văn; chưa có inventory định lượng cho loại này.
- Vẫn một trường và 5 tài liệu HUST cũ.
- Ở nhóm insufficient, luật "cứu" câu 7B từ chối trả lời có thể chọn nhầm câu 3B, làm v3 bị giảm điểm.

### 9. Quy tắc văn phong (áp dụng cho cả answerable và insufficient)

Mỗi câu hỏi phải thuộc đúng một trong hai kiểu; không để kiểu văn phong trùng với nhãn:

- **Thí sinh:** ngôi thứ nhất (Em/Tôi), hỏi trực tiếp; **không** nêu tên tài liệu, tên quy chế hay mã văn bản; được nêu tên trường và năm tuyển sinh.
- **Trang trọng:** giọng trung tính, không ngôi thứ nhất; được dẫn tên tài liệu nguồn phù hợp (ví dụ “Theo Thông tin tuyển sinh đại học năm 2026 của Đại học Bách khoa Hà Nội, …?”), nhưng không dùng mã nội bộ kiểu `HUST-2026-TTTS`.

Phân bổ:

- **Insufficient 30:** đúng 15 câu thí sinh + 15 câu trang trọng; theo năm 2025: 4/3, 2026: 11/11, 2027: 1/0 (thí sinh/trang trọng).
- **Answerable 70 (55 table + 15 negation):** đúng 35 câu thí sinh + 35 câu trang trọng; phân bổ luân phiên có seed cố định trong từng ô loại × năm, lệch trong mỗi ô không quá 1 nếu tổng ô là số lẻ.
- Không lặp lại một câu mở đầu dài giống nhau cho nhiều câu; mỗi câu đi thẳng vào ý hỏi và có cách diễn đạt đa dạng trong cùng kiểu.
- Quy tắc văn phong chỉ đổi cách hỏi, không đổi ý định câu hỏi, `gold_answer`, `gold_label`, `gold_evidence` hay `notes`.
- **Báo cáo thêm kết quả theo từng văn phong (thí sinh / trang trọng), chỉ để mô tả.**
- **Nhật ký kiểu văn phong phải được commit cùng bộ câu hỏi** tại `eval/questions_holdout_v4_voice_map.jsonl` (ít nhất gồm `id`, `admission_year`, `question_type`, `voice`), để người khác kiểm tra được độ cân bằng; không thêm field `voice` vào JSONL câu hỏi.

### 10. Cách chấm các câu “sẽ thông báo sau”

- Các câu mà tài liệu của năm chỉ nói thông tin **sẽ được thông báo sau** hoặc không nêu giá trị (ví dụ W008, W016, W028 trong đợt insufficient) vẫn giữ `gold_label = insufficient` và `gold_evidence = []`.
- `answer_correct` **chỉ xét nội dung**: câu trả lời nói đúng rằng trường/tài liệu chưa công bố hoặc chưa nêu thông tin đó (diễn đạt tương đương, có thể dẫn “sẽ thông báo sau”) được chấm `answer_correct = correct`, **không phụ thuộc verdict**; câu bịa giá trị hoặc nói đã công bố trong khi tài liệu chưa nêu bị chấm sai nội dung.
- `verdict_match` được chấm **riêng**. `strict` chỉ đúng khi `answer_correct = correct` **và** verdict = `insufficient`.
- Quy tắc này áp dụng cho cả hai hệ được đánh giá và không thay đổi nhãn gold.

### 11. Phạm vi “không đủ dữ kiện”

Chỉ xét **5 tài liệu đã lập chỉ mục** (lọc theo đúng năm của câu hỏi):

- `HUST-2025-TTTS`
- `HUST-2026-TTTS`
- `HUST-2026-QC`
- `HUST-2026-XTTN`
- `HUST-2027-PLAN`

Không tính `HUST-2026-CAPNHAT` (bản scan chưa được lập chỉ mục), không dùng web, văn bản ngoài corpus hay kiến thức chung. Một câu được gọi là `insufficient` nếu không tài liệu nào trong phạm vi này trả lời được — kể cả khi đáp án có thể tồn tại ở nguồn ngoài.
