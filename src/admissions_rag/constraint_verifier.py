"""Constraint-aware verifier v1.

Deterministic question/evidence constraints + one correction pass with a local LLM.
Only the supplied evidence may be used; gold labels/answers are never inputs.
"""
from __future__ import annotations

import json
import re
from typing import Any

from .answer import (
    AnswerOut,
    DEFAULT_MODEL,
    OLLAMA_HOST,
    call_ollama,
    check_grounding,
    parse_json_response,
    validate_answer,
)

BULLET = "- "


def extract_question_constraints(question: str, year: int | None = None) -> dict[str, Any]:
    q = question.strip()
    lowered = q.lower()
    years = sorted(set(re.findall(r"\b(?:19|20)\d{2}\b", q)))
    is_yes_no = bool(
        re.search(
            r"(?:không|đúng không|phải không|được không|được phép không)\s*\?*\s*$",
            lowered,
        )
    )
    return {
        "year": year,
        "years_mentioned": years,
        "is_yes_no": is_yes_no,
        "asks_count": "bao nhiêu" in lowered,
        "asks_list": any(k in lowered for k in ("những", "các ", "nào", "gì")),
        "asks_condition": "điều kiện" in lowered,
        "asks_formula": "công thức" in lowered,
        "has_exclusion": any(k in lowered for k in ("trừ ", "ngoại trừ", "loại trừ", "không áp dụng")),
        "has_negation": "không" in lowered,
        "numbers_in_question": sorted(set(re.findall(r"\d+(?:[.,]\d+)*", q))),
    }


def table_hints(results: list[dict[str, Any]], max_hints: int = 6) -> list[str]:
    hints: list[str] = []
    for i, item in enumerate(results, 1):
        text = " ".join(str(item.get("text", "")).split())
        for match in re.finditer(r"[^.;]{0,150}gồm\s+\d+\s+chương trình[^.;]{0,80}", text):
            hints.append(f"[E{i}] {match.group(0).strip()}")
            if len(hints) >= max_hints:
                return hints
    return hints


def deterministic_checks(
    question: str,
    year: int | None,
    candidate: AnswerOut | None,
    results: list[dict[str, Any]],
) -> list[str]:
    if candidate is None:
        return ["Candidate không hợp lệ hoặc rỗng; cần trả lời lại từ bằng chứng."]
    warnings = list(check_grounding(candidate, results))
    cited = [results[int(eid[1:]) - 1] for eid in candidate.evidence_ids if 0 < int(eid[1:]) <= len(results)]
    if cited and year is not None:
        bad_year = sorted({c.get("admission_year") for c in cited if c.get("admission_year") != year})
        if bad_year:
            warnings.append(f"Evidence được cite có năm khác năm truy vấn {year}: {bad_year}.")
    if candidate.verdict in ("entailed", "contradicted") and not candidate.evidence_ids:
        warnings.append("Verdict entailed/contradicted nhưng không có evidence_id.")
    if re.search(r"(không|phải không|đúng không)\s*\?*\s*$", question.strip().lower()) and candidate.verdict == "insufficient":
        warnings.append("Câu hỏi có/không nhưng verdict insufficient; kiểm tra lại xem bằng chứng có câu trả lời không.")
    return warnings


