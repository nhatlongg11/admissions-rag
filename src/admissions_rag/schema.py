"""Pydantic schema for a constraint extracted from admission-rule documents.

`source_span` is a character span into the normalized source text, stored as
half-open [start, end). Keep `evidence_quote` verbatim so the span can be
verified later.
"""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict

DocType = Literal[
    "quy_che",
    "quy_dinh",
    "thong_tu",
    "de_an",
    "thong_tin",
    "quyet_dinh",
    "thong_bao",
    "huong_dan",
]
Topic = Literal[
    "dieu_kien",
    "uu_tien",
    "chi_tieu",
    "phuong_thuc",
    "diem",
    "ho_so",
    "thoi_gian",
    "khac",
]
Kind = Literal["condition", "exception", "negation", "numeric", "temporal", "rule"]
Polarity = Literal["affirm", "negate"]


class Constraint(BaseModel):
    """One atomic rule/constraint extracted from an official admission document."""

    model_config = ConfigDict(extra="forbid")

    id: str
    doc_id: str
    doc_type: DocType
    issuing_body: str
    admission_year: int
    version: str
    effective_from: str
    effective_to: Optional[str] = None
    article: Optional[str] = None
    topic: Topic
    kind: Kind
    condition_text: Optional[str] = None
    exception_text: Optional[str] = None
    polarity: Polarity
    value_before: Optional[str] = None
    value_after: Optional[str] = None
    supersedes: list[str] = []
    source_url: str
    source_span: tuple[int, int]
    evidence_quote: str
