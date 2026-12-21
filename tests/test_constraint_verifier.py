from __future__ import annotations

from admissions_rag.constraint_verifier import extract_question_constraints, table_hints


def test_yes_no_and_open_question_detection():
    yes_no = extract_question_constraints("Tổ hợp A02 có nằm trong các tổ hợp không?", 2027)
    assert yes_no["is_yes_no"] is True
    assert yes_no["year"] == 2027
    open_q = extract_question_constraints("Chương trình yêu cầu những điều kiện nào?", 2027)
    assert open_q["is_yes_no"] is False
    assert open_q["asks_list"] is True
    assert open_q["asks_condition"] is True


def test_count_question_detection():
    c = extract_question_constraints("Năm 2026 có bao nhiêu chương trình tài năng?", 2026)
    assert c["asks_count"] is True
    assert "2026" in c["years_mentioned"]


def test_table_hints_extract_program_counts():
    results = [
        {"text": "4 Hóa học Nhóm ngành Hoá-Sinh-Thực phẩm-Môi trường gồm 18 chương trình sau: CH1..."},
        {"text": "Không có bảng."},
    ]
    hints = table_hints(results)
    assert hints and "18 chương trình" in hints[0]
