from __future__ import annotations

from admissions_rag.candidate_verifier_v3 import numeric_tokens, numbers_grounded, verify_candidate_v3


def pred(answer, verdict="entailed", valid=True, ids=None):
    return {
        "valid_json": valid,
        "verdict": verdict,
        "answer": answer,
        "evidence_ids": ids or [],
        "missing": [],
        "year": 2026,
    }


def evidence(text="Bằng chứng có 500.000 đồng."):
    return [{"text": text, "doc_id": "d", "page": 1, "admission_year": 2026}]


def test_v3_rescue_requires_grounded_alt():
    base = pred("Không đủ thông tin", verdict="insufficient")
    alt = pred("Phí là 400.000 đồng", ids=["E1"])
    result = verify_candidate_v3("Phí là bao nhiêu?", 2026, base, alt, evidence())
    assert result["source"] == "7b"
    assert result["final"]["verdict"] == "insufficient"


def test_v3_rescue_selects_grounded_alt():
    base = pred("Không đủ thông tin", verdict="insufficient")
    alt = pred("Phí là 500.000 đồng", ids=["E1"])
    result = verify_candidate_v3("Phí là bao nhiêu?", 2026, base, alt, evidence())
    assert result["source"] == "3b"
    assert result["diagnostics"]["trigger"] == "false_abstention_rescue"


def test_v3_count_question_needs_actual_number():
    base = pred("Không đủ thông tin", verdict="insufficient")
    alt = pred("Theo Table 1, có các chương trình.", ids=["E1"])
    result = verify_candidate_v3("Có bao nhiêu chương trình?", 2026, base, alt, evidence("Table 1; 18 chương trình"))
    assert result["source"] == "7b"
    alt2 = pred("Có 18 chương trình.", ids=["E1"])
    result2 = verify_candidate_v3("Có bao nhiêu chương trình?", 2026, base, alt2, evidence("Table 1; 18 chương trình"))
    assert result2["source"] == "3b"


def test_v3_dangling_list_and_polarity_guard():
    base = pred("Có điều kiện A hoặc;", ids=["E1"])
    alt = pred("Có điều kiện A hoặc B.", ids=["E1"])
    result = verify_candidate_v3("Điều kiện là gì?", 2026, base, alt, evidence("A, B"))
    assert result["source"] == "3b"
    assert result["diagnostics"]["trigger"] == "dangling_list_completion"

    yesno = pred("Tổ hợp A02 không nằm trong danh sách.", ids=["E1"])
    result2 = verify_candidate_v3("A02 có nằm trong danh sách không?", 2026, yesno, pred("Khác"), evidence("A02 không nằm"))
    assert result2["final"]["verdict"] == "contradicted"
    assert result2["diagnostics"]["polarity_guard"] is True


def test_v3_number_grounding_uses_whole_tokens_not_substrings():
    assert numbers_grounded("5", ["Năm 2025 có 5 chỉ tiêu."])
    assert not numbers_grounded("5", ["Năm 2025 có 20 chỉ tiêu."])
    assert numbers_grounded("25", ["Năm 2025 có 25 chỉ tiêu."])


def test_v3_polarity_guard_does_not_flip_a_quantifier_negation():
    # "không quá 5" affirms an upper bound; it is not a "Không" answer.
    base = pred("Thí sinh được đăng ký không quá 5 nguyện vọng.", ids=["E1"])
    result = verify_candidate_v3(
        "Thí sinh có được đăng ký không quá 5 nguyện vọng không?",
        2026,
        base,
        pred("Khác"),
        evidence("Thí sinh được đăng ký không quá 5 nguyện vọng."),
    )
    assert result["final"]["verdict"] == "entailed"
    assert result["diagnostics"]["polarity_guard"] is False


def test_v3_polarity_guard_catches_direct_predicate_negation():
    # Non-leading "không" can still be a direct denial when it negates the question predicate.
    base = pred("Nhằm đánh giá hiểu biết xã hội, không kiểm tra kiến thức học tập.", ids=["E1"])
    result = verify_candidate_v3(
        "Nội dung phỏng vấn có kiểm tra kiến thức học tập của thí sinh không?",
        2026,
        base,
        pred("Khác"),
        evidence("Không kiểm tra kiến thức học tập."),
    )
    assert result["final"]["verdict"] == "contradicted"
    assert result["diagnostics"]["polarity_guard"] is True


def test_v3_polarity_guard_never_flips_an_affirmative_opening():
    # "Có, nhưng không ..." is an affirmative answer with a later exception,
    # not a negative answer.  The "không" belongs to a subordinate clause.
    base = pred("Có, nhưng không được đăng ký nhiều nguyện vọng trùng nhau.", ids=["E1"])
    result = verify_candidate_v3(
        "Thí sinh có được đăng ký nhiều nguyện vọng không?",
        2026,
        base,
        pred("Khác"),
        evidence("Có, nhưng không được đăng ký nhiều nguyện vọng trùng nhau."),
    )
    assert result["final"]["verdict"] == "entailed"
    assert result["diagnostics"]["polarity_guard"] is False


def test_v3_number_grounding_keeps_multiple_separators_in_one_token():
    assert numeric_tokens("1.500.000 đồng") == ["1.500.000"]
    assert numeric_tokens("12,34%") == ["12,34"]
    assert numbers_grounded("1.500.000", ["Mức tối đa 1.500.000 đồng."])
    assert not numbers_grounded("1.500.000", ["Mức tối đa 1.500 đồng."])
