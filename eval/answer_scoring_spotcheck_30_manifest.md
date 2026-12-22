# Human answer-scoring spot-check — held-out v3 (30 thẻ)

- HTML pack: `eval/review_pack_answer_holdout_v3_30.html`
- Key (không mở trước khi chấm): `eval/answer_scoring_spotcheck_30_key.jsonl`
- Mục tiêu: kiểm tra độc lập nhãn `answer_correct` của AI scorer trên held-out v3, trước khi thử NLI mới.
- 30 thẻ, nhãn AI và model nguồn bị ẩn; mỗi thẻ chỉ hỏi nội dung answer (không phải verdict label).
- Thành phần:
  - Tất cả 10 câu v3 thay đổi source (8 cặp answer 7B/v3 + 2 câu chỉ đổi verdict): 18 thẻ.
  - Tất cả 4 câu v3 partial theo AI: 4 thẻ.
  - 8 câu random từ phần còn lại: 8 thẻ.
- Theo AI: 13 correct / 6 partial / 11 incorrect; theo model: 8 thẻ 7B, 22 thẻ v3.
- Hướng dẫn cho người chấm: mở HTML, chấm **Đúng / Một phần / Sai**, ghi chú ca ranh giới; bấm **Tải JSON kết quả** rồi gửi file JSON.
- Sau khi có kết quả: so khớp từng thẻ với key, tính agreement với nhãn AI; nếu có bất đồng, adjudicate trước khi claim kết quả ablation.
- Chưa có kết quả người chấm tại thời điểm tạo pack.
