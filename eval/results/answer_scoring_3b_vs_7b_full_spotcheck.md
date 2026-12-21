# Spot-check — full 7B evaluation (lead agent)

Mục tiêu: rà soát các trường hợp bất đồng giữa scoring cũ (hard31, 2 scorer) và scoring mới (full 100, 4 scorer), cùng các kết quả ảnh hưởng lớn đến kết luận.

## 1. Bất đồng trực tiếp

- **Q074**: hard31 scorer cũ chấm `partial`; full100 scorer mới chấm `correct`.
  - Model trả công thức đúng: `Min[100, Điểm thi ĐGTD + Điểm thưởng CCNN] + Điểm ưu tiên`.
  - Nhưng thêm câu sai: "Điểm thi ĐGTD được tính theo công thức: Điểm thi ĐGTD x 40/60" — `×40/60` là công thức điểm tư duy từ TSA của HSNL, không phải điểm thi ĐGTD.
  - Adjudication: **partial** (đúng phần chính, sai thêm một khẳng định đáng kể). Đã sửa batch full scoring; 7B correct giảm 79→78, strict giảm 78→77.
- Bất đồng error-type (không đổi nhãn điểm): Q013 (`off_topic` → `incomplete`), Q058 (`off_topic` → `incomplete`), Q066 (thêm `incomplete`), Q074 (bỏ `wrong_fact` cũ, sau đó adjudication thêm lại `wrong_fact`).

## 2. High-impact cases

| ID | Vì sao quan trọng | Kết quả kiểm tra |
|---|---|---|
| Q026 | abstention: gold `insufficient`, 3B bịa học phí | 7B nói thông tin không có trong phương án → đúng |
| Q027 | answer đúng nhưng verdict sai | 7B trả đúng "A02 không nằm trong 8 tổ hợp" nhưng verdict `entailed` vs gold `contradicted` → strict false |
| Q005 | regression của 7B so với 3B | 7B chỉ nêu VSTEP/IELTS, thiếu điều kiện THPT 6.5 → partial |
| Q036 | regression | 7B liệt kê các môn nhưng thiếu "2 trong số" và cách lấy điểm → partial |
| Q039 | regression | 7B trả `insufficient`, bỏ mất 500.000 đồng → incorrect |
| Q049 | regression | 7B nêu đúng lớp 10–12 nhưng thêm "không rõ cụ thể" và verdict `insufficient` → partial |
| Q065 | regression | 7B thiếu điều kiện thời gian đạt giải ≤ 3 năm → partial |
| Q079 | regression | 7B thêm sai rằng chứng chỉ được cộng điểm thưởng khi xét THPT → partial |
| Q056–Q058 | lỗi bảng kéo dài | Q056/Q057 fail JSON schema; Q058 trả lời chung, không nêu nhóm ngành → incorrect |
| Q088, Q096 | regression abstention | 7B nói bằng chứng không nêu, dù nguồn có thông tin → incorrect |
| Q090 | verdict previously wrong | 7B trả "Không, đợt bổ sung không được thấp hơn" → strict đúng |

## 3. Đối chiếu quy trình

- **Không phải human spot-check độc lập**: phần này do lead agent (AI) rà soát thủ công; cần người xác nhận cuối, đặc biệt Q074/Q005/Q088/Q096.
- 4 AI scorer mới chấm trên 4 batch rời nhau; ngoài Q074, không có bất đồng nhãn giữa scoring cũ hard31 và scoring full100.
- Retrieval context (metadata top-5) khớp baseline 3B 100/100 câu.

## File

- `eval/scoring/full100_7b_batch_1..4.json` (raw scorer outputs; Q074 đã được spot-check sửa)
- `eval/results/answer_scoring_full_100_7b.jsonl`
- `eval/results/answer_scoring_3b_vs_7b_full.report.md`
