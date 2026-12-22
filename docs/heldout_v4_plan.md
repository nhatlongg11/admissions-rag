# Held-out v4: kế hoạch đánh giá 100 câu (ghi trước khi chạy)

> Cập nhật 22/12/2026. Kế hoạch 300 câu V001–V300 trước đây đã bị thay thế bởi kế hoạch 100 câu W001–W100; lịch sử ở Git. Tại thời điểm cập nhật, chưa chạy model nào cho bộ 100 câu này.

## Lý do thay đổi 300 → 100

Hai vòng kiểm kê dữ kiện chưa được câu nào hỏi (2.530 candidate fact: 2.413 từ 87 trang chưa được cite + toàn bộ 4 trang 2027, cộng 117 candidate targeted trên 72 trang đã cite) cho thấy 5 tài liệu hiện tại không đủ dữ kiện không trùng để lập 300 câu đúng phân bố. Đây là các trần trên trước khi dedupe và review:

- Kế hoạch 300 câu cần: lookup 73, condition 68, numeric 67, negation 35, version 27, insufficient 30; theo năm 2025/2026/2027 là 75/210/15.
- Inventory chỉ có 18 candidate negation so với 35 cần (thiếu 1 ở 2025, 16 ở 2026).
- 2027 chỉ có 4 fact chưa hỏi, đều là lookup, so với 15 câu cần: thiếu 6 condition và 5 version.
- Kiểm trùng bản nháp 300 câu: 266/300 ID bị gắn cờ trùng ít nhất một lần, 187/300 trùng với seed v2/held-out v3, 884 liên kết trùng v4–v4, 60 nhóm trùng nội bộ liên quan 244 ID; còn khoảng 51 đại diện candidate-unique.

Vì vậy kế hoạch 300 câu được thay bằng kế hoạch 100 câu dưới đây.

## 1. Câu hỏi nghiên cứu

Bộ 100 câu mới (55 câu bảng, 15 câu phủ định, 30 câu thiếu dữ kiện) dùng để **đánh giá chẩn đoán** hành vi của verifier v3 đã đóng băng so với qwen2.5:7b: trên từng nhóm và từng năm, hai hệ trả lời đúng/sai, phủ định hay bỏ qua như thế nào; v3 sửa được câu nào, làm hỏng câu nào; chất lượng citation ra sao?

Đây **không phải kiểm định ưu thế của v3** hay bất kỳ giả thuyết nào. Chỉ báo cáo mô tả; **không kiểm định ý nghĩa thống kê, không p-value, không suy rộng**. Với **N = 100** câu được chọn có chủ đích (2027 chỉ có 1 câu; 15 negation; 30 insufficient), **power rất thấp**, đặc biệt ở các ô nhỏ; kết quả không dùng để khẳng định hay phủ nhận ưu thế.

## 2. Hệ được đánh giá

- Mã: tag `verifier-v3-frozen-2026-12-22` (`f83bf0c`).
- Truy xuất: BM25, top-5, lọc theo năm. Sinh: qwen2.5:3b và qwen2.5:7b, prompt v3.
- Trước khi chạy, ghi lại digest hai model (`ollama list`), phiên bản Ollama, tham số sinh và hash của `chunks.jsonl`.
- Không sửa luật, prompt, retriever hay corpus cho đến khi có kết quả.

## 3. Bộ dữ liệu (W001–W100)

| Loại | 2025 | 2026 | 2027 | Tổng |
|---|---:|---:|---:|---:|
| insufficient | 7 | 22 | 1 | 30 |
| negation | 7 | 8 | 0 | 15 |
| table | 25 | 30 | 0 | 55 |
| **Tổng** | **39** | **60** | **1** | **100** |

