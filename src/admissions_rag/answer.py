"""Prompt + local LLM answer generation (Ollama) over retrieved evidence.

The LLM output is validated with Pydantic before being accepted. If the JSON is
malformed or fails the schema, one corrective retry is attempted.
"""
from __future__ import annotations

import json
import re
from typing import Any, Literal, Optional

import requests
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from .retrieve import BM25Retriever

OLLAMA_HOST = "http://localhost:11434"
DEFAULT_MODEL = "qwen2.5:3b"
VALID_VERDICTS = ("entailed", "contradicted", "insufficient")


class AnswerOut(BaseModel):
    """Schema enforced on every LLM answer."""

    model_config = ConfigDict(extra="forbid")

    verdict: Literal["entailed", "contradicted", "insufficient"]
    answer: str = Field(min_length=1)
    evidence_ids: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)
    year: Optional[int] = None

    @field_validator("evidence_ids")
    @classmethod
    def _valid_evidence_ids(cls, value: list[str]) -> list[str]:
        for eid in value:
            if not re.fullmatch(r"E[1-9]\d*", eid):
                raise ValueError(
                    f"evidence_id không hợp lệ: {eid!r}; phải có dạng E1, E2, ..."
                )
        return value

    @model_validator(mode="after")
    def _evidence_required(self):
        if self.verdict in ("entailed", "contradicted") and not self.evidence_ids:
            raise ValueError("verdict entailed/contradicted cần ít nhất một evidence_id")
        return self


STOPWORDS = {
    "của", "và", "các", "có", "được", "cho", "trong", "những", "một", "là",
    "theo", "năm", "nào", "gì", "bao", "nhiêu", "khi", "với", "đối", "tại",
    "này", "đó", "từ", "đến", "trên", "dưới", "hay", "hoặc", "thì", "mà",
    "ở", "ra", "vào", "bị", "bởi", "về", "sau", "trước", "nếu", "không",
    "phải", "cần", "làm", "sao", "thế", "như", "để", "đã", "đang", "sẽ",
    "vẫn", "còn", "đi", "cùng", "nhưng", "vì", "nên", "rất", "quá", "lại",
    "chỉ", "mỗi", "ai", "họ", "tôi", "bạn",
}


def relevant_snippet(question: str, text: str, max_sentences: int = 2) -> str:
    """Pick one or two sentences with the highest lexical overlap with the question."""
    sentences = [s.strip() for s in re.split(r"(?<=[.;!?])\s+", text) if s.strip()]
    if len(sentences) <= 1 or len(text) < 350:
        return ""
    q_terms = set(re.findall(r"\w+", question.lower())) - STOPWORDS
    if not q_terms:
        return ""
    ranked = []
    for idx, sentence in enumerate(sentences):
        s_terms = set(re.findall(r"\w+", sentence.lower()))
        score = len(q_terms & s_terms) / max(1, len(q_terms))
        ranked.append((score, idx, sentence))
    best = sorted(ranked, key=lambda x: x[0], reverse=True)[:max_sentences]
    if not best or best[0][0] == 0:
        return ""
    best = sorted(best, key=lambda x: x[1])
    return " ".join(sentence for _, _, sentence in best)


def build_evidence_text(results: list[dict[str, Any]], question: str = "") -> str:
    blocks = []
    for i, item in enumerate(results, 1):
        snippet = relevant_snippet(question, item["text"]) if question else ""
        header = (
            f"[E{i}] doc_id={item['doc_id']} | page={item['page']} | "
            f"year={item['admission_year']} | {item['title']}"
        )
        if snippet:
            block = f"{header}\nĐoạn có nhiều từ khóa trùng câu hỏi (gợi ý tự động, không thay thế toàn văn): {snippet}\n{item['text']}"
        else:
            block = f"{header}\n{item['text']}"
        blocks.append(block)
    return "\n\n".join(blocks)


