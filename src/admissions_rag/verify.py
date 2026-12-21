"""Semantic citation verification using the local LLM."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError

from .answer import AnswerOut, call_ollama, parse_json_response, DEFAULT_MODEL, OLLAMA_HOST


class CitationVerdict(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    supports: bool
    reason: str = ""


class CitationReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    citations: list[CitationVerdict]
    overall_supported: bool


def build_verifier_prompt(question: str, answer: AnswerOut, results: list[dict[str, Any]]) -> str:
    cited_blocks = []
    for eid in answer.evidence_ids:
        idx = int(eid[1:]) - 1
        if 0 <= idx < len(results):
            item = results[idx]
            cited_blocks.append(
                f"[{eid}] doc_id={item['doc_id']} | page={item['page']} | year={item['admission_year']}\n"
                f"{item['text']}"
            )
    evidence = "\n\n".join(cited_blocks)
    return f"""Bạn là người kiểm tra trích dẫn. Nhiệm vụ: xác định mỗi đoạn bằng chứng được cite có thực sự chứa nội dung làm căn cứ cho câu trả lời hay không.

Quy tắc:
1. Chỉ dùng các đoạn bằng chứng bên dưới; không dùng kiến thức bên ngoài.
2. Với mỗi evidence_id, trả supports=true chỉ khi đoạn đó trực tiếp xác nhận hoặc phủ định câu trả lời, kể cả việc giữ đúng cặp đối tượng–giá trị và đúng phủ định/khẳng định.
3. Nếu đoạn chỉ cùng chủ đề, chỉ là quy định chung, hoặc câu trả lời cần suy luận thêm ngoài đoạn văn, trả supports=false.
4. Với câu hỏi có/không: nếu câu trả lời là "Không" nhưng bằng chứng nói "được/ưu tiên" thì supports=false; và ngược lại.
5. overall_supported=true chỉ khi TẤT CẢ evidence_id được cite đều supports=true.
6. Chỉ trả về JSON hợp lệ, không markdown, dạng:
{{"citations": [{{"evidence_id": "E1", "supports": true, "reason": "..."}}], "overall_supported": true}}

Câu hỏi: {question}
Câu trả lời cần kiểm chứng: {answer.answer}
Verdict của câu trả lời: {answer.verdict}

Các đoạn bằng chứng được cite:
{evidence}
"""


def verify_citations(
    question: str,
    answer: AnswerOut,
    results: list[dict[str, Any]],
    model: str = DEFAULT_MODEL,
    host: str = OLLAMA_HOST,
) -> dict[str, Any]:
    prompt = build_verifier_prompt(question, answer, results)
    raw = call_ollama(prompt, model=model, host=host)
    parsed = parse_json_response(raw)
    if parsed is None:
        return {"report": None, "error": "verifier: output không phải JSON hợp lệ", "raw": raw}
    try:
        report = CitationReport.model_validate(parsed)
    except ValidationError as exc:
        return {"report": None, "error": f"verifier schema: {exc.errors(include_url=False)}", "raw": raw}
    cited = set(answer.evidence_ids)
    got = {c.evidence_id for c in report.citations}
    if got != cited:
        return {
            "report": None,
            "error": f"verifier evidence_ids mismatch: cited={sorted(cited)} got={sorted(got)}",
            "raw": raw,
        }
    return {"report": report, "error": None, "raw": raw}
