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