def build_prompt(question: str, results: list[dict[str, Any]], year: int | None) -> str:
    n = len(results)
    year_text = str(year) if year is not None else "không nêu (hãy tự nêu rõ giả định năm)"
    return f"""Bạn là trợ lý tra cứu quy chế tuyển sinh đại học. Chỉ được dùng các đoạn bằng chứng E1..E{n} bên dưới; không dùng kiến thức bên ngoài.

Quy tắc:
1. verdict phải là một trong đúng ba giá trị: entailed, contradicted, insufficient.
   - entailed: bằng chứng xác nhận câu trả lời (với câu hỏi có/không: câu trả lời là Có).
   - contradicted: bằng chứng phủ định câu trả lời/mệnh đề (với câu hỏi có/không: câu trả lời là Không).
   - insufficient: bằng chứng không đủ để kết luận; khi đó answer phải nêu rõ thiếu gì và missing nên liệt kê phần thiếu.
2. evidence_ids chỉ gồm các mã E thực sự chứa câu trả lời hoặc bằng chứng trực tiếp. Không liệt kê đoạn chỉ cùng chủ đề. Không bịa mã E. Với entailed/contradicted phải có ít nhất một evidence_id.
3. Trả lời bằng tiếng Việt, ngắn gọn. Giữ nguyên số liệu, đơn vị, năm. Nếu câu hỏi hỏi nhiều giá trị, phải trả lời đủ các giá trị. Không đảo quan hệ "tổng X, trong đó có Y".
4. answer luôn phải có nội dung, kể cả khi insufficient.
5. Chỉ trả về một JSON hợp lệ, không markdown, đúng các khóa: verdict, answer, evidence_ids, missing, year.
6. Khi câu hỏi hỏi nhiều đối tượng/giá trị, phải giữ đúng từng cặp đối tượng–giá trị; không gộp giá trị và không gán giá trị của đối tượng này cho đối tượng khác.
7. Phân biệt phủ định của điều kiện với phủ định của kết luận. Ví dụ "Người không dùng quyền X vẫn được hưởng Y" nghĩa là người không dùng X ĐƯỢC hưởng Y; câu hỏi "Người không dùng X có được hưởng Y không?" phải trả lời Có / entailed.
8. Với câu hỏi có/không: nếu bằng chứng nêu phạm vi/đối tượng bị loại trừ ("trừ", "không áp dụng đối với", "ngoại trừ") và đối tượng được hỏi thuộc phần bị loại trừ, phải trả lời "Không" và verdict = contradicted; không được lặp lại nguyên câu hỏi.

VÍ DỤ MINH HỌA (dữ liệu giả; chỉ để minh họa định dạng và cách đọc, không dùng làm bằng chứng):
- Nhiều đối tượng, nhiều giá trị: Bằng chứng "Chương trình A yêu cầu IELTS 5.5; chương trình B yêu cầu IELTS 6.5."; Hỏi "A và B yêu cầu IELTS tối thiểu bao nhiêu?" → {{"verdict": "entailed", "answer": "Chương trình A: 5.5; chương trình B: 6.5", "evidence_ids": ["E1"], "missing": [], "year": 2027}}
- Phủ định điều kiện, kết luận khẳng định: Bằng chứng "Người không dùng quyền X vẫn được hưởng Y nếu đăng ký."; Hỏi "Người không dùng quyền X có được hưởng Y nếu đăng ký không?" → {{"verdict": "entailed", "answer": "Có, nếu đăng ký.", "evidence_ids": ["E1"], "missing": [], "year": 2027}}

Câu hỏi: {question}
Năm tuyển sinh: {year_text}

Bằng chứng:
{build_evidence_text(results, question)}

Ví dụ định dạng (không dùng nội dung ví dụ): {{"verdict": "entailed", "answer": "...", "evidence_ids": ["E1"], "missing": [], "year": 2027}}
"""


def build_repair_prompt(raw: str, error: str, n_evidence: int) -> str:
    return f"""Câu trả lời trước không hợp lệ với schema. Hãy sửa lại JSON dựa trên nội dung đã trả lời trước đó; không bịa thêm sự kiện.

Lỗi: {error}

Nội dung trước:
{raw}

Yêu cầu: chỉ trả về JSON hợp lệ, không markdown; verdict ∈ {{"entailed","contradicted","insufficient"}}; evidence_ids chỉ dùng E1..E{n_evidence} và phải thực sự chứa câu trả lời; answer không được rỗng.
Nếu không thể sửa thành câu trả lời hợp lệ, trả về verdict "insufficient" và nêu rõ missing.
"""


