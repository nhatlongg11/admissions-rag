# Holdout seed v3 — human spot-check (30 câu)

Mục tiêu: kiểm tra độc lập 30 câu trong 100 câu held-out (ưu tiên toàn bộ câu 2027 + các câu đã được AI review sửa + mẫu phân tầng 2025/2026).

Với mỗi câu, đối chiếu câu hỏi, gold answer, gold label và quote nguồn. Đánh dấu:
- **OK**: câu hỏi rõ, đáp án đúng theo nguồn, evidence đủ.
- **CẦN SỬA**: ghi rõ lỗi (thiếu điều kiện, quote không đủ, sai năm, trùng câu...).
- **LOẠI BỎ**: ghi lý do.

Không cần kiểm tra lại toàn bộ tài liệu; chỉ cần đọc quote và tin cậy nguồn nếu quote khớp. Ghi kết quả vào cuối file hoặc gửi lại ID + OK/CẦN SỬA/LOẠI BỎ + ghi chú.

## Năm 2027

### H001 — version / entailed

**Câu hỏi:** Phương án tuyển sinh đại học chính quy năm 2027 của Đại học Bách khoa Hà Nội được đề ngày nào?

**Gold answer:** Ngày 01 tháng 12 năm 2026.

**Evidence:**
- `HUST-2027-PLAN` p.1: “Hà Nội, ngày 01 tháng 12 năm 2026 PHƯƠNG ÁN TUYỂN SINH ĐẠI HỌC CHÍNH QUY NĂM 2027 CỦA ĐẠI HỌC BÁCH KHOA HÀ NỘI”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H008 — lookup / entailed

**Câu hỏi:** Theo Phương án tuyển sinh đại học chính quy dự kiến năm 2027 của HUST, Chương trình đào tạo Tài năng thuộc Đề án nào và được cơ quan nào phê duyệt?

**Gold answer:** Thuộc Đề án đào tạo nguồn nhân lực phục vụ phát triển công nghệ cao giai đoạn 2025 - 2035 và định hướng tới năm 2045, đã được Thủ tướng Chính phủ phê duyệt.

**Evidence:**
- `HUST-2027-PLAN` p.4: “Chương trình đào tạo Tài năng: Là các chương trình thuộc Đề án đào tạo nguồn nhân lực phục vụ phát triển công nghệ cao giai đoạn 2025 - 2035 và định hướng tới năm 2045 đã được Thủ tướng Chính phủ phê duyệt.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H009 — condition / entailed

**Câu hỏi:** Theo Phương án tuyển sinh đại học chính quy dự kiến năm 2027 của HUST, sinh viên các chương trình tích hợp Cử nhân - Thạc sĩ có thuộc đối tượng xét/cấp học bổng STEM theo chính sách của Chính phủ không?

**Gold answer:** Có. Sinh viên các chương trình tích hợp đều thuộc đối tượng xét/cấp học bổng STEM theo chính sách của Chính phủ.

**Evidence:**
- `HUST-2027-PLAN` p.4: “Sinh viên các chương trình tích hợp đều thuộc đối tượng xét/cấp học bổng STEM theo chính sách của Chính phủ.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H010 — version / entailed

**Câu hỏi:** Theo Phương án tuyển sinh đại học chính quy dự kiến năm 2027 của HUST, thí sinh có chứng chỉ ngoại ngữ còn hiệu lực và đăng ký xác thực trên hệ thống của Đại học được sử dụng chứng chỉ đó như thế nào khi xét tuyển?

**Gold answer:** Được quy đổi thành điểm môn tiếng Anh khi xét tuyển theo điểm thi tốt nghiệp THPT (tổ hợp A01, D01, D07) và cộng điểm thưởng khi xét tuyển theo điểm thi chứng chỉ quốc tế SAT và điểm thi TSA.

**Evidence:**
- `HUST-2027-PLAN` p.2: “Thí sinh có chứng chỉ Ngoại ngữ (chứng chỉ tiếng Anh VSTEP, chứng chỉ tiếng Anh quốc tế hoặc các chứng chỉ Ngoại ngữ khác tương đương), có đăng ký xác thực trên hệ thống của ĐHBK Hà Nội có thể quy đổi thành điểm môn tiếng Anh khi xét tuyển theo điểm thi tốt nghiệp THPT (tổ hợp A01, D01, D07) và cộng điểm thưởng khi xét tuyển theo điểm thi chứng chỉ quốc tế SAT và điểm thi TSA.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H011 — condition / entailed

