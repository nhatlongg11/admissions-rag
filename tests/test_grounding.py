from __future__ import annotations

from admissions_rag.answer import AnswerOut, check_grounding


def _answer(**overrides):
    data = {
        "verdict": "entailed",
        "answer": "9.500 sinh viên",
        "evidence_ids": ["E1"],
        "missing": [],
        "year": 2027,
    }
    data.update(overrides)
    return AnswerOut.model_validate(data)


def test_grounding_accepts_number_in_evidence():
    results = [{"text": "Tổng chỉ tiêu dự kiến: 9.500 sinh viên"}]
    warnings = check_grounding(_answer(), results)
    assert warnings == []


def test_grounding_warns_number_missing():
    results = [{"text": "Tổng chỉ tiêu dự kiến: 8.000 sinh viên"}]
    warnings = check_grounding(_answer(), results)
    assert warnings and "9.500" in warnings[0]


def test_grounding_ignores_unused_result():
    results = [
        {"text": "Tổng chỉ tiêu dự kiến: 8.000 sinh viên"},
        {"text": "Tổng chỉ tiêu dự kiến: 9.500 sinh viên"},
    ]
    warnings = check_grounding(_answer(evidence_ids=["E2"]), results)
    assert warnings == []


def test_grounding_ignores_year_context():
    results = [{"text": "Chỉ tiêu dự kiến: 9.500 sinh viên"}]
    warnings = check_grounding(_answer(answer="Năm 2027 có 9.500 sinh viên"), results)
    assert warnings == []