def build_constraint_prompt(
    question: str,
    year: int | None,
    results: list[dict[str, Any]],
    candidate_json: dict[str, Any] | None,
    constraints: dict[str, Any],
    warnings: list[str],
    hints: list[str],
) -> str:
    evidence_text = "\n\n".join(
        f"[E{i}] doc_id={item['doc_id']} | page={item['page']} | year={item['admission_year']}\n{item['text']}"
        for i, item in enumerate(results, 1)
    )
    constraint_text = json.dumps(constraints, ensure_ascii=False)
    candidate_text = (
        json.dumps(candidate_json, ensure_ascii=False, indent=2)
        if candidate_json is not None
        else "(candidate không hợp lệ hoặc rỗng; hãy trả lời lại từ bằng chứng)"
    )
    warnings_text = "\n".join(f"- {w}" for w in warnings) if warnings else "(không có)"
    hints_text = "\n".join(f"- {h}" for h in hints) if hints else "(không có)"
    return f"""Bạn là bộ kiểm chứng câu trả lời (constraint-aware verifier) cho quy chế tuyển sinh HUST. Hãy kiểm tra câu trả lời ứng viên dựa trên bằng chứng và sửa lại JSON cuối cùng. Candidate có thể sai — không được mặc định đúng.

Dùng CHỈ các đoạn bằng chứng E1..E{len(results)}. Không dùng kiến thức ngoài.

Ràng buộc tự động (để tham khảo, phải tự kiểm chứng lại):
{constraint_text}

Cảnh báo kiểm tra máy:
{warnings_text}

Gợi ý bảng/trích xuất tự động:
{hints_text}

Quy tắc kiểm chứng bắt buộc:
1. Xác định câu hỏi có/không, số lượng, điều kiện/ngoại lệ, liệt kê, năm/phiên bản hay công thức. Candidate là bản nháp; hãy sửa **tối thiểu** và không viết lại phần đã đúng.
2. Với câu hỏi có/không: chỉ sửa verdict nếu nội dung answer đã đúng; không tự đổi nội dung answer sang khẳng định/phủ định khác. Nếu bằng chứng nêu điều kiện loại trừ đúng phạm vi được hỏi thì answer là "Không" và verdict `contradicted`; nếu bằng chứng xác nhận "được" thì "Có" và `entailed`.
3. Giữ đúng cặp đối tượng–giá trị; không gộp giá trị của đối tượng này cho đối tượng khác (ví dụ TROY-IT 5.5 vs EET-AU 6.5).
4. Giữ nguyên số liệu, đơn vị, năm, điều kiện và ngoại lệ. Nếu candidate thiếu một điều kiện/giá trị cần thiết và bằng chứng có thông tin đó, phải bổ sung vào answer; **không trả insufficient chỉ vì candidate chưa đủ**.
5. Nếu candidate trả lời đúng câu hỏi nhưng có thêm một chi tiết sai không được hỏi, hãy xóa chi tiết sai và giữ phần trả lời đúng; không chuyển cả câu sang insufficient.
6. Nếu câu hỏi hỏi liệt kê/nhóm/giá trị và bằng chứng có một danh sách hoặc bảng, phải trả lời đúng danh sách/nhóm đó, không trả lời quy định chung chung.
7. Chỉ chọn evidence_ids thực sự chứa căn cứ trực tiếp cho câu trả lời cuối cùng. Không cite đoạn chỉ cùng chủ đề.
8. Nếu bằng chứng thực sự không đủ, trả verdict `insufficient`, answer nêu rõ thiếu gì, missing liệt kê phần thiếu.
9. Nếu candidate đã đúng và đủ, giữ nguyên nội dung; không sửa văn phong hay thêm chi tiết không cần thiết.
10. Chỉ trả về một JSON hợp lệ, không markdown, đúng các khóa: verdict, answer, evidence_ids, missing, year. verdict chỉ là `entailed`, `contradicted`, hoặc `insufficient`. `missing` phải là **JSON array** (ví dụ `[]` hoặc `["..."]`), không phải chuỗi.

Câu hỏi: {question}
Năm truy vấn: {year if year is not None else "không nêu"}

Bằng chứng:
{evidence_text}

Candidate JSON:
{candidate_text}
"""


def verify_candidate(
    question: str,
    year: int | None,
    results: list[dict[str, Any]],
    candidate: AnswerOut | None,
    candidate_json: dict[str, Any] | None,
    model: str = DEFAULT_MODEL,
    host: str = OLLAMA_HOST,
) -> dict[str, Any]:
    constraints = extract_question_constraints(question, year)
    warnings = deterministic_checks(question, year, candidate, results)
    hints = table_hints(results)
    prompt = build_constraint_prompt(
        question, year, results, candidate_json, constraints, warnings, hints
    )
    raw = call_ollama(prompt, model=model, host=host)
    parsed = parse_json_response(raw)
    if parsed is None:
        return {
            "validated": None,
            "parsed": None,
            "error": "verifier: output không phải JSON hợp lệ",
            "raw": raw,
            "constraints": constraints,
            "warnings": warnings,
            "table_hints": hints,
        }
    validated, error = validate_answer(parsed, len(results))
    return {
        "validated": validated,
        "parsed": parsed,
        "error": error,
        "raw": raw,
        "constraints": constraints,
        "warnings": warnings,
        "table_hints": hints,
    }