**Câu hỏi:** Theo Phương án tuyển sinh đại học chính quy dự kiến năm 2027 của HUST, thí sinh được triệu tập tham dự kỳ thi chọn đội tuyển Olympic hoặc đoạt giải Nhất, Nhì, Ba trong kỳ thi chọn HSG quốc gia các môn nào được xét tuyển thẳng và vào đâu?

**Gold answer:** Các môn Toán, Lý, Hóa, Sinh, Tin, Ngoại ngữ; được xét tuyển thẳng vào các ngành học phù hợp với môn đạt giải.

**Evidence:**
- `HUST-2027-PLAN` p.1: “a) Thí sinh được triệu tập tham dự kỳ thi chọn đội tuyển Olympic hoặc đoạt giải Nhất, Nhì, Ba trong kỳ thi chọn HSG quốc gia các môn Toán, Lý, Hóa, Sinh, Tin, Ngoại ngữ được xét tuyển thẳng vào các ngành học phù hợp với môn đạt giải.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

## Năm 2025

### H052 — lookup / entailed

**Câu hỏi:** Theo Thông tin tuyển sinh năm 2025 của HUST, bắt đầu từ khóa tuyển sinh năm 2020 (K65), các chương trình đào tạo được thiết kế theo mấy mô hình, gồm thời gian đào tạo và văn bằng nào?

**Gold answer:** 3 mô hình: Cử nhân (4 năm, bằng Cử nhân); tích hợp Cử nhân-Kỹ sư (5,5 năm, bằng Cử nhân và bằng Kỹ sư bậc 7); tích hợp Cử nhân-Thạc sĩ (5,5 năm, bằng Cử nhân và bằng Thạc sĩ).

**Evidence:**
- `HUST-2025-TTTS` p.26: “Bắt đầu từ khóa tuyển sinh năm 2020 (K65), các chương trình đào tạo của ĐHBK Hà Nội được thiết kế theo 3 mô hình như sau: a) Chương trình Cử nhân (4 năm), người tốt nghiệp được cấp bằng Cử nhân (đại học); b) Chương trình tích hợp Cử nhân-Kỹ sư (5,5 năm), người tốt nghiệp được cấp bằng Cử nhân (đại học) và bằng Kỹ sư (bậc 7); c) Chương trình tích hợp Cử nhân-Thạc sĩ (5,5 năm), người tốt nghiệp được cấp bằng Cử nhân (đại học) và bằng Thạc sĩ.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H053 — negation / contradicted

**Câu hỏi:** Theo Thông tin tuyển sinh năm 2025 của HUST, chương trình Tiếng Anh chuyên nghiệp quốc tế (FL2) có phải là chương trình do trường ĐH Troy – Hoa Kỳ cấp bằng không?

**Gold answer:** Không. Chương trình liên kết với ĐH Troy – Hoa Kỳ do trường ĐH Troy cấp bằng; còn chương trình Tiếng Anh chuyên nghiệp quốc tế (FL2) là chương trình song bằng, hợp tác với ĐH Plymouth Marjon – Anh.

**Evidence:**
- `HUST-2025-TTTS` p.28: “Thí sinh đăng ký dự tuyển vào các chương trình liên kết đào tạo quốc tế theo phương thức xét tuyển đã công bố với điều kiện dự tuyển tương ứng. Chương trình liên kết với ĐH Troy – Hoa kỳ là chương trình do trường ĐH Troy cấp bằng, các chương trình này yêu cầu thí sinh đăng ký dự tuyển có chứng chỉ tiếng anh được quy định tại mục 5.2. Chương trình Tiếng Anh chuyên nghiệp quốc tế là chương trình song bằng.”
- `HUST-2025-TTTS` p.28: “Tiếng Anh chuyên nghiệp quốc tế (hợp tác với ĐH Plymouth Marjon – Anh) FL2 Tiếng Anh”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H055 — numeric / entailed — **AI-FIXED**

