# Kế hoạch chạy lại với num_ctx = 8192

Viết ngày 2026-12-25, **trước khi chạy**. Trạng thái: **chờ tác giả duyệt**. Chưa có câu trả lời nào được sinh.
Sau khi duyệt, mọi thay đổi được ghi thêm ở cuối file, không sửa phần trên.

## 1. Mục đích

Với `num_ctx` 4096, Ollama cắt 8/100 prompt v3 và 19/100 prompt v4 (`paper/CLAIMS.md`, bước 3).
Lần chạy này đo lại 3B, 7B và verifier v3 khi model nhận đủ prompt.

Đây là phép đo **post-hoc / chẩn đoán**: lỗi được tìm ra sau khi đã xem kết quả. Bộ v3 và v4 không còn là
bộ kiểm tra sạch. Không sửa luật, prompt hay câu hỏi sau khi xem kết quả mới.

## 2. Thay đổi và giữ nguyên

| | Lần cũ | Lần mới |
|---|---|---|
| `num_ctx` | 4096 | **8192** |
| Model | `qwen2.5:3b` (357c53fb659c), `qwen2.5:7b` (845dbda0ea48) | như cũ, kiểm tra digest |
| Tham số | `temperature` 0, `num_predict` 256, không seed, timeout 180 s, tối đa 1 lần thử lại | như cũ |
| Prompt | `src/admissions_rag/answer.py` | như cũ, kiểm tra SHA-256 |
| Truy xuất | BM25, top 5, lọc theo năm | như cũ, kiểm tra SHA-256 của `chunks.jsonl` |
| Câu hỏi | v3 và v4, mỗi bộ 100 câu | như cũ, kiểm tra SHA-256 |
| Verifier | tag `verifier-v3-frozen-2026-12-22` | như cũ, `git diff` với tag phải rỗng |

`num_ctx` đang ghi cứng trong `answer.py`. Script chạy lại sẽ nằm ở `paper/` và chỉ thay giá trị này lúc gọi;
không sửa `src/`.

**Hai thứ không giữ nguyên được hoàn toàn:**

- **Phiên bản Ollama của bộ v3.** v4 đã chạy trên 0.40.25, là bản đang cài. v3 chạy trước lần cài lại
  ngày 2026-12-22, không rõ phiên bản. Chênh lệch ở v3 vì vậy có thể đến từ cả hai nguyên nhân.
- **Phân chia GPU/CPU.** Cửa sổ lớn hơn cần thêm bộ nhớ, máy chỉ có 4 GB VRAM, nên có thể nhiều phần của 7B
  phải chạy trên CPU. Điều này có thể làm vài câu trả lời đổi dù prompt không bị cắt. Sẽ ghi lại `ollama ps`
  và báo riêng số câu đổi ở nhóm prompt vốn nguyên vẹn.

## 3. Các bước chạy

1. Kiểm tra trước: các mục ở bảng trên, và token của cả 200 prompt. Prompt dài nhất hiện là 5219 token;
   cộng 256 token output là 5475, dưới 8192.
2. Chạy 4 lượt, mỗi lượt 100 câu: 3B-v3, 3B-v4, 7B-v3, 7B-v4. Tổng cộng 400 câu trả lời.
3. Chạy verifier v3 đóng băng trên câu trả lời mới của 3B và 7B.
4. So với bản cũ, xuất thẻ chấm, **dừng để tác giả chấm**.
5. Ghép nhãn, tính số, ghi báo cáo.

Thời gian: bốn lượt cũ mất tổng cộng khoảng 158 phút (cộng `elapsed_s` trong các file dự đoán).
Lần này có thể lâu hơn vì 7B tốn thêm bộ nhớ.

## 4. Điều kiện dừng

Script đếm token của **từng prompt thật sự gửi đi**, kể cả prompt thử lại, và dừng ngay khi:

- số token cộng 256 vượt 8192;
- `prompt_eval_count` do Ollama trả về khác số token đã đếm (dấu hiệu bị cắt);
- log Ollama có dòng `truncating input prompt` hoặc `context shift` trong lúc chạy;
- digest, hash, danh sách evidence hoặc phiên bản Ollama không khớp;
- file đích đã tồn tại.

Khi dừng: giữ nguyên phần đã ghi, báo tác giả, không tự đổi cấu hình.

Chỉ chạy lại một câu khi có lỗi hạ tầng (crash, timeout), và ghi lại lý do. Không chạy lại vì câu trả lời sai
hay JSON hỏng.

## 5. File đầu ra

Tất cả nằm trong thư mục mới `paper/rerun_ctx8192/`. Không ghi đè file nào trong `eval/`.

| File | Nội dung |
|---|---|
| `manifest.json` | phiên bản, digest, hash, tham số, giờ chạy, `ollama ps` |
| `answer_{v3,v4}_{3b,7b}.jsonl` | câu trả lời mới, kèm số token và lý do dừng của từng lần gọi |
| `verifier_{v3,v4}.jsonl` | output của verifier v3 |
| `ollama_log_extract.txt` | các dòng log liên quan |
| `cards.jsonl`, `cards.html` | thẻ chấm, không có tên hệ |
| `cards_key.jsonl` | khóa: thẻ nào thuộc hệ nào. **Không mở trước khi chấm xong** |
| `labels_{v3,v4}.jsonl` | nhãn cuối, kèm nguồn nhãn |
| `report.md`, `numbers.json` | số cũ và số mới |

