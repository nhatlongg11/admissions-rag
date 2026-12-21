from __future__ import annotations

from admissions_rag.ingest import chunk_page


def test_chunk_page_adds_overlap_between_consecutive_chunks():
    sentence = "Thí sinh cần đáp ứng điều kiện ngoại ngữ và điểm trung bình từ 8,00 trở lên. "
    text = sentence * 10
    chunks = chunk_page(1, text, max_chars=260, overlap_chars=60)
    assert len(chunks) >= 2
    # Some suffix of chunk 1 should survive at the start of chunk 2.
    tail = chunks[0][-25:].strip()
    assert tail and tail in chunks[1]
