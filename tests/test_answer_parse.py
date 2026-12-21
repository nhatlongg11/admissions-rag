from __future__ import annotations

from admissions_rag.answer import parse_json_response


def test_parse_fenced_json():
    raw = '```json\n{"verdict": "entailed", "answer": "9.500 sinh viên", "evidence_ids": ["E1"]}\n```'
    obj = parse_json_response(raw)
    assert obj is not None
    assert obj["verdict"] == "entailed"


def test_parse_plain_json_with_prefix_text():
    raw = 'Kết quả đây: {"verdict": "insufficient", "missing": ["năm"]}'
    obj = parse_json_response(raw)
    assert obj is not None
    assert obj["verdict"] == "insufficient"


def test_parse_invalid_returns_none():
    assert parse_json_response("not json at all") is None