**Câu hỏi:** Theo Thông tin tuyển sinh năm 2025 của HUST, các chương trình quốc tế có chuẩn đầu ra ngoại ngữ khác và các chương trình liên kết đào tạo quốc tế do đối tác nước ngoài cấp bằng có mức học phí bao nhiêu mỗi học kỳ? Riêng chương trình nào có 3 học kỳ trong một năm học?

**Gold answer:** 26 đến 30 triệu đồng/học kỳ; riêng chương trình TROY-BA và TROY-IT một năm học có 3 học kỳ.

**Evidence:**
- `HUST-2025-TTTS` p.22: “Đối với khóa nhập học năm 2025 (K70), học phí của năm học 2025- 2026 như sau:”
- `HUST-2025-TTTS` p.25: “- Các chương trình có chuẩn đầu ra ngoại ngữ khác (chương trình quốc tế) và liên kết đào tạo quốc tế (đối tác nước ngoài cấp bằng): 26 đến 30 triệu đồng/học kỳ (riêng chương trình TROY-BA và TROY-IT một năm học có 3 học kỳ);”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H059 — negation / contradicted

**Câu hỏi:** Theo Thông tin tuyển sinh năm 2025 của HUST, học bổng Trần Đại Nghĩa có được xét theo năm học không?

**Gold answer:** Không. Học bổng Trần Đại Nghĩa được xét theo học kỳ và có 2 mức tương ứng với 50% và 100% học phí.

**Evidence:**
- `HUST-2025-TTTS` p.29: “Học bổng Trần Đại Nghĩa xét theo học kỳ và có 2 mức tương ứng với 50% và 100% học phí.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H060 — condition / entailed

**Câu hỏi:** Theo Thông tin tuyển sinh năm 2025 của HUST, học bổng Trần Đại Nghĩa được xét cấp cho những đối tượng nào?

**Gold answer:** Sinh viên có hoàn cảnh kinh tế gia đình đặc biệt khó khăn (hộ nghèo, hộ cận nghèo hoặc hộ có hoàn cảnh kinh tế đặc biệt khó khăn khác), có ý chí và nghị lực vươn lên trong cuộc sống.

**Evidence:**
- `HUST-2025-TTTS` p.29: “Học bổng Trần Đại Nghĩa là học bổng của ĐHBK Hà Nội xét cấp cho sinh viên có hoàn cảnh kinh tế gia đình đặc biệt khó khăn (hộ nghèo, hộ cận nghèo hoặc hộ có hoàn cảnh kinh tế đặc biệt khó khăn khác), có ý chí và nghị lực vươn lên trong cuộc sống.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H062 — numeric / entailed

**Câu hỏi:** Theo Thông tin tuyển sinh năm 2025 của HUST, học bổng khuyến khích học tập (KKHT) có mấy mức và mức loại giỏi, loại xuất sắc bằng bao nhiêu lần mức loại khá?

**Gold answer:** Có 3 mức: loại khá (loại C) tương đương mức học phí sinh viên phải đóng; loại giỏi (loại B) bằng 1,2 lần loại khá; loại xuất sắc (loại A) bằng 1,5 lần loại khá.

**Evidence:**
- `HUST-2025-TTTS` p.29: “Học bổng KKHT có 3 mức: - Học bổng loại khá (loại C): Tương đương với mức học phí sinh viên phải đóng; - Học bổng loại giỏi (loại B): Bằng 1,2 lần học bổng loại khá; - Học bổng loại suất sắc (loại A): Bằng 1,5 lần học bổng loại khá.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H064 — numeric / entailed

**Câu hỏi:** Theo Thông tin tuyển sinh năm 2025 của HUST, học phí năm học 2025-2026 của các chương trình ELITECH là bao nhiêu, và riêng hai chương trình IT-E10, EM-E14 là bao nhiêu?

**Gold answer:** ELITECH: 35 đến 45 triệu đồng/năm học; riêng IT-E10 (Khoa học dữ liệu và Trí tuệ nhân tạo) và EM-E14 (Logistics và Quản lý chuỗi cung ứng): 64 – 67 triệu đồng/năm học.

