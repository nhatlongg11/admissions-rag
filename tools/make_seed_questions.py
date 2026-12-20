"""Author the v0 seed benchmark and resolve evidence pages automatically.

Run: .venv\\Scripts\\python.exe tools\\make_seed_questions.py
Quotes are searched in normalized per-page text; the script fails loudly if a
quote cannot be located, so gold evidence stays tied to the actual PDF text.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from admissions_rag.ingest import normalize_text  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
MANIFEST = json.loads((ROOT / "data" / "sources_manifest.json").read_text(encoding="utf-8"))
SOURCES = {d["doc_id"]: d["source_url"] for d in MANIFEST if d.get("ingest", True)}
PROCESSED = ROOT / "data" / "processed"


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", normalize_text(text)).strip()


def load_pages(doc_id: str) -> dict[int, str]:
    raw = (PROCESSED / f"{doc_id}.txt").read_text(encoding="utf-8")
    parts = re.split(r"=== PAGE (\d+) ===\n", raw)
    pages: dict[int, str] = {}
    for i in range(1, len(parts), 2):
        pages[int(parts[i])] = squash(parts[i + 1])
    return pages


PAGES = {doc_id: load_pages(doc_id) for doc_id in SOURCES}


def find_page(doc_id: str, quote: str) -> int:
    q = squash(quote)
    pages = PAGES[doc_id]
    hits = [n for n, text in pages.items() if q in text]
    if not hits:
        raise SystemExit(f"QUOTE NOT FOUND in {doc_id}: {quote[:120]!r}")
    if len(hits) > 1:
        print(f"WARN multiple pages {hits} for quote in {doc_id}: {quote[:80]!r}; using {hits[0]}")
    return hits[0]


# Each item: evidence is a list of (doc_id, quote). Page is resolved below.
ITEMS = [
    {
        "id": "Q001",
        "question": "Theo Phương án tuyển sinh đại học chính quy dự kiến năm 2027 của Đại học Bách khoa Hà Nội, tổng chỉ tiêu tuyển sinh dự kiến là bao nhiêu?",
        "question_type": "lookup",
        "admission_year": 2027,
        "gold_answer": "9.500 sinh viên.",
        "gold_label": "entailed",
        "version_scope": "phương án dự kiến 2027",
        "difficulty": "easy",
        "evidence": [("HUST-2027-PLAN", "Tổng chỉ tiêu tuyển sinh giảm, dự kiến: 9.500 sinh viên")],
    },
    {
        "id": "Q002",
        "question": "Ngoài xét tuyển thẳng theo quy định của Bộ GD&ĐT, phương án tuyển sinh 2027 của HUST dự kiến áp dụng những phương thức tuyển sinh nào?",
        "question_type": "condition",
        "admission_year": 2027,
        "gold_answer": "03 phương thức: xét tuyển theo điểm thi Đánh giá tư duy (TSA), theo điểm thi tốt nghiệp THPT, và theo điểm thi chứng chỉ quốc tế SAT.",
        "gold_label": "entailed",
        "version_scope": "phương án dự kiến 2027",
        "difficulty": "medium",
        "evidence": [("HUST-2027-PLAN", "Gồm 03 phương thức tuyển sinh áp dụng cho tất cả các mã xét tuyển (không tính phương thức tuyển thẳng theo quy định của Bộ): 1) Phương thức xét tuyển theo điểm thi Đánh giá tư duy (TSA) 2) Phương thức xét tuyển theo điểm thi tốt nghiệp THPT (THPT) 3) Phương thức xét tuyển theo điểm thi chứng chỉ quốc tế (SAT)")],
    },
    {
        "id": "Q003",
        "question": "Theo phương án 2027, thí sinh được sử dụng kết quả kỳ thi Đánh giá tư duy (TSA) của những năm nào để xét tuyển?",
        "question_type": "version",
        "admission_year": 2027,
        "gold_answer": "TSA năm 2026 hoặc năm 2027 do Đại học Bách khoa Hà Nội tổ chức.",
        "gold_label": "entailed",
        "version_scope": "phương án dự kiến 2027",
        "counterfactual_group": "tsa_year_acceptance",
        "difficulty": "medium",
        "evidence": [("HUST-2027-PLAN", "Đối tượng xét tuyển: Thí sinh tham dự kỳ thi Đánh giá tư duy (TSA) năm 2026 hoặc 2027 do Đại học Bách khoa Hà Nội tổ chức.")],
    },
    {
        "id": "Q004",
        "question": "Thí sinh có kết quả TSA năm 2025 có thể dùng kết quả đó để xét tuyển đại học năm 2027 theo phương án dự kiến của HUST không?",
        "question_type": "version",
        "admission_year": 2027,
        "gold_answer": "Không. Phương án 2027 chỉ nêu TSA năm 2026 hoặc 2027; TSA năm 2025 không nằm trong danh sách được chấp nhận.",
        "gold_label": "contradicted",
        "version_scope": "phương án dự kiến 2027",
        "counterfactual_group": "tsa_year_acceptance",
        "difficulty": "medium",
        "evidence": [("HUST-2027-PLAN", "Đối tượng xét tuyển: Thí sinh tham dự kỳ thi Đánh giá tư duy (TSA) năm 2026 hoặc 2027 do Đại học Bách khoa Hà Nội tổ chức.")],
    },
    {
        "id": "Q005",
        "question": "Năm 2027, thí sinh đăng ký vào các chương trình tiên tiến giảng dạy bằng tiếng Anh hoặc các chương trình FL1, FL3, FL4 cần đáp ứng một trong những điều kiện ngoại ngữ nào?",
        "question_type": "condition",
        "admission_year": 2027,
        "gold_answer": "Một trong ba điều kiện: VSTEP B1 trở lên; IELTS academic 5.0 trở lên (hoặc tương đương); điểm thi tốt nghiệp THPT 2027 môn tiếng Anh (hoặc tiếng Trung với FL3, tiếng Hàn với FL4) từ 6.5 trở lên.",
        "gold_label": "entailed",
        "version_scope": "phương án dự kiến 2027",
        "difficulty": "medium",
        "evidence": [("HUST-2027-PLAN", "Đối với thí sinh đăng ký xét tuyển vào các chương trình tiên tiến giảng dạy bằng tiếng Anh, các chương trình FL1 (Tiếng Anh KHKT và Công nghệ), FL3 (Tiếng Trung KH&CN) và FL4 (Tiếng Hàn KH&CN), ngoài các điều kiện cần thiết (theo các phương thức tuyển sinh), thí sinh cần đáp ứng một trong những điều kiện sau về trình độ tiếng Anh hoặc Ngoại ngữ tương đương như sau: + Có chứng chỉ tiếng Anh VSTEP trình độ B1 trở lên hoặc; + Có chứng chỉ IELTS academic đạt 5.0 trở lên hoặc tương đương hoặc; + Có điểm thi tốt nghiệp THPT năm 2027 môn tiếng Anh hoặc tiếng Trung (đối với FL3) hoặc tiếng Hàn (đối với FL4) đạt từ 6.5 điểm trở lên.")],
    },
    {
        "id": "Q006",
        "question": "Năm 2027, chương trình liên kết đào tạo quốc tế yêu cầu IELTS academic tối thiểu bao nhiêu đối với TROY-IT và EET-AU?",
        "question_type": "numeric",
        "admission_year": 2027,
        "gold_answer": "TROY-IT: từ 5.5 trở lên; EET-AU: từ 6.5 trở lên.",
        "gold_label": "entailed",
        "version_scope": "phương án dự kiến 2027",
        "difficulty": "medium",
        "evidence": [("HUST-2027-PLAN", "Theo đó thí sinh phải có chứng chỉ IELTS academic hoặc tương đương đối với TROY-IT đạt từ 5.5 trở lên, đối với EET-AU đạt từ 6.5 trở lên.")],
    },
    {
        "id": "Q007",
        "question": "Theo phương án 2027, công thức tính điểm xét tuyển đối với tổ hợp K01 như thế nào?",
        "question_type": "numeric",
        "admission_year": 2027,
        "gold_answer": "[Toán x 3 + Ngữ văn x 1 + Lý/Hóa/Sinh/Tin x 2] x 1/2.",
        "gold_label": "entailed",
        "version_scope": "phương án dự kiến 2027",
        "difficulty": "medium",
        "evidence": [("HUST-2027-PLAN", "Công thức tính điểm xét tuyển đối với tổ hợp K01 như sau: [Toán x 3 + Ngữ văn x 1 + Lý/Hóa/Sinh/Tin x 2] x 1/2.")],
    },
    {
        "id": "Q008",
        "question": "Năm 2027, HUST dự kiến tuyển sinh bao nhiêu chương trình đào tạo, trong đó có bao nhiêu chương trình tài năng?",
        "question_type": "numeric",
        "admission_year": 2027,
        "gold_answer": "77 chương trình đào tạo, trong đó có 10 chương trình tài năng.",
        "gold_label": "entailed",
        "version_scope": "phương án dự kiến 2027",
        "difficulty": "easy",
        "evidence": [("HUST-2027-PLAN", "Năm 2027, ĐHBK Hà Nội dự kiến tuyển sinh gồm 77 chương trình đào tạo, trong đó có 10 chương trình tài năng (đã được Bộ GD&ĐT phê duyệt, xét tuyển sau khi thí sinh trúng tuyển và nhập học; trừ mã IT-E15-CTTN xét tuyển từ Hệ thống)")],
    },
    {
        "id": "Q009",
        "question": "Chương trình đào tạo tài năng năm 2027 có tổng thời gian đào tạo bao lâu và sinh viên tốt nghiệp nhận bằng gì?",
        "question_type": "lookup",
        "admission_year": 2027,
        "gold_answer": "Tổng thời gian đào tạo 05 năm; sinh viên tốt nghiệp nhận bằng Thạc sĩ.",
        "gold_label": "entailed",
        "version_scope": "phương án dự kiến 2027",
        "difficulty": "easy",
        "evidence": [("HUST-2027-PLAN", "Tổng thời gian đào tạo 05 năm, sinh viên tốt nghiệp nhận bằng Thạc sĩ và thuộc đối tượng xét/cấp học bổng STEM theo chính sách của Chính phủ.")],
    },
    {
        "id": "Q010",
        "question": "Theo phương án 2027, thí sinh xét tuyển bằng chứng chỉ SAT phải đăng ký để College Board gửi kết quả về HUST theo mã nào?",
        "question_type": "lookup",
        "admission_year": 2027,
        "gold_answer": "Mã Code 7740.",
        "gold_label": "entailed",
        "version_scope": "phương án dự kiến 2027",
        "difficulty": "easy",
        "evidence": [("HUST-2027-PLAN", "Đối tượng xét tuyển: Thí sinh có chứng chỉ quốc tế SAT còn hiệu lực và đã đăng ký với đơn vị tổ chức thi (www.collegeboard.org) gửi kết quả thi SAT về Đại học Bách khoa Hà Nội theo mã Code 7740.")],
    },
    {
        "id": "Q011",
        "question": "Theo quy định xét tuyển tài năng năm 2026 của HUST, thời gian đạt giải được xét tuyển thẳng diện 1.1 tối đa là bao lâu?",
        "question_type": "condition",
        "admission_year": 2026,
        "gold_answer": "Không quá 3 năm tính tới thời điểm xét tuyển thẳng.",
        "gold_label": "entailed",
        "version_scope": "quy định XTTN 2026",
        "difficulty": "easy",
        "evidence": [("HUST-2026-XTTN", "Thời gian đạt giải không quá 3 năm tính tới thời điểm xét tuyển thẳng.")],
    },
    {
        "id": "Q012",
        "question": "Thí sinh xét tuyển thẳng diện 1.1 năm 2026 được đăng ký tối đa bao nhiêu nguyện vọng?",
        "question_type": "numeric",
        "admission_year": 2026,
        "gold_answer": "Tối đa 03 nguyện vọng tương ứng với 03 chương trình đào tạo theo thứ tự ưu tiên từ 1 đến 3.",
        "gold_label": "entailed",
        "version_scope": "quy định XTTN 2026",
        "difficulty": "easy",
        "evidence": [("HUST-2026-XTTN", "Thí sinh được đăng ký tối đa 03 nguyện vọng tương ứng với 03 chương trình đào tạo theo thứ tự ưu tiên từ 1 đến 3.")],
    },
    {
        "id": "Q013",
        "question": "Thí sinh đạt giải Nhất kỳ thi HSG quốc gia môn Toán năm 2026 có được đăng ký xét tuyển thẳng vào các chương trình Ngôn ngữ FL1, FL2, FL3, FL4 không?",
        "question_type": "negation",
        "admission_year": 2026,
        "gold_answer": "Không. Với môn Toán, thí sinh được xét tuyển thẳng vào tất cả các chương trình trừ 4 chương trình Ngôn ngữ FL1, FL2, FL3, FL4.",
        "gold_label": "contradicted",
        "version_scope": "quy định XTTN 2026",
        "difficulty": "medium",
        "evidence": [("HUST-2026-XTTN", "Tất cả các chương trình đào tạo trừ 4 chương trình Ngôn ngữ có mã xét tuyển FL1, FL2, FL3 và FL4 (gồm 64 chương trình)")],
    },
    {
        "id": "Q014",
        "question": "Thí sinh xét tuyển tài năng theo diện chứng chỉ quốc tế (diện 1.2) năm 2026 cần đạt điểm trung bình chung (TBC) các môn văn hóa từng năm lớp 10, 11, 12 tối thiểu bao nhiêu?",
        "question_type": "condition",
        "admission_year": 2026,
        "gold_answer": "Từ 8,00 trở lên theo thang điểm 10 (cho từng năm học lớp 10, 11, 12).",
        "gold_label": "entailed",
        "version_scope": "quy định XTTN 2026",
        "difficulty": "medium",
        "evidence": [("HUST-2026-XTTN", "Thí sinh tốt nghiệp THPT, có điểm trung bình chung (TBC) các môn văn hóa từng năm học lớp 10, 11, 12 đạt từ 8,00 trở lên theo thang điểm 10.")],
    },
    {
        "id": "Q015",
        "question": "Thí sinh tốt nghiệp hệ Giáo dục thường xuyên năm 2026 có được xét tuyển theo hồ sơ năng lực kết hợp phỏng vấn (diện 1.3) không?",
        "question_type": "negation",
        "admission_year": 2026,
        "gold_answer": "Không. Quy định nêu rõ không xét đối với thí sinh tốt nghiệp hệ Giáo dục thường xuyên.",
        "gold_label": "contradicted",
        "version_scope": "quy định XTTN 2026",
        "difficulty": "medium",
        "evidence": [("HUST-2026-XTTN", "Thí sinh tốt nghiệp THPT cùng năm xét tuyển (không xét đối với thí sinh tốt nghiệp hệ Giáo dục thường xuyên)")],
    },
    {
        "id": "Q016",
        "question": "Theo quy định xét tuyển tài năng năm 2026, điểm hồ sơ năng lực (HSNL) tối đa gồm những thành phần nào?",
        "question_type": "numeric",
        "admission_year": 2026,
        "gold_answer": "Tối đa 100 điểm, gồm điểm tư duy (tối đa 40), điểm thành tích (tối đa 50) và điểm thưởng (tối đa 10).",
        "gold_label": "entailed",
        "version_scope": "quy định XTTN 2026",
        "difficulty": "medium",
        "evidence": [
            ("HUST-2026-XTTN", "Điểm hồ sơ năng lực (HSNL) của thí sinh được tính như sau (tối đa 100 điểm):"),
            ("HUST-2026-XTTN", "- Điểm tư duy tối đa 40 điểm - Điểm thành tích tối đa 50 điểm - Điểm thưởng tối đa 10 điểm"),
        ],
    },
    {
        "id": "Q017",
        "question": "Trong hồ sơ năng lực diện 1.3 năm 2026, điểm tư duy được tính từ điểm TSA theo công thức nào?",
        "question_type": "numeric",
        "admission_year": 2026,
        "gold_answer": "Điểm tư duy = điểm TSA x 40/60.",
        "gold_label": "entailed",
        "version_scope": "quy định XTTN 2026",
        "difficulty": "medium",
        "evidence": [("HUST-2026-XTTN", "Điểm tư duy được tính dựa trên điểm thi Đánh giá tư duy (TSA) còn giá trị của thí sinh và được tính theo công thức là điểm TSA x 40/60.")],
    },
    {
        "id": "Q018",
        "question": "Theo thông tin tuyển sinh năm 2026 của HUST, thí sinh không sử dụng quyền được tuyển thẳng (diện 1.1) có được ưu tiên khi xét tuyển tài năng theo hình thức hồ sơ năng lực và phỏng vấn không?",
        "question_type": "condition",
        "admission_year": 2026,
        "gold_answer": "Có, nếu thí sinh đăng ký xét tuyển theo hình thức xét hồ sơ năng lực và phỏng vấn.",
        "gold_label": "entailed",
        "version_scope": "thông tin tuyển sinh 2026",
        "difficulty": "medium",
        "evidence": [("HUST-2026-TTTS", "Thí sinh không sử dụng quyền được tuyển thẳng (diện 1.1) sẽ được ưu tiên khi xét tuyển tài năng theo hình thức xét hồ sơ năng lực và phỏng vấn (nếu đăng ký).")],
    },
    {
        "id": "Q019",
        "question": "Theo thông tin tuyển sinh năm 2026 của HUST, kết quả kỳ thi Đánh giá tư duy (ĐGTD) của năm nào được sử dụng để xét tuyển?",
        "question_type": "version",
        "admission_year": 2026,
        "gold_answer": "Kết quả ĐGTD năm 2025 và năm 2026.",
        "gold_label": "entailed",
        "version_scope": "thông tin tuyển sinh 2026",
        "counterfactual_group": "tsa_year_acceptance",
        "difficulty": "easy",
        "evidence": [("HUST-2026-TTTS", "Phương thức xét tuyển dựa theo kết quả bài thi đánh giá tư duy (ĐGTD) năm 2025 và năm 2026;")],
    },
    {
        "id": "Q020",
        "question": "Theo thông tin tuyển sinh năm 2026, phương thức xét tuyển dựa trên kết quả thi tốt nghiệp THPT sử dụng bao nhiêu tổ hợp, gồm những tổ hợp nào?",
        "question_type": "numeric",
        "admission_year": 2026,
        "gold_answer": "8 tổ hợp: K01, A00, A01, B00, D01, D04, D07 và DD2.",
        "gold_label": "entailed",
        "version_scope": "thông tin tuyển sinh 2026",
        "counterfactual_group": "thpt_combinations",
        "difficulty": "medium",
        "evidence": [("HUST-2026-TTTS", "Gồm 8 tổ hợp xét tuyển bao gồm: K01, A00, A01, B00, D01, D04, D07 và DD2")],
    },
    {
        "id": "Q021",
        "question": "Năm 2026, chương trình liên kết đào tạo quốc tế TROY-IT và FL2 yêu cầu chứng chỉ IELTS (academic) tối thiểu bao nhiêu?",
        "question_type": "version",
        "admission_year": 2026,
        "gold_answer": "IELTS (academic) đạt 5.5 trở lên.",
        "gold_label": "entailed",
        "version_scope": "thông tin tuyển sinh 2026",
        "counterfactual_group": "intl_language",
        "difficulty": "medium",
        "evidence": [("HUST-2026-TTTS", "Đối với thí sinh đăng ký xét tuyển vào các chương trình liên kết đào tạo quốc tế bao gồm TROY-IT và FL2 (Tiếng Anh chuyên nghiệp quốc tế), ngoài các điều kiện cần thiết (theo các phương thức tuyển sinh), thí sinh cần đáp ứng điều kiện về trình độ tiếng Anh là có chứng chỉ IELTS (academic) đạt 5.5 trở lên.")],
    },
    {
        "id": "Q022",
        "question": "Theo Quy chế tuyển sinh đại học năm 2026 của HUST, thí sinh muốn xét tuyển theo phương thức sử dụng kết quả kỳ thi tốt nghiệp THPT phải làm gì về việc đăng ký dự thi?",
        "question_type": "condition",
        "admission_year": 2026,
        "gold_answer": "Phải đăng ký dự thi các môn học để có thể tạo thành tối thiểu 1 tổ hợp xét tuyển của HUST.",
        "gold_label": "entailed",
        "version_scope": "quy chế 2026",
        "difficulty": "medium",
        "evidence": [("HUST-2026-QC", "Thí sinh muốn xét tuyển theo phương thức sử dụng kết quả Kỳ thi tốt nghiệp THPT thì phải đăng ký dự thi các môn học để có thể tạo thành tối thiểu 1 trong các tổ hợp xét tuyển của ĐHBK Hà Nội.")],
    },
    {
        "id": "Q023",
        "question": "Theo Quy chế tuyển sinh năm 2026 của HUST, thí sinh không xác nhận nhập học trong thời hạn quy định và không có lý do chính đáng thì bị coi là gì?",
        "question_type": "negation",
        "admission_year": 2026,
        "gold_answer": "Bị coi như thí sinh từ chối nhập học.",
        "gold_label": "entailed",
        "version_scope": "quy chế 2026",
        "difficulty": "easy",
        "evidence": [("HUST-2026-QC", "Đối với những thí sinh không xác nhận nhập học trong thời hạn quy định, nếu không có lý do chính đáng thì coi như thí sinh từ chối nhập học.")],
    },
    {
        "id": "Q024",
        "question": "Theo Quy chế tuyển sinh năm 2026 của HUST, thí sinh đã có giấy báo trúng tuyển được bảo lưu kết quả trúng tuyển trong những trường hợp nào?",
        "question_type": "condition",
        "admission_year": 2026,
        "gold_answer": "Hai nhóm trường hợp: (a) đi nghĩa vụ quân sự, công an nhân dân hoặc thanh niên xung phong tập trung ngay trong năm trúng tuyển theo quyết định/lệnh của cơ quan có thẩm quyền; (b) bị bệnh nặng hoặc tai nạn nghiêm trọng không thể nhập học đúng hạn, có hồ sơ y tế và xác nhận của cơ quan y tế có thẩm quyền.",
        "gold_label": "entailed",
        "version_scope": "quy chế 2026",
        "difficulty": "medium",
        "evidence": [
            ("HUST-2026-QC", "Đi nghĩa vụ quân sự, công an nhân dân hoặc đi thanh niên xung phong tập trung ngay trong năm trúng tuyển theo quyết định hoặc lệnh của cơ quan có thẩm quyền;"),
            ("HUST-2026-QC", "Bị bệnh nặng hoặc bị tai nạn nghiêm trọng không thể nhập học đúng hạn, có hồ sơ y tế và xác nhận của cơ quan y tế có thẩm quyền."),
        ],
    },
    {
        "id": "Q025",
        "question": "Theo Quy chế tuyển sinh năm 2026 của HUST, thời gian bảo lưu kết quả trúng tuyển tối đa đối với trường hợp bị bệnh nặng hoặc tai nạn nghiêm trọng là bao lâu?",
        "question_type": "numeric",
        "admission_year": 2026,
        "gold_answer": "Không quá 2 năm; các trường hợp đặc biệt do Giám đốc đại học quyết định.",
        "gold_label": "entailed",
        "version_scope": "quy chế 2026",
        "difficulty": "medium",
        "evidence": [("HUST-2026-QC", "Diện quy định tại điểm b khoản 1 Điều này: không quá 2 năm. Các trường hợp đặc biệt do Giám đốc đại học quyết định.")],
    },
    {
        "id": "Q026",
        "question": "Theo Phương án tuyển sinh dự kiến năm 2027 của HUST, mức học phí đối với chương trình Cử nhân là bao nhiêu?",
        "question_type": "missing_info",
        "admission_year": 2027,
        "gold_answer": "Không đủ dữ kiện: Phương án 2027 không nêu mức học phí; cần văn bản học phí riêng.",
        "gold_label": "insufficient",
        "version_scope": "phương án dự kiến 2027",
        "difficulty": "medium",
        "evidence": [],
        "notes": "Kiểm tra rằng hệ thống không lấy học phí từ tài liệu năm 2026 để trả lời cho năm 2027.",
    },
    {
        "id": "Q027",
        "question": "Theo phương án 2027, tổ hợp A02 có nằm trong các tổ hợp xét tuyển theo điểm thi tốt nghiệp THPT không?",
        "question_type": "version",
        "admission_year": 2027,
        "gold_answer": "Không. Danh sách 8 tổ hợp năm 2027 là K01, A00, A01, B00, D01, D04, D07 và DD2.",
        "gold_label": "contradicted",
        "version_scope": "phương án dự kiến 2027",
        "counterfactual_group": "thpt_combinations",
        "difficulty": "easy",
        "evidence": [("HUST-2027-PLAN", "Tổ hợp xét tuyển: Gồm 8 tổ hợp xét tuyển và môn chính sau: K01, A00, A01, B00, D01, D04, D07 và DD2.")],
    },
    {
        "id": "Q028",
        "question": "Năm 2026, xét tuyển bằng chứng chỉ SAT thuộc diện nào trong phương thức xét tuyển tài năng (XTTN) của HUST?",
        "question_type": "lookup",
        "admission_year": 2026,
        "gold_answer": "Thuộc diện 1.2 — xét tuyển theo chứng chỉ quốc tế.",
        "gold_label": "entailed",
        "version_scope": "quy định XTTN 2026",
        "difficulty": "easy",
        "evidence": [("HUST-2026-XTTN", "Xét tuyển theo chứng chỉ quốc tế bao gồm các chứng chỉ SAT, ACT, A-Level, AP và IB (sau đây gọi tắt là XTTN diện 1.2);")],
    },
    {
        "id": "Q029",
        "question": "Theo Quy chế tuyển sinh năm 2026 của HUST, điều kiện dự tuyển đối với phương thức sử dụng kết quả thi tốt nghiệp THPT được quy định chung là gì?",
        "question_type": "condition",
        "admission_year": 2026,
        "gold_answer": "Thí sinh đã tốt nghiệp THPT và đạt ngưỡng điểm nhận hồ sơ ĐKXT do HUST quy định, được công bố công khai trên trang thông tin tuyển sinh trước thời điểm ĐKXT.",
        "gold_label": "entailed",
        "version_scope": "quy chế 2026",
        "difficulty": "medium",
        "evidence": [("HUST-2026-QC", "Thí sinh đã tốt nghiệp THPT, đạt ngưỡng điểm nhận hồ sơ ĐKXT do ĐHBK Hà Nội quy định, được công bố công khai trên trang thông tin tuyển sinh của Đại học trước thời điểm ĐKXT.")],
    },
    {
        "id": "Q030",
        "question": "Theo Quy chế tuyển sinh năm 2026 của HUST, thí sinh diện 1.3 sau khi đạt yêu cầu về điểm hồ sơ năng lực có phải tiếp tục tham dự phỏng vấn không?",
        "question_type": "condition",
        "admission_year": 2026,
        "gold_answer": "Có. Thí sinh phải tiếp tục tham dự phỏng vấn đánh giá năng lực để kết thúc quá trình xét tuyển.",
        "gold_label": "entailed",
        "version_scope": "quy chế 2026",
        "difficulty": "medium",
        "evidence": [("HUST-2026-QC", "Thí sinh đạt yêu cầu về điểm hồ sơ năng lực theo quy định của Đại học được tiếp tục tham dự phỏng vấn đánh giá năng lực để kết thúc quá trình xét tuyển;")],
    },
    {
        "id": "Q031",
        "question": "Theo thông tin tuyển sinh năm 2025 của HUST, phương thức xét tuyển dựa trên kết quả thi tốt nghiệp THPT sử dụng những tổ hợp nào?",
        "question_type": "version",
        "admission_year": 2025,
        "gold_answer": "10 tổ hợp cũ A00, A01, A02, B00, D01, D04, D07, D26, D28, D29 và bổ sung tổ hợp mới K01.",
        "gold_label": "entailed",
        "version_scope": "thông tin tuyển sinh 2025",
        "counterfactual_group": "thpt_combinations",
        "difficulty": "medium",
        "evidence": [
            ("HUST-2025-TTTS", "Sử dụng 10 tổ hợp xét tuyển và môn chính theo các năm trước bao gồm: A00, A01, A02, B00, D01, D04, D07, D26, D28 và D29 (các ngành khác nhau sử dụng các tổ hợp khác nhau);"),
            ("HUST-2025-TTTS", "Bổ sung 01 tổ hợp mới K01 bao gồm các môn: Toán, Ngữ văn, Lý/Hóa/Sinh/Tin."),
        ],
    },
    {
        "id": "Q032",
        "question": "Theo thông tin tuyển sinh năm 2025 của HUST, chương trình liên kết đào tạo quốc tế TROY-BA, TROY-IT và FL2 yêu cầu điều kiện tiếng Anh nào?",
        "question_type": "version",
        "admission_year": 2025,
        "gold_answer": "Một trong hai: VSTEP trình độ B2 trở lên hoặc IELTS (academic) từ 5.5 trở lên hoặc tương đương.",
        "gold_label": "entailed",
        "version_scope": "thông tin tuyển sinh 2025",
        "counterfactual_group": "intl_language",
        "difficulty": "medium",
        "evidence": [("HUST-2025-TTTS", "Đối với thí sinh đăng ký xét tuyển vào các chương trình liên kết đào tạo quốc tế bao gồm TROY-BA, TROY-IT, FL2 (Tiếng Anh chuyên nghiệp quốc tế), ngoài các điều kiện cần thiết (theo các phương thức tuyển sinh), thí sinh cần có một trong những điều kiện về trình độ tiếng Anh như sau: + Có chứng chỉ tiếng Anh VSTEP trình độ B2 trở lên; + Có chứng chỉ IELTS (academic) đạt 5.5 trở lên hoặc tương đương.")],
    },
    {
        "id": "Q033",
        "question": "Theo thông tin tuyển sinh năm 2025 của HUST, kết quả kỳ thi Đánh giá tư duy (ĐGTD) của những năm nào được sử dụng để xét tuyển?",
        "question_type": "version",
        "admission_year": 2025,
        "gold_answer": "ĐGTD năm 2024 và năm 2025.",
        "gold_label": "entailed",
        "version_scope": "thông tin tuyển sinh 2025",
        "counterfactual_group": "tsa_year_acceptance",
        "difficulty": "easy",
        "evidence": [("HUST-2025-TTTS", "Phương thức xét tuyển dựa theo kết quả bài thi đánh giá tư duy (ĐGTD) năm 2024 và năm 2025;")],
    },
]

OUT = ROOT / "eval" / "questions.jsonl"
rows = []
for item in ITEMS:
    evidence = []
    for doc_id, quote in item["evidence"]:
        page = find_page(doc_id, quote)
        evidence.append(
            {
                "doc_id": doc_id,
                "page": page,
                "quote": quote,
                "source_url": SOURCES[doc_id],
            }
        )
    row = {
        "id": item["id"],
        "question": item["question"],
        "question_type": item["question_type"],
        "admission_year": item["admission_year"],
        "target_school": "HUST",
        "gold_answer": item["gold_answer"],
        "gold_label": item["gold_label"],
        "gold_evidence": evidence,
        "version_scope": item.get("version_scope"),
        "counterfactual_group": item.get("counterfactual_group"),
        "difficulty": item.get("difficulty", "medium"),
        "notes": item.get("notes", ""),
        "status": "seed_v0_author_verified_need_second_review",
    }
    rows.append(row)

OUT.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
print(f"Wrote {len(rows)} questions to {OUT}")
