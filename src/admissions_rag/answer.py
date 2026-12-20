"""Prompt + local LLM answer generation (Ollama) over retrieved evidence."""
from __future__ import annotations

import json
from typing import Any

import requests

from .retrieve import BM25Retriever

OLLAMA_HOST = "http://localhost:11434"
DEFAULT_MODEL = "qwen2.5:3b"
PROMPT_TEMPLATE = """Bạn là trợ lý tra cứu quy chế tuyển sinh đại học. Chỉ được dùng các đoạn bằng chứng được cung cấp dưới đây.

Quy tắc bắt buộc:
1. Không dùng kiến thức bên ngoài; không đoán.
2. Mỗi kết luận phải chỉ rõ evidence_id tương ứng.
3. Nếu bằng chứng không đủ, hoặc không đúng năm tuyển sinh được hỏi, trả verdict = "insufficient" và nêu thông tin còn thiếu.
4. Nếu câu hỏi có tiền đề sai, trả verdict = "contradicted" và dẫn bằng chứng phủ định.
5. Trả lời bằng tiếng Việt, ngắn gọn, nêu rõ năm áp dụng.

Câu hỏi: {question}
Năm tuyển sinh: {year}

Bằng chứng:
{evidence}

Chỉ trả về JSON hợp lệ với các khóa: verdict (entailed|contradicted|insufficient), answer, evidence_ids (danh sách), missing (danh sách), year.
"""


def build_evidence_text(results: list[dict[str, Any]]) -> str:
    blocks = []
    for i, item in enumerate(results, 1):
        blocks.append(
            f"[E{i}] doc_id={item['doc_id']} | page={item['page']} | "
            f"year={item['admission_year']} | {item['title']}\n{item['text']}"
        )
    return "\n\n".join(blocks)


def build_prompt(question: str, results: list[dict[str, Any]], year: int | None) -> str:
    return PROMPT_TEMPLATE.format(
        question=question,
        year=year if year is not None else "không nêu (hãy nêu rõ giả định năm)",
        evidence=build_evidence_text(results),
    )


def call_ollama(prompt: str, model: str = DEFAULT_MODEL, host: str = OLLAMA_HOST, timeout: int = 180) -> str:
    resp = requests.post(
        f"{host.rstrip('/')}/api/generate",
        json={
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0, "num_ctx": 4096},
        },
        timeout=timeout,
    )
    resp.raise_for_status()
    return resp.json().get("response", "")


def answer_question(
    question: str,
    retriever: BM25Retriever,
    year: int | None = None,
    top_k: int = 5,
    model: str = DEFAULT_MODEL,
    host: str = OLLAMA_HOST,
) -> dict[str, Any]:
    results = retriever.search(question, top_k=top_k, year=year)
    prompt = build_prompt(question, results, year)
    raw = call_ollama(prompt, model=model, host=host)
    parsed = None
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        pass
    return {"parsed": parsed, "raw": raw, "retrieved": results, "prompt": prompt}