**Evidence:**
- `HUST-2025-TTTS` p.22: “Đối với khóa nhập học năm 2025 (K70), học phí của năm học 2025- 2026 như sau:”
- `HUST-2025-TTTS` p.23: “- Các chương trình ELITECH: 35 đến 45 triệu đồng/năm học, riêng các chương trình Khoa học dữ liệu và Trí tuệ nhân tạo (IT-E10) và Logistics và Quản lý chuỗi cung ứng (EM-E14) có học phí 64 – 67 triệu đồng/năm học;”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H066 — version / entailed

**Câu hỏi:** Theo Thông tin tuyển sinh năm 2025 của HUST, lệ phí đăng ký xét tuyển, lọc ảo là bao nhiêu cho mỗi nguyện vọng?

**Gold answer:** 20.000 đồng/1 nguyện vọng.

**Evidence:**
- `HUST-2025-TTTS` p.22: “- Lệ phí đăng ký xét tuyển, lọc ảo: 20.000 đồng / 1 nguyện vọng.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H067 — lookup / entailed

**Câu hỏi:** Theo Thông tin tuyển sinh năm 2025 của HUST, mã cơ sở đào tạo trong tuyển sinh là gì?

**Gold answer:** BKA.

**Evidence:**
- `HUST-2025-TTTS` p.2: “2. Mã cơ sở đào tạo trong tuyển sinh: BKA”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H075 — condition / entailed

**Câu hỏi:** Theo Thông tin tuyển sinh năm 2025 của HUST, đối với thí sinh diện cử tuyển, lưu học sinh hiệp định và học sinh học các trường THPT ở nước ngoài, ai quyết định việc tiếp nhận và dựa trên cơ sở nào?

**Gold answer:** Giám đốc đại học quyết định việc tiếp nhận dựa trên hồ sơ của thí sinh.

**Evidence:**
- `HUST-2025-TTTS` p.4: “- Giám đốc đại học quyết định việc tiếp nhận dựa trên hồ sơ của thí sinh.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

## Năm 2026

### H007 — numeric / entailed

**Câu hỏi:** Theo Bảng 6 của Quy định xét tuyển tài năng (XTTN) năm 2026 của HUST, thành tích học hệ chuyên (quy định tại điểm d khoản 1 Điều 4) được tính bao nhiêu điểm trong điểm thành tích của diện 1.3?

**Gold answer:** 20 điểm.

**Evidence:**
- `HUST-2026-XTTN` p.8: “Bảng 6. Các thành tích hợp lệ và mức điểm thành tích”
- `HUST-2026-XTTN` p.8: “4 Học hệ chuyên quy định tại điểm d khoản 1 Điều 4 20”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H012 — condition / entailed

**Câu hỏi:** Theo Quy chế tuyển sinh đại học năm 2026 của HUST, Hội đồng tuyển sinh quyết định mức ngưỡng giải tuyển thẳng ở các mã tuyển sinh có tính cạnh tranh cao theo nguyên tắc nào?

**Gold answer:** Theo nguyên tắc ưu tiên thí sinh đoạt giải cao.

**Evidence:**
- `HUST-2026-QC` p.9: “HĐTS quyết định mức ngưỡng giải tuyển thẳng ở các mã tuyển sinh có tính cạnh tranh cao theo nguyên tắc ưu tiên thí sinh đoạt giải cao;”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H013 — version / entailed

**Câu hỏi:** Theo Quy chế tuyển sinh đại học năm 2026 của HUST, Quy chế có hiệu lực kể từ thời điểm nào?

**Gold answer:** Kể từ ngày ký Quyết định ban hành.

**Evidence:**
- `HUST-2026-QC` p.1: “Quy chế này có hiệu lực kể từ ngày ký Quyết định ban hành.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H017 — lookup / entailed

**Câu hỏi:** Theo Quy chế tuyển sinh đại học năm 2026 của HUST, cổng thông tin tuyển sinh của Đại học có địa chỉ nào?

**Gold answer:** https://ts-hn.hust.edu.vn.

**Evidence:**
- `HUST-2026-QC` p.4: “Cổng thông tin tuyển sinh (của ĐHBK Hà Nội) là giao diện website của hệ thống hỗ trợ tuyển sinh, địa chỉ: https://ts-hn.hust.edu.vn.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H018 — condition / entailed — **AI-FLAGGED (duplicate resolved)**

