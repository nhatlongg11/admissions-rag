# Đề cương 1 trang (bản nháp)

**Tên dự án:** Constraint-Aware RAG for Vietnamese University Admission Rules: A Versioned Benchmark and Verification Pipeline


**Dữ liệu dự kiến:** Đại học Bách khoa Hà Nội (HUST) · năm tuyển sinh 2025–2027 (2027 là phương án dự kiến) · 5 tài liệu được index trong v0 (2 PDF HUST có ngày/ký hiệu trống — cần xác minh bản ký)

**Trạng thái:** bản nháp — **chưa có kết quả nghiên cứu cuối**, các mục kết quả chỉ điền sau khi đo thật. Cập nhật 21/12/2026: đã có corpus HUST 306 chunks, 100 câu seed v2, BM25 retrieval baseline (chi tiết: `docs/status_v0.md`).

## 1. Vấn đề

Quy định tuyển sinh đại học được phát biểu bằng tiếng Việt tự nhiên, chứa nhiều ràng buộc logic
(phủ định, điều kiện, ngoại lệ, ngưỡng số, tham chiếu chéo) và thay đổi theo năm. RAG hiện nay
thường thất bại khi phải kết hợp nhiều điều khoản, phân biệt “được” và “không được”, hoặc trả lời
đúng theo một năm tuyển sinh cụ thể. Thí sinh và phụ huynh cần câu trả lời có dẫn chứng hơn là
một câu trả lời trôi chảy nhưng không kiểm chứng được.

## 2. Câu hỏi nghiên cứu

- **RQ1 — Khoảng trống:** RAG tiêu chuẩn sai bao nhiêu trên câu hỏi cần phủ định, điều kiện, ngoại lệ
  hoặc thay đổi theo năm, so với câu tra cứu đơn giản?
- **RQ2 — Phương pháp:** việc thêm clause-aware chunking, trích xuất ràng buộc có schema,
  kiểm chứng NLI/rule và lọc theo năm/văn bản có cải thiện độ chính xác, độ bao phủ điều kiện/ngoại lệ
  và abstention đúng không?
- **RQ3 — Đóng góp thành phần:** thành phần nào đóng góp nhiều nhất theo ablation, và kết quả thay đổi
  thế nào theo loại câu hỏi, loại tài liệu và kích thước model?

**Giả thuyết làm việc (cần kiểm chứng):** RAG tiêu chuẩn tụt mạnh ở câu hỏi phủ định/điều kiện/phiên bản;
verifier + lọc năm cải thiện chủ yếu ở nhóm câu hỏi khó; version filter và constraint extraction là hai
thành phần đóng góp lớn nhất.

## 3. Phạm vi & dữ liệu

- Một trường đại học, 2–3 năm tuyển sinh liên tiếp, khoảng 10–15 tài liệu chính.
- Nguồn: quy chế/thông tư của Bộ GD&ĐT + văn bản sửa đổi/hướng dẫn; đề án tuyển sinh chính thức của trường;
  thông báo liên quan. Mọi tài liệu lưu snapshot kèm `source_url`, `fetched_at`, `content_hash`.
- Không làm: dự đoán đỗ/trượt, tư vấn chọn trường, dữ liệu cá nhân, mọi trường/mọi năm.

## 4. Baselines

- B0: direct LLM, không retrieval.
- B1: BM25 RAG.
- B2: dense embedding RAG.
- B3: hybrid (BM25 + dense) + rerank.
- Hệ thống đề xuất: B3 + constraint extraction + NLI/rule verification + lọc năm + abstention.

## 5. Phương pháp dự kiến

1. Chuẩn hóa văn bản, chunk theo mệnh đề (giữ điều kiện/ngoại lệ và tham chiếu chéo).
2. Trích xuất `Constraint` có schema, kèm `evidence_quote` và `source_span`.
3. Hybrid retrieval, lọc metadata năm/trường/loại văn bản; retrieve cả bằng chứng ủng hộ và phản bác.
4. Verifier: NLI kiểm tra H và ¬H; rule engine cho điều kiện/số liệu/thứ bậc văn bản.
5. Kết luận `entailed` / `contradicted` / `insufficient` + citation; hỏi lại khi thiếu dữ kiện.

## 6. Metrics & thiết kế đánh giá

- Retrieval: recall@5, MRR, nDCG; đặc biệt recall đoạn chứa ngoại lệ/điều kiện.
- Extraction: precision/recall/F1 theo trường; độ khớp `source_span`.
- Reasoning: verdict accuracy, contradiction F1, version accuracy, counterfactual flip accuracy.
- Answer: correctness, citation precision, abstention precision/recall.
- Benchmark: 200–400 câu, chia dev/test, có temporal split; gán nhãn kép một phần; báo cáo theo nhóm câu hỏi.

## 7. Đóng góp kỳ vọng

- Benchmark tiếng Việt cho QA quy chế tuyển sinh có ràng buộc/phiên bản.
- Pipeline kiểm chứng và bằng chứng thực nghiệm (baselines, ablation, phân tích lỗi).
- Bộ bàn giao tái lập: repo, eval harness, data card, demo, báo cáo tiếng Anh.

## 8. Rủi ro & giảm thiểu

- Nguồn tài liệu thiếu/khó tìm → chọn trường có nhiều bản công khai; giới hạn 2–3 năm.
- Nhãn chủ quan → guideline rõ, gán nhãn kép 50–100 câu, ghi nhận bất đồng.
- Model local yếu → thử thêm API; báo cáo cả hai.
- Scope creep → chỉ một trường, 2–3 năm, một nhóm câu hỏi; các phần khác ghi vào “future work”.

## 9. Timeline đến tháng 06/2027

- **Tuần 1 (12/2026):** chốt trường/năm; hoàn thiện đề cương; 20 câu seed; dựng repo.
- **Tuần 2–5 (01/2027):** 3 baseline + 100 câu eval v1 + error taxonomy.
- **Tuần 6–9 (02/2027):** benchmark 200+ câu + annotation + extractor/verifier v0.
- **Tuần 10–13 (03/2027):** pipeline đủ + ablation + bảng kết quả.
- **Tuần 14–16 (04/2027):** final eval, human eval nhỏ, release repo/demo.
- **Tuần 17–20 (05–06/2027):** báo cáo tiếng Anh 6–8 trang, 1-page summary, gói ứng tuyển lab.

## 10. Đạo đức & dữ liệu

Không thu thập dữ liệu cá nhân; không đưa kết luận đỗ/trượt; không phát hành lại toàn văn tài liệu;
mọi câu trả lời kèm nguồn và năm áp dụng; nêu rõ giới hạn của công cụ.