- **table (55):** câu trả lời lấy từ một ô hoặc một hàng cụ thể của bảng trong tài liệu năm tương ứng; `gold_evidence` phải trích đúng hàng/cột bảng làm căn cứ. Không dùng câu hỏi đọc hiểu chung không gắn với bảng.
- **Giới hạn table:** tối đa **3 câu/block**, tối đa **1 câu/hàng dữ liệu**, và **ít nhất 20 block** khác nhau. Một block là một bảng có caption (gộp các phần tiếp trang), hoặc một khối bảng lịch sử theo tiêu đề mục và dải trang liên tục. Nếu không đủ nguồn đáp ứng giới hạn, dừng và báo; không hạ chuẩn.
- **negation (15):** câu hỏi có/không có đáp án đúng là **Không**; `gold_label = contradicted`. Cả 15 câu đều có đáp án "Không". Được phép dựng negation từ **bất kỳ dữ kiện chưa dùng nào** bằng tiền đề sai; không cần candidate negation tự nhiên.
- **insufficient (30):** câu cùng chủ đề tuyển sinh nhưng **không tài liệu nào của năm đó** trả lời được. Người review phải tìm trong toàn bộ tài liệu của năm, không chỉ top-5.
- **Chỉ tiêu 2027 (đã duyệt):** giữ đúng 1 câu `insufficient` (W025); 0 table, 0 negation. Lý do: toàn bộ 4 trang kế hoạch 2027 chỉ còn 4 fact chưa hỏi, đều là lookup và không phải dữ kiện bảng; trang 3 chỉ có tiêu đề bảng, không có dữ liệu bảng.
- Chỉ dùng 5 tài liệu HUST hiện có; không dùng `HUST-2026-CAPNHAT`.
- Không trùng và không diễn đạt lại câu trong seed v2 hoặc held-out v3.
- Không tái sử dụng 300 câu nháp v4 (bản 300 câu đã bị loại vì trùng lặp).
- Người hoặc AI viết câu chỉ được xem tài liệu nguồn, không xem câu trả lời của model, mã verifier hay phân tích lỗi.
- Mọi quote phải khớp đúng trang nguồn.

## 4. Review và đóng băng dữ liệu

- **AI review 100/100** trước khi tag.
- **Human review 100/100:** toàn bộ 100 câu phải qua người kiểm tra. Ưu tiên làm 30 câu insufficient trước, rồi 15 câu negation, rồi 55 câu table.
- **Phân biệt AI review và human review:** assistant có thể làm AI review 100/100 nhưng không phải người kiểm tra, không được tính thay cho human review 100/100.
- **Điều kiện tiên quyết:** sau review phải còn đủ 100 câu không trùng đúng bảng phân bố. Nếu thiếu bất kỳ ô nào — kể cả negation dựng từ tiền đề sai — **dừng và báo**, không tự đổi phân bố.
- **Negation được dựng từ fact chưa dùng:** có thể lấy bất kỳ dữ kiện chưa dùng nào làm tiền đề sai; không phụ thuộc vào số candidate negation tự nhiên. Reviewer vẫn phải kiểm tiền đề thực sự sai, `gold_label = contradicted` và `gold_answer = "Không"`.
- Mọi quote phải khớp đúng trang nguồn.
- Commit và tag bộ câu hỏi **trước** khi sinh bất kỳ câu trả lời nào.

## 5. Chỉ số

- **Chính:** strict correct (nội dung đúng và verdict đúng) cho cả 100 câu; báo cáo số đếm và tỷ lệ %.
- **Phụ:** answer correct, verdict match, citation precision; kết quả riêng cho table 55, negation 15, insufficient 30 và theo từng năm 2025/2026/2027.
- Báo cáo số câu v3 sửa được, số câu làm hỏng và chênh lệch điểm — chỉ là thống kê mô tả.
- **Không kiểm định ý nghĩa thống kê, không suy rộng; không tuyên bố ý nghĩa thống kê.** Mẫu 100 câu được chọn có chủ đích, power rất thấp, đặc biệt ở các ô nhỏ; chỉ báo cáo mô tả.
- JSON sai schema tính là sai.
- Nhóm `insufficient` phải báo cáo riêng; không sửa luật v3 vì kết quả nhóm này.

## 6. Chấm điểm

- Gộp các bộ (câu hỏi, verdict, answer) trùng nhau, xáo trộn, ẩn tên hệ, chấm một lần.
- Người kiểm tra mọi cặp mà v3 và 7B khác điểm, cộng 30 thẻ ngẫu nhiên. Ghi lại mọi nhãn bị người sửa.

