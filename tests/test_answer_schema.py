from __future__ import annotations

import pytest
from pydantic import ValidationError

from admissions_rag.answer import AnswerOut, validate_answer


def make(**overrides):
    data = {
        "verdict": "entailed",
        "answer": "9.500 sinh viên",
        "evidence_ids": ["E1"],
        "missing": [],
        "year": 2027,
    }
    data.update(overrides)
    return data


def test_valid_answer_schema():
    ans = AnswerOut.model_validate(make())
    assert ans.verdict == "entailed"
    assert ans.evidence_ids == ["E1"]


def test_invalid_verdict_is_rejected():
    with pytest.raises(ValidationError):
        AnswerOut.model_validate(make(verdict="enough"))


def test_entailed_requires_evidence():
    with pytest.raises(ValidationError):
        AnswerOut.model_validate(make(evidence_ids=[]))


def test_evidence_id_format_and_range():
    with pytest.raises(ValidationError):
        AnswerOut.model_validate(make(evidence_ids=["HUST-2027-PLAN"]))
    ok, err = validate_answer(make(), n_evidence=3)
    assert ok is not None and err is None
    bad, err = validate_answer(make(evidence_ids=["E4"]), n_evidence=3)
    assert bad is None and "E1..E3" in err


def test_empty_answer_is_rejected():
    with pytest.raises(ValidationError):
        AnswerOut.model_validate(make(answer=""))


def test_insufficient_answer_can_have_no_evidence():
    ans = AnswerOut.model_validate(make(verdict="insufficient", answer="Không đủ dữ kiện.", evidence_ids=[]))
    assert ans.verdict == "insufficient"