## 6. Nhãn

**Giữ nhãn cũ** khi cùng câu hỏi, cùng hệ, và cả `verdict` lẫn `answer` trùng từng ký tự với bản cũ.
Nhãn cũ của v4 là nhãn cuối sau khi người kiểm.

**JSON hỏng** tính `incorrect` theo quy tắc cũ, không xuất thẻ.

**Mọi câu khác xuất thẻ cho tác giả chấm:**

- 3B và 7B trả lời giống hệt nhau cho cùng câu hỏi thì gộp một thẻ. Ngoại lệ: nếu một hệ được giữ nhãn cũ
  cho đúng câu trả lời đó thì hệ kia dùng luôn nhãn này.
- Thẻ có câu hỏi, đáp án chuẩn, quote chuẩn và câu trả lời. Thẻ không có tên hệ, `verdict`, nhãn cũ,
  hay thông tin prompt từng bị cắt.
- Thẻ v3 và v4 trộn chung, xáo bằng seed `20261225`.
- Chấm theo `eval/scoring/SCORER_RUBRIC_V4.md`, chỉ xét nội dung: `ok` = correct, `fix` = partial,
  `reject` = incorrect.
- Không dùng gợi ý AI khi chấm. Nếu có dùng, đánh dấu từng thẻ, để lần này có số chính xác.
- Sửa nhãn sau khi mở khóa phải ghi riêng, kèm lý do; báo cả số trước và sau khi sửa.

Verifier v3 chỉ chọn câu trả lời của 3B hoặc 7B, nên dùng lại nhãn của câu được chọn, không cần thẻ riêng.
`strict` được tính lại: JSON hợp lệ, nhãn `correct`, và `verdict` bằng `gold_label`.

**Giới hạn:** nhãn giữ lại phần lớn do AI chấm, nhãn mới do tác giả chấm. Tác giả biết giả thuyết của bài nên
không phải người chấm độc lập. Một phần chênh lệch cũ/mới có thể do đổi người chấm.

## 7. Báo cáo

**Kết quả thế nào cũng báo**, kể cả khi v3 hơn 7B, khi kết luận chính yếu đi, hoặc khi điểm giảm.
Số cũ không bị xóa; luôn đặt cạnh số mới. Các bảng đã định trước:

1. Strict của 3B, 7B, verifier v3 trên v3 và v4: cũ, mới, chênh lệch.
2. v4 theo nhóm: không trả lời được /30, phủ định /15, bảng /55.
3. Tách theo prompt từng bị cắt (8 câu v3, 19 câu v4) và prompt vốn nguyên vẹn.
4. Từ chối: tổng, đúng, sai; theo nhóm.
5. Verifier v3 so với 7B: các câu sửa được và làm hỏng.
6. Biến thể (a), (b), (c) của bước 2 trên output mới.
7. Số câu trả lời đổi, số nhãn giữ, số thẻ chấm mới, số JSON hỏng.

Bộ v3: tính lại McNemar chính xác như cũ, ghi rõ là post-hoc. Bộ v4: chỉ mô tả, không kiểm định.

**Cách đọc kết quả, định trước:**

- Ý "luật rescue phá khả năng từ chối" được giữ nếu trên 30 câu không trả lời được, verifier v3 vẫn đúng ít hơn 7B.
- Nếu không còn ít hơn, bài phải nói phát hiện này không lặp lại khi sửa cửa sổ ngữ cảnh.
- Điểm bảng và phủ định của v4 lấy số mới làm số chính; số cũ ghi là bị ảnh hưởng bởi lỗi cắt prompt.

## 8. Cần tác giả quyết định

1. **Duyệt kế hoạch này** để viết script và chạy.
2. **Có thêm thẻ đối chứng không?** Đề xuất: trộn thêm 20 câu có nhãn cũ được giữ (10 câu mỗi bộ, chọn ngẫu nhiên)
   vào thẻ chấm. Cách này đo được tác giả và nhãn cũ lệch nhau bao nhiêu. Nhãn cũ vẫn dùng để tính điểm;
   chỉ báo mức đồng thuận. Mặc định nếu không chọn: **không thêm**.

---

## Phụ lục A. Duyệt và thay đổi (ghi ngày 2026-12-25, trước khi chạy)

Tác giả đã duyệt kế hoạch, với hai thay đổi:

1. **Thêm 20 thẻ đối chứng**, 10 thẻ mỗi bộ, chọn ngẫu nhiên bằng seed `20261225` trong các câu trả lời được giữ
   nhãn cũ và có JSON hợp lệ. Các thẻ này trộn chung với thẻ khác và chỉ khóa mới cho biết thẻ nào là đối chứng.
   Chúng chỉ dùng để báo mức đồng thuận; điểm vẫn tính theo nhãn cũ.
2. **Timeout tăng từ 180 lên 600 giây** cho mỗi lần gọi, vì 7B có thể chạy chậm hơn với cửa sổ 8192.

Tác giả cũng yêu cầu: **không in điểm hay số lần `insufficient` mới trước khi chấm xong.** Script chỉ in tiến độ,
số token và số thẻ.
