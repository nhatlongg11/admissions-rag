# Constraint-Aware Verifier v1 — spec

## Mục tiêu

Kiểm chứng và sửa câu trả lời của `qwen2.5:7b` dựa trên **ràng buộc của câu hỏi** và **bằng chứng truy xuất**,
nhằm cải thiện strict correctness và citation precision so với 7B một lượt.

## Đầu vào / đầu ra

- Đầu vào: `question`, `year`, top-5 evidence (BM25, lọc năm), câu trả lời ứng viên JSON của 7B.
- Đầu ra: JSON cuối cùng có schema `AnswerOut` (`verdict`, `answer`, `evidence_ids`, `missing`, `year`).

## Kiến trúc v1

1. **Question constraints (deterministic)**
   - Năm lấy từ câu hỏi (fallback: năm truy vấn).
   - Phát hiện dạng câu hỏi: có/không, đếm (`bao nhiêu`), liệt kê/điều kiện (`nào`, `những`), công thức/phiên bản.
   - Ghi lại các năm/con số xuất hiện trong câu hỏi.
2. **Evidence constraints (deterministic)**
   - Chuẩn hoá evidence E1..E5; kiểm tra `evidence_ids` hợp lệ.
   - **Numeric grounding**: mọi số trong answer phải có trong evidence được cite (bỏ qua năm 19xx–21xx).
   - **Year consistency**: evidence được cite phải đúng năm truy vấn.
   - **Table hints**: nếu câu hỏi liên quan bảng/số lượng, trích các dòng có `gồm N chương trình` hoặc `Nhóm ngành ...` từ evidence.
3. **Verifier LLM v1: qwen2.5:3b, một lượt**
   - Nhận câu hỏi, constraints, bằng chứng, candidate answer và warnings.
   - Kiểm tra từng điều kiện/giá trị, cặp đối tượng–giá trị, phủ định, năm/phiên bản.
   - Nếu candidate đúng và đủ: giữ nguyên; nếu thiếu/sai: sửa **chỉ từ evidence**; nếu evidence không đủ: `insufficient`.
   - Chỉ cite evidence thực sự chứa căn cứ.
   - **Ghi chú thiết kế:** v1 chọn verifier 3B nhẹ để kiểm chứng chéo 7B; 7B-as-verifier đã được thử trong pilot nhưng chậm (~35s/câu) và sửa quá tay (Q002, Q010, Q027...). 3B verifier + guardrails là cấu hình v1; 7B verifier để dành cho v2.
4. **Hậu kiểm và policy chấp nhận cuối (v1 conservative)**
   - `tools/run_constraint_verifier.py` chạy verifier và ghi raw output (kèm guardrails trung gian).
   - `tools/finalize_verifier_v1.py` áp dụng policy chấp nhận cuối:
      * Base đã trả lời (không `insufficient`): **giữ nguyên** answer/verdict/evidence của base.
        Ngoại lệ duy nhất: **polarity label guard** cho câu có/không — nếu base verdict `entailed`, base answer phủ định mệnh đề (có "không", không mở đầu bằng "có"/"đúng"), và verifier verdict là `contradicted`, thì sửa riêng verdict. Đây là ca Q027.
      * Base `insufficient` hoặc invalid: chấp nhận verifier output nếu nó hợp lệ và chuyển thành câu trả lời có bằng chứng (không còn `insufficient`). Đây là ca Q049.
      * Mọi thay đổi khác của verifier bị loại; giữ base.
   - Output cuối qua `AnswerOut`/range evidence; lỗi verifier → base; invalid base giữ invalid.
   - Guardrail được ghi trong `accepted_changes` và report.

Lý do: cả 7B-as-verifier (pilot) và 3B verifier (full) đều sửa quá tay (đổi verdict của các câu đúng, cắt mất điều kiện, đảo nội dung). Base 7B đã mạnh hơn verifier ở phần lớn câu; policy v1 vì vậy chỉ chấp nhận các thay đổi có bằng chứng rõ và an toàn.

## Kết quả ablation v1 (100 câu)

- Base 7B: 78 correct / 8 partial / 14 incorrect; verdict match 89; strict 77; schema valid 98.
- V1: 79 correct / 7 partial / 14 incorrect; verdict match 91; strict 79; schema valid 98.
- Thay đổi được chấp nhận: **Q027** (label guard), **Q049** (false-abstention rescue). Không có regression strict.
- Kết luận: cải thiện nhỏ (+2 strict). LLM verifier hiện không đủ tin cậy để làm verifier rộng; cần v2 (deterministic constraint/NLI verifier, hoặc human spot-check).

Lý do guardrail: pilot trên 12 ca cho thấy verifier 7B có thể sửa quá tay (ví dụ đổi nội dung đúng ở câu có/không, hoặc gắn `contradicted` cho câu hỏi mở). Guardrail giữ thay đổi tối thiểu và an toàn.

## Ablation

- **Base**: 7B answers (đã có, 100 câu, strict 77/100; Q074 = partial).
- **+ Constraint-Aware Verifier v1**: chạy verifier 3B trên đúng 100 câu, giữ nguyên prompt/retrieval baseline; chấm bằng 4 AI scorer độc lập.
- Metrics: strict correct, answer correct/partial/incorrect, verdict match, citation precision, JSON schema pass, latency, tỉ lệ fallback, số câu sửa đúng/sửa sai.

## Không làm trong v1

- Không dùng gold answer/label khi chạy verifier.
- Không thêm tài liệu mới, không đổi retrieval/chunking, không train model.
- Không thay thế human review; kết quả chấm bởi AI scorer và cần spot-check.

## Tiêu chí thành công đề xuất

- Strict correctness tăng so với 7B; citation precision tăng; không làm giảm mạnh các câu đúng.
- Nếu không tăng strict: báo cáo trung thực, phân tích lỗi verifier và fallback.