**Câu hỏi:** Theo Quy chế tuyển sinh đại học năm 2026 của HUST, giấy chứng nhận đạt giải trong kỳ thi chọn HSG cấp tỉnh/thành phố trở lên được coi là hợp lệ khi nào?

**Gold answer:** Khi là giấy được cấp cho học sinh thuộc quản lý của đơn vị chủ trì tổ chức kỳ thi.

**Evidence:**
- `HUST-2026-QC` p.8: “Giấy chứng nhận hợp lệ là giấy được cấp cho học sinh thuộc quản lý của đơn vị chủ trì tổ chức kỳ thi.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H024 — negation / contradicted

**Câu hỏi:** Theo Quy chế tuyển sinh đại học năm 2026 của HUST, sau khi hết hạn đăng ký xét tuyển tài năng trực tuyến, thí sinh có thể chỉnh sửa thông tin đã khai không?

**Gold answer:** Không. Khi hết hạn đăng ký, hệ thống sẽ đóng và thông tin của thí sinh không thể chỉnh sửa được nữa.

**Evidence:**
- `HUST-2026-QC` p.10: “Trong thời gian mở hệ thống đăng ký theo quy định, các thông tin của thí sinh sẽ được lưu trữ tạm thời và có thể chỉnh sửa nhiều lần. Khi hết hạn đăng ký, hệ thống sẽ đóng và thông tin của thí sinh sẽ không thể chỉnh sửa được nữa.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H028 — condition / entailed — **AI-FIXED**

**Câu hỏi:** Theo Quy chế tuyển sinh đại học năm 2026 của HUST, thí sinh đã trúng tuyển và nhập học nhưng bị phát hiện gian lận trong quá trình thi, xét tuyển có thể bị xử lý thế nào?

**Gold answer:** Có thể bị buộc thôi học và bị cấm dự tuyển vào ĐHBK Hà Nội trong 2 năm tiếp theo.

**Evidence:**
- `HUST-2026-QC` p.17: “Thí sinh đã trúng tuyển và nhập học nhưng bị phát hiện có hành vi gian lận hoặc liên quan trực tiếp đến gian lận trong quá trình thi, xét tuyển có thể bị buộc thôi học, cấm dự tuyển vào ĐHBK Hà Nội trong 2 năm tiếp theo.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H030 — lookup / entailed — **AI-FIXED**

**Câu hỏi:** Theo Quy chế tuyển sinh đại học năm 2026 của HUST, trước khi xét tuyển, Hội đồng tuyển sinh ban hành bảng quy đổi các mức điểm chuẩn tương đương giữa các phương thức xét tuyển nhằm mục đích gì?

**Gold answer:** Để xét tuyển chung các thí sinh có điểm XTTN và các thí sinh sử dụng kết quả thi ĐGTD, tốt nghiệp THPT đăng ký xét tuyển vào HUST.

**Evidence:**
- `HUST-2026-QC` p.10: “Trước khi xét tuyển, Hội đồng tuyển sinh ban hành bảng quy đổi các mức điểm chuẩn tương đương giữa các phương thức xét tuyển để xét tuyển chung các thí sinh có điểm XTTN và các thí sinh sử dụng kết quả thi ĐGTD, tốt nghiệp THPT đăng ký xét tuyển vào ĐHBK Hà Nội.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H032 — version / entailed — **AI-FIXED**

**Câu hỏi:** Theo Quy định về phương thức xét tuyển tài năng (XTTN) của HUST, văn bản này có hiệu lực kể từ thời điểm nào?

**Gold answer:** Có hiệu lực kể từ ngày ký Quyết định ban hành.

**Evidence:**
- `HUST-2026-XTTN` p.12: “Quy định này có hiệu lực kể từ ngày ký Quyết định ban hành.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H034 — lookup / entailed — **AI-FIXED**

**Câu hỏi:** Theo Quy định xét tuyển tài năng (XTTN) năm 2026 của HUST, thí sinh xét tuyển theo chứng chỉ quốc tế (diện 1.2) phải đăng tải loại thư nào và bằng ngôn ngữ gì?

**Gold answer:** 01 thư động lực (tự giới thiệu) bằng tiếng Anh.

**Evidence:**
- `HUST-2026-XTTN` p.11: “a) Đối với diện 1.2, thí sinh cần phải đăng tải 01 thư động lực (tự giới thiệu) bằng tiếng Anh.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H041 — negation / contradicted

