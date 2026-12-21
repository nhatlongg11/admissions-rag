from __future__ import annotations

import pytest

pytest.importorskip("torch")

from admissions_rag.nli_verifier import (  # noqa: E402
    dangling_answer,
    grounded_number_ratio,
    numbers_grounded,
    verify_candidate_v2,
)


class FakeScorer:
    def __init__(self, scores):
        self.scores = scores
        self.calls = []

    def max_support(self, answer, evidence_texts):
        self.calls.append(answer)
        for key, value in self.scores.items():
            if key in answer:
                return value
        return 0.0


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


def test_dangling_and_grounding_helpers():
    assert dangling_answer("Điều kiện A hoặc B hoặc;")
    assert not dangling_answer("Điều kiện A hoặc B.")
    assert grounded_number_ratio("Phí là 500.000 đồng", ["phí 500.000 đồng"]) == 1.0
    assert not numbers_grounded("Phí là 400.000 đồng", ["phí 500.000 đồng"])


def test_rescue_requires_grounded_alternative_and_base_support_check():
    base = pred("Không đủ thông tin", verdict="insufficient")
    alt = pred("Phí là 400.000 đồng", ids=["E1"])
    scorer = FakeScorer({"Phí": 0.9, "Không đủ": 0.1})
    result = verify_candidate_v2("Phí là bao nhiêu?", 2026, base, alt, evidence(), scorer)
    assert result["source"] == "7b"
    assert result["diagnostics"]["trigger"] is None
    assert scorer.calls == []


def test_false_abstention_rescue_uses_alt_and_base_scores():
    base = pred("Không đủ thông tin", verdict="insufficient")
    alt = pred("Phí là 500.000 đồng", ids=["E1"])
    scorer = FakeScorer({"Không đủ": 0.1, "Phí": 0.8})
    result = verify_candidate_v2("Phí là bao nhiêu?", 2026, base, alt, evidence(), scorer)
    assert result["source"] == "3b"
    assert result["diagnostics"]["trigger"] == "false_abstention_rescue"


def test_high_support_base_abstention_is_not_replaced():
    base = pred("Không đủ thông tin", verdict="insufficient")
    alt = pred("Phí là 500.000 đồng", ids=["E1"])
    scorer = FakeScorer({"Không đủ": 0.8, "Phí": 0.85})
    result = verify_candidate_v2("Phí là bao nhiêu?", 2026, base, alt, evidence(), scorer)
    assert result["source"] == "7b"


def test_dangling_open_answer_and_polarity_guard():
    base = pred("Có điều kiện A hoặc;", ids=["E1"])
    alt = pred("Có điều kiện A hoặc B.", ids=["E1"])
    scorer = FakeScorer({"Có điều kiện A": 0.7, "Có điều kiện A hoặc B": 0.8})
    result = verify_candidate_v2("Điều kiện là gì?", 2026, base, alt, evidence("A, B"), scorer)
    assert result["source"] == "3b"
    assert result["diagnostics"]["trigger"] == "dangling_list_completion"

    yesno = pred("Tổ hợp A02 không nằm trong danh sách.", ids=["E1"])
    result = verify_candidate_v2("A02 có nằm trong danh sách không?", 2026, yesno, pred("Khác"), evidence("A02 không nằm"), FakeScorer({}))
    assert result["final"]["verdict"] == "contradicted"
