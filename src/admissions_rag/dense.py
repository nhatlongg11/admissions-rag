"""Dense retrieval with Ollama bge-m3 embeddings + RRF hybrid with BM25."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import requests

from .ingest import CHUNKS_PATH, normalize_text
from .retrieve import BM25Retriever, load_chunks

ROOT = Path(__file__).resolve().parents[2]
EMBEDDINGS_PATH = ROOT / "data" / "processed" / "chunk_embeddings_bge_m3.npy"
EMBEDDING_IDS_PATH = ROOT / "data" / "processed" / "chunk_embedding_ids_bge_m3.json"
OLLAMA_HOST = "http://localhost:11434"
EMBED_MODEL = "bge-m3"
BATCH_SIZE = 16


def embed_texts(texts: list[str], model: str = EMBED_MODEL, host: str = OLLAMA_HOST,
                batch_size: int = BATCH_SIZE, timeout: int = 180) -> np.ndarray:
    vectors: list[list[float]] = []
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        resp = requests.post(
            f"{host.rstrip('/')}/api/embed",
            json={"model": model, "input": batch},
            timeout=timeout,
        )
        resp.raise_for_status()
        data = resp.json().get("embeddings")
        if not data or len(data) != len(batch):
            raise ValueError(f"Ollama trả về {0 if not data else len(data)} embeddings cho {len(batch)} input")
        vectors.extend(data)
    return np.asarray(vectors, dtype=np.float32)


def build_embeddings(model: str = EMBED_MODEL, host: str = OLLAMA_HOST,
                     embeddings_path: Path = EMBEDDINGS_PATH,
                     ids_path: Path = EMBEDDING_IDS_PATH) -> int:
    chunks = load_chunks()
    texts = [f"{c['title']}\n{c['text']}" for c in chunks]
    vectors = embed_texts(texts, model=model, host=host)
    embeddings_path.parent.mkdir(parents=True, exist_ok=True)
    np.save(embeddings_path, vectors)
    ids_path.write_text(json.dumps([c["chunk_id"] for c in chunks], ensure_ascii=False, indent=2),
                        encoding="utf-8")
    return len(chunks)


class DenseRetriever:
    def __init__(self, chunks_path: Path = CHUNKS_PATH,
                 embeddings_path: Path = EMBEDDINGS_PATH,
                 ids_path: Path = EMBEDDING_IDS_PATH,
                 model: str = EMBED_MODEL, host: str = OLLAMA_HOST):
        self.chunks = load_chunks(chunks_path)
        if not embeddings_path.exists() or not ids_path.exists():
            raise FileNotFoundError(
                "Chưa có embeddings. Chạy: python tools\\build_embeddings.py"
            )
        self.vectors = np.load(embeddings_path).astype(np.float32)
        self.ids = json.loads(ids_path.read_text(encoding="utf-8"))
        if self.ids != [c["chunk_id"] for c in self.chunks]:
            raise ValueError("Embeddings không khớp chunks.jsonl; hãy chạy lại tools\\build_embeddings.py")
        norms = np.linalg.norm(self.vectors, axis=1, keepdims=True)
        self.vectors = self.vectors / np.clip(norms, 1e-9, None)
        self.model = model
        self.host = host

    def _embed_query(self, query: str) -> np.ndarray:
        vec = embed_texts([query], model=self.model, host=self.host)[0]
        norm = np.linalg.norm(vec)
        return vec / max(float(norm), 1e-9)

    def search(self, query: str, top_k: int = 5,
               year: int | Iterable[int] | None = None,
               doc_ids: Iterable[str] | None = None) -> list[dict[str, Any]]:
        q = self._embed_query(query)
        scores = self.vectors @ q
        years = None if year is None else ({year} if isinstance(year, int) else set(year))
        doc_filter = set(doc_ids) if doc_ids is not None else None
        ranked = []
        for i, chunk in enumerate(self.chunks):
            if years is not None and chunk["admission_year"] not in years:
                continue
            if doc_filter is not None and chunk["doc_id"] not in doc_filter:
                continue
            ranked.append((float(scores[i]), i))
        ranked.sort(key=lambda pair: pair[0], reverse=True)
        results = []
        for score, idx in ranked[:top_k]:
            item = dict(self.chunks[idx])
            item["score"] = score
            results.append(item)
        return results


class HybridRetriever:
    """Reciprocal-rank fusion (RRF) of BM25 and dense retrieval."""

    def __init__(self, rrf_k: int = 60):
        self.bm25 = BM25Retriever()
        self.dense = DenseRetriever()
        self.rrf_k = rrf_k

    def search(self, query: str, top_k: int = 5,
               year: int | Iterable[int] | None = None,
               doc_ids: Iterable[str] | None = None) -> list[dict[str, Any]]:
        pool = max(50, top_k * 10)
        combined: dict[str, dict[str, Any]] = {}
        for source, items in (
            ("bm25", self.bm25.search(query, top_k=pool, year=year, doc_ids=doc_ids)),
            ("dense", self.dense.search(query, top_k=pool, year=year, doc_ids=doc_ids)),
        ):
            for rank, item in enumerate(items, 1):
                cid = item["chunk_id"]
                entry = combined.get(cid)
                if entry is None:
                    entry = dict(item)
                    entry["rrf_score"] = 0.0
                    entry["sources"] = []
                    combined[cid] = entry
                entry["rrf_score"] += 1.0 / (self.rrf_k + rank)
                entry["sources"].append(source)
        ranked = sorted(combined.values(), key=lambda x: x["rrf_score"], reverse=True)[:top_k]
        for item in ranked:
            item["score"] = item["rrf_score"]
        return ranked
