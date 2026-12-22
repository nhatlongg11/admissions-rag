"""Verifier v3 (post-review): deterministic candidate selection (no NLI, no LLM rewriting).

The verifier keeps the 7B answer by default and may select the 3B alternative only
under deterministic, auditable constraints:
- the 7B answer is invalid or abstains, or is an open question ending in a dangling
  list connector; and
- the 3B candidate is valid, non-abstaining, all its numbers are grounded, and
  count questions contain an actual number (not just a table reference).
A narrowly scoped yes/no polarity guard may change only the verdict label when
the answer directly negates the question's "có ... không?" predicate or starts
with a standalone "Không"; an arbitrary occurrence of "không" is not enough.

Gold labels/answers are never used at inference.
"""
from __future__ import annotations

import re
from typing import Any

from .answer import AnswerOut, check_grounding
from .constraint_verifier import extract_question_constraints

NUM_RE = re.compile(r"\d+(?:[.,]\d+)*")
DANGLING_RE = re.compile(r"(?:hoặc|và|;|\+)\s*[.;]?\s*$")
YES_NO_PREDICATE_RE = re.compile(r"\bcó\s+(.+?)\s*(?:hay\s+)?không\s*\?*\s*$", re.IGNORECASE | re.DOTALL)
LEADING_NEGATION_RE = re.compile(r"^không(?:\s*[,.;:!?]|\s*$)")


def numeric_tokens(text: str | None) -> list[str]:
    """Split text into whole numeric tokens; '5' is not a token of '2025'."""
    return NUM_RE.findall(text or "")


def parse_answer(record: dict[str, Any]) -> AnswerOut | None:
    if not record.get("valid_json"):
        return None
    try:
        return AnswerOut.model_validate(
            {
                "verdict": record.get("verdict"),
                "answer": record.get("answer") or "",
                "evidence_ids": record.get("evidence_ids") or [],
                "missing": record.get("missing") or [],
                "year": record.get("year"),
            }
        )
    except Exception:
        return None


def dangling_answer(answer: str | None) -> bool:
    text = (answer or "").strip().lower()
    return bool(DANGLING_RE.search(text)) or text.endswith("+")


def negates_yes_no_question(question: str, answer: str | None) -> bool:
    """Return True only for a direct negative answer to a 'có ... không?' question.

    Accepted patterns are deliberately narrow:
    - the answer starts with a standalone "Không" (followed by punctuation/end), or
    - the answer contains "không " followed by the first words of the predicate
      after "có" in the question (e.g. "có kiểm tra ... không?" / "không kiểm tra ...").

    This avoids flipping entailed answers such as "được đăng ký không quá 5
    nguyện vọng", where "không" is part of a quantitative modifier rather than
    a denial of the yes/no proposition.

    It is conservative by design: paraphrased negations (for example a question
    about "được phép ..." answered with "không được phép ...", or "xét ..."
    answered with "không sử dụng ...") are not relabelled.  Answers beginning
    with an affirmative "có"/"đúng" are never relabelled either.
    """
    text = re.sub(r"\s+", " ", (answer or "").strip().lower())
    if not text:
        return False
    if text.startswith(("có", "đúng")):
        return False
    if LEADING_NEGATION_RE.search(text):
        return True
    match = YES_NO_PREDICATE_RE.search(question.strip())
    if not match:
        return False
    predicate_words = re.findall(r"\w+", match.group(1).lower())[:4]
    if not predicate_words:
        return False
    phrase = r"\bkhông\s+" + r"\s+".join(map(re.escape, predicate_words)) + r"\b"
    return re.search(phrase, text) is not None


def grounded_number_ratio(answer: str | None, evidence_texts: list[str]) -> float | None:
    answer_numbers = numeric_tokens(answer)
    if not answer_numbers:
        return None
    evidence_numbers = {token for text in evidence_texts for token in numeric_tokens(text)}
    return sum(1 for number in answer_numbers if number in evidence_numbers) / len(answer_numbers)


def numbers_grounded(answer: str | None, evidence_texts: list[str]) -> bool:
    ratio = grounded_number_ratio(answer, evidence_texts)
    return ratio is None or ratio >= 1.0


def verify_candidate_v3(
    question: str,
    year: int | None,
    base_prediction: dict[str, Any],
    alt_prediction: dict[str, Any],
    evidence: list[dict[str, Any]],
) -> dict[str, Any]:
    constraints = extract_question_constraints(question, year)
    evidence_texts = [str(item.get("text", "")) for item in evidence]
    base = parse_answer(base_prediction)
    alt = parse_answer(alt_prediction)
    source = "7b"
    final = base
    diagnostics: dict[str, Any] = {
        "trigger": None,
        "alt_numbers_grounded": None,
        "alt_grounded_number_ratio": None,
        "base_dangling": bool(base and dangling_answer(base.answer)),
        "polarity_guard": False,
    }

    def alt_is_supported() -> bool:
        if alt is None or not alt.answer.strip() or alt.verdict == "insufficient":
            return False
        if constraints.get("asks_count"):
            # Count questions need a numeric answer; "Bảng 1"/"Table 1" is not one.
            cleaned = re.sub(r"\b(?:Bảng|Table|STT)\s*\d+\b", " ", alt.answer or "", flags=re.IGNORECASE)
            if not re.search(r"\d", cleaned):
                return False
        return numbers_grounded(alt.answer, evidence_texts)

    base_answered = base is not None and base.verdict != "insufficient"
    if not base_answered:
        if alt_is_supported():
            diagnostics["alt_numbers_grounded"] = True
            diagnostics["alt_grounded_number_ratio"] = (
                round(grounded_number_ratio(alt.answer, evidence_texts) or 0.0, 3)
            )
            final = alt
            source = "3b"
            diagnostics["trigger"] = "false_abstention_rescue"
    elif base is not None and constraints.get("is_yes_no") is False and dangling_answer(base.answer):
        if alt_is_supported():
            diagnostics["alt_numbers_grounded"] = True
            diagnostics["alt_grounded_number_ratio"] = (
                round(grounded_number_ratio(alt.answer, evidence_texts) or 0.0, 3)
            )
            final = alt
            source = "3b"
            diagnostics["trigger"] = "dangling_list_completion"

    if (
        final is not None
        and constraints.get("is_yes_no")
        and final.verdict == "entailed"
        and negates_yes_no_question(question, final.answer)
    ):
        final = final.model_copy(update={"verdict": "contradicted"})
        diagnostics["polarity_guard"] = True
        if source == "7b":
            source = "7b+polarity"

    diagnostics["final_source"] = source
    diagnostics["constraints"] = constraints
    diagnostics["base_warnings"] = check_grounding(base, evidence) if base is not None else []
    diagnostics["alt_warnings"] = check_grounding(alt, evidence) if alt is not None else []
    return {
        "source": source,
        "final": final.model_dump() if final is not None else None,
        "diagnostics": diagnostics,
    }
