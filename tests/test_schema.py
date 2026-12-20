from __future__ import annotations

import pytest
from pydantic import ValidationError

from admissions_rag.schema import Constraint


def make_constraint(**overrides):
    data = {
        "id": "C0001",
        "doc_id": "MOET-TT-08-2022",
        "doc_type": "thong_tu",
        "issuing_body": "Bộ GD&ĐT",
        "admission_year": 2026,
        "version": "gốc",
        "effective_from": "2022-06-06",
        "effective_to": None,
        "article": "Điều 1",
        "topic": "dieu_kien",
        "kind": "condition",
        "condition_text": "Thí sinh đáp ứng điều kiện A",
        "exception_text": None,
        "polarity": "affirm",
        "value_before": None,
        "value_after": None,
        "supersedes": [],
        "source_url": "https://example.invalid/doc",
        "source_span": (10, 80),
        "evidence_quote": "Thí sinh đáp ứng điều kiện A được hưởng quyền lợi B.",
    }
    data.update(overrides)
    return Constraint(**data)


def test_valid_constraint():
    c = make_constraint()
    assert c.id == "C0001"
    assert c.admission_year == 2026
    assert c.source_span == (10, 80)


def test_extra_fields_are_rejected():
    with pytest.raises(ValidationError):
        make_constraint(unexpected_field="should fail")


def test_invalid_kind_is_rejected():
    with pytest.raises(ValidationError):
        make_constraint(kind="unknown")


def test_negated_constraint_is_allowed():
    c = make_constraint(kind="negation", polarity="negate", condition_text=None,
                        evidence_quote="Quy định này không áp dụng đối với đối tượng A.")
    assert c.polarity == "negate"