def parse_json_response(raw: str) -> dict[str, Any] | None:
    """Parse a model response that may be fenced (```json ... ```) or have extra text."""
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    try:
        obj = json.loads(text)
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        pass
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        try:
            obj = json.loads(text[start : end + 1])
            return obj if isinstance(obj, dict) else None
        except json.JSONDecodeError:
            return None
    return None


def validate_answer(obj: Any, n_evidence: int) -> tuple[AnswerOut | None, str | None]:
    try:
        answer = AnswerOut.model_validate(obj)
    except ValidationError as exc:
        return None, str(exc.errors(include_url=False))
    bad = [eid for eid in answer.evidence_ids if int(eid[1:]) > n_evidence or int(eid[1:]) < 1]
    if bad:
        return None, f"evidence_ids ngoài phạm vi E1..E{n_evidence}: {bad}"
    return answer, None


NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)*")


def check_grounding(answer: AnswerOut, results: list[dict[str, Any]]) -> list[str]:
    """Lightweight deterministic citation sanity check.

    - Each cited evidence id must point to one of the retrieved items.
    - Every number in the answer must occur in at least one cited evidence text.
    This is not a semantic proof; it catches obvious numeric/grounding mistakes.
    """
    warnings: list[str] = []
    cited: list[dict[str, Any]] = []
    for eid in answer.evidence_ids:
        idx = int(eid[1:]) - 1
        if 0 <= idx < len(results):
            cited.append(results[idx])
    if not cited and answer.verdict in ("entailed", "contradicted"):
        warnings.append("Không có evidence nào được cite.")
        return warnings
    text = " ".join(str(c["text"]) for c in cited).lower()
    text_compact = re.sub(r"[.,\s]", "", text)
    for number in sorted(set(NUMBER_RE.findall(answer.answer))):
        n = number.lower()
        n_compact = re.sub(r"[.,\s]", "", n)
        # Năm tuyển sinh (vd. 2026) là ngữ cảnh của câu hỏi, không cần xuất hiện trong đoạn trích.
        if n_compact.isdigit() and 1900 <= int(n_compact) <= 2100:
            continue
        if n not in text and n_compact not in text_compact:
            warnings.append(f"Số {number} không xuất hiện trong evidence được cite.")
    return warnings


def call_ollama(prompt: str, model: str = DEFAULT_MODEL, host: str = OLLAMA_HOST, timeout: int = 180) -> str:
    resp = requests.post(
        f"{host.rstrip('/')}/api/generate",
        json={
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 256},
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
    max_retries: int = 1,
) -> dict[str, Any]:
    results = retriever.search(question, top_k=top_k, year=year)
    original_prompt = build_prompt(question, results, year)
    raw_outputs: list[str] = []
    attempts: list[dict[str, Any]] = []
    last_error: str | None = None
    last_parsed: dict[str, Any] | None = None

    for attempt in range(max_retries + 1):
        prompt = (
            original_prompt
            if attempt == 0
            else build_repair_prompt(raw_outputs[-1], last_error or "", len(results))
        )
        raw = call_ollama(prompt, model=model, host=host)
        raw_outputs.append(raw)
        parsed = parse_json_response(raw)
        last_parsed = parsed
        if parsed is None:
            validated, error = None, "output không phải JSON hợp lệ"
        else:
            validated, error = validate_answer(parsed, len(results))
        attempts.append(
            {
                "attempt": attempt + 1,
                "parsed": parsed,
                "validated": validated.model_dump() if validated else None,
                "error": error,
            }
        )
        if validated is not None:
            return {
                "validated": validated,
                "parsed": validated.model_dump(),
                "raw": raw,
                "raw_outputs": raw_outputs,
                "attempts": attempts,
                "error": None,
                "retrieved": results,
                "prompt": original_prompt,
            }
        last_error = error

    return {
        "validated": None,
        "parsed": last_parsed,
        "raw": raw_outputs[-1] if raw_outputs else "",
        "raw_outputs": raw_outputs,
        "attempts": attempts,
        "error": last_error,
        "retrieved": results,
        "prompt": original_prompt,
    }