**Câu hỏi:** Theo Quy định xét tuyển tài năng (XTTN) năm 2026 của HUST, sau ngày hết hạn đăng ký, Hội đồng XTTN có chấp nhận thông tin bổ sung của thí sinh không?

**Gold answer:** Không. Hội đồng XTTN không chấp nhận bất cứ thông tin nào của thí sinh được bổ sung sau ngày hết hạn đăng ký.

**Evidence:**
- `HUST-2026-XTTN` p.11: “Hội đồng XTTN không chấp nhận bất cứ thông tin nào của thí sinh được bổ sung sau ngày hết hạn đăng ký.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H090 — numeric / entailed

**Câu hỏi:** Theo Thông tin tuyển sinh năm 2026 của HUST, mức học phí trung bình năm học 2026-2027 của chương trình Khoa học Dữ liệu và Trí tuệ nhân tạo (chương trình Elitech) là khoảng bao nhiêu?

**Gold answer:** Khoảng 68 triệu đồng/năm.

**Evidence:**
- `HUST-2026-TTTS` p.20: “Đối với khóa nhập học năm 2026 (K71), học phí của năm học 2026-
2027 như sau:”
- `HUST-2026-TTTS` p.22: “Bảng 4. Mức học phí các chương trình Elitech 

Đơn vị: triệu đồng/năm”
- `HUST-2026-TTTS` p.22: “Khoa học Dữ liệu và Trí tuệ nhân tạo ~68”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H092 — condition / entailed

**Câu hỏi:** Theo Thông tin tuyển sinh năm 2026 của HUST, ngưỡng đầu vào đối với hình thức đào tạo thường xuyên (ĐTTX) là gì?

**Gold answer:** Thí sinh phải hoàn thành chương trình đào tạo bậc cao đẳng hoặc đại học và có bằng tốt nghiệp hoặc giấy xác nhận đang chờ cấp bằng tốt nghiệp.

**Evidence:**
- `HUST-2026-TTTS` p.40: “III. TUYỂN SINH ĐÀO TẠO ĐẠI HỌC HÌNH THỨC ĐÀO TẠO 
THƯỜNG XUYÊN (ĐTTX) VỚI ĐỐI TƯỢNG TỐT NGHIỆP TỪ CAO ĐẲNG 
TRỞ LÊN.”
- `HUST-2026-TTTS` p.40: “- Ngưỡng đầu vào: Thí sinh phải hoàn thành chương trình đào tạo bậc cao đẳng hoặc 
đại học, và phải có bằng tốt nghiệp hoặc giấy xác nhận đang chờ cấp bằng tốt nghiệp.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H098 — lookup / entailed

**Câu hỏi:** Theo Thông tin tuyển sinh năm 2026 của HUST, tổ hợp K01 được sử dụng cho phạm vi mã tuyển sinh nào?

**Gold answer:** Được sử dụng cho tất cả các mã tuyển sinh.

**Evidence:**
- `HUST-2026-TTTS` p.4: “Trong đó tổ hợp mới K01 bao gồm các môn: Toán, Ngữ văn, Lý/Hóa/Sinh/Tin. Trong 
đó Toán, Ngữ văn là 2 môn bắt buộc, kết hợp với 1 trong 4 môn Lý hoặc Hóa hoặc Sinh 
hoặc Tin sử dụng cho tất cả các mã tuyển sinh.”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

### H100 — lookup / entailed — **AI-FIXED**

**Câu hỏi:** Theo Thông tin tuyển sinh năm 2026 của HUST, đối tượng xét tuyển theo phương thức dựa trên kết quả kỳ thi tốt nghiệp THPT năm 2026 là ai?

**Gold answer:** Thí sinh tham dự kỳ thi tốt nghiệp THPT năm 2026 do Bộ GDĐT và các Sở GDĐT tổ chức.

**Evidence:**
- `HUST-2026-TTTS` p.4: “Đối tượng xét tuyển: Thí sinh tham dự kỳ thi tốt nghiệp THPT năm 2026 do Bộ GDĐT 
và các Sở GDĐT tổ chức;”

**Đánh giá:** ☐ OK  ☐ CẦN SỬA  ☐ LOẠI BỎ

**Ghi chú:**

---

