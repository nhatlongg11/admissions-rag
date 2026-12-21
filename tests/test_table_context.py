from __future__ import annotations

from admissions_rag.ingest import apply_table_context


def _chunk(chunk_id: str, page: int, text: str) -> dict:
    return {"chunk_id": chunk_id, "doc_id": "DOC", "page": page, "text": text}


def test_table_context_crosses_page_without_touching_other_chunks():
    chunks = [
        _chunk("c1", 1, "Bảng 1. Quy định chọn chương trình xét tuyển thẳng theo HSG STT Môn đạt giải 1 Toán (gồm 64 chương trình)"),
        _chunk("c2", 2, "STT Môn đạt giải 2 Tin học (gồm 64 chương trình)"),
        _chunk("c3", 2, "Nhóm ngành Ngôn ngữ, Kinh tế quản lý gồm 14 chương trình sau:"),
        _chunk("c4", 2, "Một đoạn khác không phải bảng."),
        _chunk("c5", 3, "STT Môn đạt giải 3 Vật lý (gồm 64 chương trình)"),
        _chunk("c6", 3, "Một đoạn khác."),
    ]
    out = apply_table_context(chunks, overlap_chars=200)
    assert out[0]["text"] == chunks[0]["text"]
    assert out[1]["text"].startswith("Bảng 1.") or "Bảng 1." in out[1]["text"]
    assert "Bảng 1." in out[2]["text"]
    assert out[3]["text"] == chunks[3]["text"]
    # The previous page here ended with a non-table chunk, so no context is added.
    assert out[4]["text"] == chunks[4]["text"]
    assert out[5]["text"] == chunks[5]["text"]
