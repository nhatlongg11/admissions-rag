"""BM25 retrieval baseline over the processed admission corpus."""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Iterable

from rank_bm25 import BM25Okapi

from .ingest import CHUNKS_PATH, normalize_text


def strip_accents(text: str) -> str:
    text = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


def tokenize(text: str) -> list[str]:
    text = normalize_text(text).lower()
    tokens = re.findall(r"\w+", text, flags=re.UNICODE)
    tokens = [t for t in tokens if not t.startswith("_")]
    # Index both accented and accent-folded forms so diacritic-free queries work.
    folded = [strip_accents(t) for t in tokens]
    return tokens + folded


def load_chunks(path: Path = CHUNKS_PATH) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Run `python tools/build_corpus.py` first."
        )
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


class BM25Retriever:
    def __init__(self, chunks_path: Path = CHUNKS_PATH):
        self.chunks = load_chunks(chunks_path)
        self._corpus = [tokenize(f"{c['title']} {c['text']}") for c in self.chunks]
        self.bm25 = BM25Okapi(self._corpus)

    def search(
        self,
        query: str,
        top_k: int = 5,
        year: int | Iterable[int] | None = None,
        doc_ids: Iterable[str] | None = None,
    ) -> list[dict[str, Any]]:
        scores = self.bm25.get_scores(tokenize(query))
        years = None if year is None else ({year} if isinstance(year, int) else set(year))
        doc_filter = set(doc_ids) if doc_ids is not None else None
        ranked: list[tuple[float, int]] = []
        for i, chunk in enumerate(self.chunks):
            if years is not None and chunk["admission_year"] not in years:
                continue
            if doc_filter is not None and chunk["doc_id"] not in doc_filter:
                continue
            ranked.append((float(scores[i]), i))
        ranked.sort(key=lambda pair: pair[0], reverse=True)
        results = []
        for score, i in ranked[:top_k]:
            item = dict(self.chunks[i])
            item["score"] = score
            results.append(item)
        return results