## 7. Quy tắc dừng

- Chạy một lần. Chỉ chạy lại câu lỗi do hạ tầng (crash, timeout), không chạy lại vì câu trả lời sai.
- Nếu phát hiện câu hỏi hoặc gold sai sau khi chạy: ghi lý do, áp dụng cho cả hai hệ, báo cáo kết quả cả trước và sau.
- Báo cáo kết quả dù thế nào.
- **Không kiểm định ý nghĩa thống kê.** Mẫu 100 câu không có đủ power để kết luận; mọi so sánh chỉ mang tính mô tả/chẩn đoán.

## 8. Giới hạn biết trước

- 100 câu được chọn có chủ đích (55 table, 15 negation, 30 insufficient), không phải mẫu ngẫu nhiên đại diện; không suy rộng và không tuyên bố ý nghĩa thống kê.
- **Power rất thấp:** N = 100 chọn có chủ đích, không thiết kế để kiểm định; không thể kết luận v3 ưu thế hơn hay tương đương 7B, đặc biệt ở các ô nhỏ (2027: n = 1; negation: n = 15).
- 2027 chỉ có 1 câu (insufficient); không có table hoặc negation 2027.
- **Cả 15 câu negation đều có đáp án "Không"** (đều là `contradicted`), nên bộ này chỉ kiểm tra một phía của câu hỏi có/không, không đo được khả năng nhận diện câu trả lời "Có".
- **Negation được dựng từ bất kỳ dữ kiện chưa dùng nào bằng tiền đề sai**, nên trần negation tự nhiên 8 câu cho 2025 và 10 câu cho 2026 không còn là giới hạn. Giới hạn thực tế là đủ fact chưa dùng và review; cả 15 câu vẫn có `gold_label = contradicted` và đáp án "Không".
- Nhóm insufficient phụ thuộc tìm kiếm toàn văn; chưa có inventory định lượng cho loại này.
- Vẫn một trường và 5 tài liệu HUST cũ.
- Ở nhóm insufficient, luật "cứu" câu 7B từ chối trả lời có thể chọn nhầm câu 3B, làm v3 bị giảm điểm.

## 9. Quy tắc văn phong (áp dụng cho cả answerable và insufficient)

Mỗi câu hỏi phải thuộc đúng một trong hai kiểu; không để kiểu văn phong trùng với nhãn:

- **Thí sinh:** ngôi thứ nhất (Em/Tôi), hỏi trực tiếp; **không** nêu tên tài liệu, tên quy chế hay mã văn bản; được nêu tên trường và năm tuyển sinh.
- **Trang trọng:** giọng trung tính, không ngôi thứ nhất; được dẫn tên tài liệu nguồn phù hợp (ví dụ “Theo Thông tin tuyển sinh đại học năm 2026 của Đại học Bách khoa Hà Nội, …?”), nhưng không dùng mã nội bộ kiểu `HUST-2026-TTTS`.

Phân bổ:

- **Insufficient 30:** đúng 15 câu thí sinh + 15 câu trang trọng; theo năm 2025: 4/3, 2026: 11/11, 2027: 0/1 (thí sinh/trang trọng).
- **Answerable 70 (55 table + 15 negation):** đúng 35 câu thí sinh + 35 câu trang trọng; theo năm 2025: 16/16, 2026: 19/19 (thí sinh/trang trọng); phân bổ luân phiên có seed cố định trong từng ô loại × năm, lệch trong mỗi ô không quá 1 nếu tổng ô là số lẻ.
- **Tổng cả bộ 100 theo năm:** 2025: 20/19, 2026: 30/30, 2027: 0/1; toàn bộ 50/50 (thí sinh/trang trọng).
- Không lặp lại một câu mở đầu dài giống nhau cho nhiều câu; mỗi câu đi thẳng vào ý hỏi và có cách diễn đạt đa dạng trong cùng kiểu.
- Quy tắc văn phong chỉ đổi cách hỏi, không đổi ý định câu hỏi, `gold_answer`, `gold_label`, `gold_evidence` hay `notes`.
- **Báo cáo thêm kết quả theo từng văn phong (thí sinh / trang trọng), chỉ để mô tả.**
- **Nhật ký kiểu văn phong phải được commit cùng bộ câu hỏi** tại `eval/questions_holdout_v4_voice_map.jsonl` (ít nhất gồm `id`, `admission_year`, `question_type`, `voice`), để người khác kiểm tra được độ cân bằng; không thêm field `voice` vào JSONL câu hỏi.

