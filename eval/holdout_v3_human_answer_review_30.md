# Human answer-scoring spot-check — held-out v3 (30 thẻ)

- Người chấm: user (export từ HTML blind pack)
- Export: 2026-12-22T01:14:54.414Z
- File gốc: `eval/human_answer_review_holdout_v3_spotcheck30.json`
- Key: `eval/answer_scoring_spotcheck_30_key.jsonl` (đã dùng để so khớp sau khi chấm)
- Kết quả so khớp: `eval/results/answer_scoring_spotcheck30_agreement.json`

## Kết quả

- **30/30 thẻ đồng thuận hoàn toàn** giữa người chấm và AI scorer.
- Nhãn của cả hai: **13 correct / 6 partial / 11 incorrect**.
- Theo model:
  - qwen2.5:7b: 8 thẻ — 8/8 đồng thuận (1 correct / 2 partial / 5 incorrect).
  - verifier v3: 22 thẻ — 22/22 đồng thuận (12 correct / 4 partial / 6 incorrect).
- Không có bất đồng cần adjudicate; không đổi nhãn AI hay điểm ablation.

## Phạm vi mẫu (quan trọng)

Đây là mẫu **risk-focused, không random**:
- Tất cả 10 câu v3 thay đổi so với 7B: 8 cặp answer 7B/v3 + 2 câu chỉ đổi verdict = 18 thẻ.
- Tất cả 4 câu v3 partial = 4 thẻ.
- 8 câu random từ phần còn lại = 8 thẻ.

Vì vậy 30/30 đồng thuận xác nhận tốt các nhãn ở vùng thay đổi/partial/ranh giới, **không phải ước lượng sai số toàn bộ 100 câu**. Đây là human validation bổ sung; chưa thay thế human evaluation toàn bộ.

## Ghi chú nổi bật của người chấm

- H093 — bản 7B: partial vì thiếu "cuối" năm 3, tự mâu thuẫn và trả lời bằng tiếng Anh (khớp AI partial); v3: correct.
- H090 — bản 7B: incorrect (nói không đủ dù evidence có 68 triệu); v3: correct.
- H063 — bản 7B: partial (đúng 5 tỷ nhưng thiếu mức tối đa 30 triệu); v3: correct.
- H078 — v3: incorrect (chép đoạn bảng, không nêu yêu thầu 25% và 20%).
- H047 — v3: partial (có 20 điểm, thiếu cách tính).
- H052 — v3: partial (đủ 3 mô hình, thiếu văn bằng).
- H092 — v3: incorrect (11 điểm không phải ngưỡng trong đáp án chuẩn).
- H029 — v3: correct (có lưu ý về tên ban nhưng nội dung đạt).

## Kết luận

Các nhãn AI dùng cho kết quả held-out v3 (7B strict 76; v3 strict 80) đứng vững qua 30 thẻ spot-check độc lập. Đủ điều kiện để thử NLI mới nếu muốn, hoặc chuyển sang viết báo cáo/error analysis; không nên tune v3 trên held-out.
