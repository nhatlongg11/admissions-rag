"""Download admission sources, extract text and build clause-aware-ish chunks.

v0 chunking is deliberately simple and transparent: each PDF page is split into
paragraph blocks, then blocks are packed into chunks of at most `max_chars`.
Chunks never cross page boundaries so citations can always point to a page.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

import pymupdf
import requests

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = ROOT / "data" / "sources_manifest.json"
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
CHUNKS_PATH = PROCESSED_DIR / "chunks.jsonl"
SOURCES_CSV = ROOT / "eval" / "sources.csv"
HEADERS = {"User-Agent": "Mozilla/5.0 (research ingestion; local use)"}


def load_manifest(path: Path = MANIFEST_PATH) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8"))


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\u00a0", " ").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def collapse_block(block: str) -> str:
    return re.sub(r"\s+", " ", block).strip()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_raw(rec: dict[str, Any]) -> Path:
    path = RAW_DIR / f"{rec['doc_id']}.pdf"
    if not path.exists() or path.stat().st_size < 1000:
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        resp = requests.get(rec["source_url"], headers=HEADERS, timeout=90)
        resp.raise_for_status()
        path.write_bytes(resp.content)
    rec["_fetched_at"] = dt.datetime.fromtimestamp(
        path.stat().st_mtime, tz=dt.timezone.utc
    ).isoformat()
    rec["_sha256"] = sha256_file(path)
    return path


def extract_pdf_pages(path: Path) -> list[tuple[int, str]]:
    doc = pymupdf.open(path)
    try:
        return [(i + 1, normalize_text(page.get_text("text"))) for i, page in enumerate(doc)]
    finally:
        doc.close()


def paragraph_blocks(text: str) -> list[str]:
    blocks = [collapse_block(b) for b in re.split(r"\n\s*\n", text) if b.strip()]
    # Some PDFs have almost no blank lines: fall back to line-based blocks.
    if len(blocks) <= 1:
        blocks = [collapse_block(line) for line in text.splitlines() if line.strip()]
    return blocks


def split_long_block(block: str, max_chars: int) -> list[str]:
    if len(block) <= max_chars:
        return [block]
    sentences = re.split(r"(?<=[.;:!?])\s+", block)
    out: list[str] = []
    cur = ""
    for sent in sentences:
        if cur and len(cur) + 1 + len(sent) > max_chars:
            out.append(cur.strip())
            cur = sent
        else:
            cur = f"{cur} {sent}".strip()
    if cur:
        out.append(cur.strip())
    return out


def chunk_page(page_no: int, text: str, max_chars: int = 1100, overlap_chars: int = 250) -> list[str]:
    blocks: list[str] = []
    for block in paragraph_blocks(text):
        blocks.extend(split_long_block(block, max_chars))

    chunks: list[str] = []
    current: list[str] = []
    current_len = 0
    for block in blocks:
        extra = len(block) + (1 if current else 0)
        if current and current_len + extra > max_chars:
            chunks.append(" ".join(current))
            # Keep the last small block as an overlap when it is short.
            overlap = current[-1] if len(current[-1]) <= 250 else ""
            current = [overlap] if overlap else []
            current_len = len(overlap)
        current.append(block)
        current_len += len(block) + (1 if len(current) > 1 else 0)
    if current:
        chunks.append(" ".join(current))
    chunks = [c for c in chunks if c.strip()]

    # Add a character-level overlap between consecutive chunks so clauses/bullets
    # cut at a chunk boundary remain visible in the next chunk.
    if overlap_chars > 0 and len(chunks) > 1:
        out = [chunks[0]]
        for prev, cur in zip(chunks, chunks[1:]):
            tail = prev[-overlap_chars:] if len(prev) > overlap_chars else prev
            cut = tail.find(" ")
            if cut != -1:
                tail = tail[cut + 1 :]
            tail = tail.strip()
            out.append((tail + " " + cur).strip() if tail else cur)
        chunks = out
    return chunks


def apply_table_context(chunks: list[dict[str, Any]], overlap_chars: int = 500) -> list[dict[str, Any]]:
    """Carry a table caption/context from the previous page into continuation rows.

    Tables in the HUST regulations often start at the bottom of one page and continue
    on the next page without repeating the caption ("Bảng 1...", "STT Môn đạt giải...").
    Without that context, a row such as "Hóa học ... gồm 18 chương trình" is hard to
    retrieve for questions mentioning the exam/HSG terms. When the previous page's
    last chunk contains a table caption and the first chunk of the next page contains
    "STT", we prepend the previous chunk's tail to the continuation chunks on that page.
    """
    out: list[dict[str, Any]] = []
    prev_last_text: str | None = None
    prev_doc: str | None = None
    i = 0
    while i < len(chunks):
        doc_id = chunks[i]["doc_id"]
        page_no = chunks[i]["page"]
        page_chunks: list[dict[str, Any]] = []
        while i < len(chunks) and chunks[i]["doc_id"] == doc_id and chunks[i]["page"] == page_no:
            page_chunks.append(chunks[i])
            i += 1
        context: str | None = None
        if (
            prev_doc == doc_id
            and prev_last_text
            and "Bảng" in prev_last_text
            and "STT" in page_chunks[0]["text"]
        ):
            if len(prev_last_text) > overlap_chars:
                tail = prev_last_text[-overlap_chars:]
                cut = tail.find(" ")
                if cut != -1:
                    tail = tail[cut + 1 :]
            else:
                tail = prev_last_text
            context = tail.strip()
        for chunk in page_chunks:
            updated = dict(chunk)
            if context and ("STT" in updated["text"] or "Nhóm ngành" in updated["text"]):
                updated["text"] = (context + " " + updated["text"]).strip()
            out.append(updated)
        prev_last_text = out[-1]["text"]
        prev_doc = doc_id
    return out


def build_corpus(
    max_chars: int = 1100, overlap_chars: int = 250, table_context_chars: int = 500
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    manifest = load_manifest()
    all_chunks: list[dict[str, Any]] = []
    docs_out: list[dict[str, Any]] = []
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for rec in manifest:
        if rec.get("ingest", True) is False:
            docs_out.append({**rec, "ingested": False, "note": "skipped by manifest"})
            continue
        path = ensure_raw(rec)
        pages = extract_pdf_pages(path)
        n_chars = sum(len(t) for _, t in pages)
        doc_chunks: list[dict[str, Any]] = []
        for page_no, page_text in pages:
            if not page_text:
                continue
            for idx, chunk_text in enumerate(
                chunk_page(page_no, page_text, max_chars=max_chars, overlap_chars=overlap_chars), 1
            ):
                chunk = {
                    "chunk_id": f"{rec['doc_id']}-p{page_no:03d}-c{idx:02d}",
                    "doc_id": rec["doc_id"],
                    "title": rec["title"],
                    "doc_type": rec["doc_type"],
                    "issuing_body": rec["issuing_body"],
                    "admission_year": rec["admission_year"],
                    "version": rec["version"],
                    "effective_from": rec.get("effective_from"),
                    "source_url": rec["source_url"],
                    "status": rec.get("status", ""),
                    "page": page_no,
                    "chunk_index": idx,
                    "text": chunk_text,
                }
                doc_chunks.append(chunk)
        all_chunks.extend(doc_chunks)
        docs_out.append(
            {
                **rec,
                "ingested": True,
                "pages": len(pages),
                "chars": n_chars,
                "chunks": len(doc_chunks),
                "sha256": rec["_sha256"],
                "fetched_at": rec["_fetched_at"],
                "local_file": str(path.relative_to(ROOT)),
            }
        )
        (PROCESSED_DIR / f"{rec['doc_id']}.txt").write_text(
            "\n\n".join(f"=== PAGE {page_no} ===\n{page_text}" for page_no, page_text in pages),
            encoding="utf-8",
        )
        print(f"{rec['doc_id']}: {len(pages)} pages, {n_chars:,} chars, {len(doc_chunks)} chunks")
    all_chunks = apply_table_context(all_chunks, overlap_chars=table_context_chars)
    CHUNKS_PATH.write_text(
        "\n".join(json.dumps(c, ensure_ascii=False) for c in all_chunks) + "\n",
        encoding="utf-8",
    )
    (PROCESSED_DIR / "documents.json").write_text(
        json.dumps(docs_out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    write_sources_csv(docs_out)
    return all_chunks, docs_out


def write_sources_csv(docs: list[dict[str, Any]]) -> None:
    fields = [
        "doc_id", "title", "doc_type", "issuing_body", "admission_year",
        "effective_from", "effective_to", "version", "source_url", "fetched_at",
        "content_hash", "language", "status", "local_file", "notes",
    ]
    with SOURCES_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for d in docs:
            writer.writerow(
                {
                    "doc_id": d.get("doc_id", ""),
                    "title": d.get("title", ""),
                    "doc_type": d.get("doc_type", ""),
                    "issuing_body": d.get("issuing_body", ""),
                    "admission_year": d.get("admission_year", ""),
                    "effective_from": d.get("effective_from", ""),
                    "effective_to": d.get("effective_to") or "",
                    "version": d.get("version", ""),
                    "source_url": d.get("source_url", ""),
                    "fetched_at": d.get("fetched_at", ""),
                    "content_hash": d.get("sha256", ""),
                    "language": "vi",
                    "status": d.get("status", ""),
                    "local_file": d.get("local_file", ""),
                    "notes": d.get("notes", ""),
                }
            )


if __name__ == "__main__":
    chunks, docs = build_corpus()
    print(f"TOTAL chunks={len(chunks)} docs={len(docs)}")