## 10. Cách chấm các câu “sẽ thông báo sau”

- Các câu mà tài liệu của năm chỉ nói thông tin **sẽ được thông báo sau** hoặc không nêu giá trị (ví dụ W008, W016, W028 trong đợt insufficient) vẫn giữ `gold_label = insufficient` và `gold_evidence = []`.
- `answer_correct` **chỉ xét nội dung**: câu trả lời nói đúng rằng trường/tài liệu chưa công bố hoặc chưa nêu thông tin đó (diễn đạt tương đương, có thể dẫn “sẽ thông báo sau”) được chấm `answer_correct = correct`, **không phụ thuộc verdict**; câu bịa giá trị hoặc nói đã công bố trong khi tài liệu chưa nêu bị chấm sai nội dung.
- `verdict_match` được chấm **riêng**. `strict` chỉ đúng khi `answer_correct = correct` **và** verdict = `insufficient`.
- Quy tắc này áp dụng cho cả hai hệ được đánh giá và không thay đổi nhãn gold.

## 11. Phạm vi “không đủ dữ kiện”

Chỉ xét **5 tài liệu đã lập chỉ mục** (lọc theo đúng năm của câu hỏi):

- `HUST-2025-TTTS`
- `HUST-2026-TTTS`
- `HUST-2026-QC`
- `HUST-2026-XTTN`
- `HUST-2027-PLAN`

Không tính `HUST-2026-CAPNHAT` (bản scan chưa được lập chỉ mục), không dùng web, văn bản ngoài corpus hay kiến thức chung. Một câu được gọi là `insufficient` nếu không tài liệu nào trong phạm vi này trả lời được — kể cả khi đáp án có thể tồn tại ở nguồn ngoài.

## 12. Quy tắc khác năm

1. `admission_year` là năm của tài liệu nguồn được dùng; mọi `gold_evidence` của câu trả lời được phải thuộc tài liệu của năm đó. `insufficient` chỉ xét tài liệu cùng năm.
2. **Khác giá trị là khác dữ kiện.** Hai câu cùng dạng/quy tắc nhưng ở hai năm khác nhau có **giá trị đáp án khác nhau** là hai dữ kiện khác nhau — không coi là trùng và không loại chỉ vì cùng mẫu câu.
3. **Số liệu in lại chỉ hỏi một lần.** Cùng một số liệu (cùng đại lượng, cùng đối tượng, cùng năm dữ liệu, cùng giá trị) được in lại trong nhiều tài liệu/năm thì chỉ được tạo **một** câu; chọn một tài liệu nguồn duy nhất và ghi rõ trong notes. Không tạo câu thứ hai ở tài liệu khác.
4. **Bảng lịch sử:** được phép hỏi giá trị năm cũ được in trong tài liệu năm X nếu câu nêu rõ **năm dữ liệu** và năm tài liệu (ví dụ “điểm trúng tuyển năm 2024 in trong Thông tin tuyển sinh 2025”); `admission_year = X` (năm tài liệu), `gold_evidence` trích đúng bảng năm X. Quy tắc in lại ở mục 3 vẫn áp dụng.
5. Hai câu `insufficient` cùng một dữ kiện thiếu (cùng đại lượng, cùng đối tượng, không có giá trị khác nhau) vẫn tính là trùng; “khác giá trị” chỉ áp dụng khi có giá trị cụ thể khác nhau.
6. **Chưa đưa câu so sánh xuyên năm** (ví dụ “so với 2025, 2026…”) vào 100 câu này; nếu muốn thêm phải là amendment riêng.
