"""Constraint/NLI verifier v2.

The verifier works over the outputs of two generators (qwen2.5:7b as base and
qwen2.5:3b as an alternative candidate). It uses deterministic constraints
(number grounding, incomplete/dangling answers, yes/no polarity) plus a
multilingual NLI model (mDeBERTa-v3 XNLI) to decide whether the alternative
candidate is better supported by the retrieved evidence.

Gold labels/answers are never used here.
"""
from __future__ import annotations

import re
from typing import Any

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from .answer import AnswerOut, check_grounding
from .constraint_verifier import extract_question_constraints

NLI_MODEL_ID = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"
RESCUE_NLI_MIN = 0.20
RESCUE_NLI_MARGIN = 0.10
NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")
DANGLING_RE = re.compile(r"(?:hoặc|và|;|\+)\s*[.;]?\s*$")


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


def grounded_number_ratio(answer: str | None, evidence_texts: list[str]) -> float | None:
    numbers = NUM_RE.findall(answer or "")
    if not numbers:
        return None
    evidence = "\n".join(evidence_texts)
    return sum(1 for n in numbers if n in evidence) / len(numbers)


def numbers_grounded(answer: str | None, evidence_texts: list[str]) -> bool:
    ratio = grounded_number_ratio(answer, evidence_texts)
    return ratio is None or ratio >= 1.0


class NLIScorer:
    """Multilingual NLI scorer; returns max entailment over evidence chunks."""

    def __init__(
        self,
        model_id: str = NLI_MODEL_ID,
        device: str | None = None,
        batch_size: int = 8,
        max_length: int = 512,
    ) -> None:
        self.model_id = model_id
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.batch_size = batch_size
        self.max_length = max_length
        self.tokenizer = AutoTokenizer.from_pretrained(model_id)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_id).to(self.device).eval()
        labels = getattr(self.model.config, "id2label", {}) or {}
        self.entailment_index = next(
            (int(i) for i, label in labels.items() if str(label).lower().startswith("entail")),
            0,
        )

    def entailment(self, pairs: list[tuple[str, str]]) -> list[float]:
        values: list[float] = []
        for start in range(0, len(pairs), self.batch_size):
            batch = pairs[start : start + self.batch_size]
            inputs = self.tokenizer(
                [p for p, _ in batch],
                [h for _, h in batch],
                padding=True,
                truncation=True,
                max_length=self.max_length,
                return_tensors="pt",
            ).to(self.device)
            with torch.no_grad():
                logits = self.model(**inputs).logits
            probs = torch.softmax(logits, dim=-1)
            values.extend(probs[:, self.entailment_index].cpu().tolist())
        return values

    def max_support(self, answer: str, evidence_texts: list[str]) -> float:
        if not answer.strip() or not evidence_texts:
            return 0.0
        return max(self.entailment([(text, answer) for text in evidence_texts]))


def verify_candidate_v2(
    question: str,
    year: int | None,
    base_prediction: dict[str, Any],
    alt_prediction: dict[str, Any],
    evidence: list[dict[str, Any]],
    scorer: NLIScorer | None,
    use_nli: bool = True,
) -> dict[str, Any]:
    """Select the better-supported of a 7B base and 3B alternative candidate.

    With use_nli=False this is the deterministic-constraint-only ablation.
    """
    constraints = extract_question_constraints(question, year)
    evidence_texts = [str(item.get("text", "")) for item in evidence]
    base = parse_answer(base_prediction)
    alt = parse_answer(alt_prediction)
    base = base or None
    alt = alt or None
    source = "7b"
    final = base
    diagnostics: dict[str, Any] = {
        "trigger": None,
        "nli_base": None,
        "nli_alt": None,
        "alt_numbers_grounded": None,
        "base_dangling": bool(base and dangling_answer(base.answer)),
        "polarity_guard": False,
    }

    def alt_is_supported() -> bool:
        if alt is None or not alt.answer.strip() or alt.verdict == "insufficient":
            return False
        if constraints.get("asks_count"):
            # A count question must receive a numerical answer; citations such as
            # "Bảng 1"/"Table 1" are not counts.
            cleaned = re.sub(
                r"\b(?:Bảng|Table|STT)\s*\d+\b",
                " ",
                alt.answer or "",
                flags=re.IGNORECASE,
            )
            if not re.search(r"\d", cleaned):
                return False
        return numbers_grounded(alt.answer, evidence_texts)

    def support(answer_obj: AnswerOut) -> float:
        if scorer is None:
            return 0.0
        return scorer.max_support(answer_obj.answer, evidence_texts)

    base_answered = base is not None and base.verdict != "insufficient"
    if not base_answered:
        # Deterministic false-abstention/repair: alternative must be valid, grounded
        # and semantically supported by evidence according to NLI.
        if alt_is_supported():
            diagnostics["alt_numbers_grounded"] = True
            if not use_nli:
                final = alt
                source = "3b"
                diagnostics["trigger"] = "deterministic_false_abstention_rescue"
            else:
                diagnostics["nli_alt"] = round(support(alt), 4)
                # Also check the base candidate: an abstention whose own text is
                # already strongly supported (e.g. Q098) must not be replaced merely
                # because the alternative also has high support.
                if base is not None and base.verdict == "insufficient":
                    diagnostics["nli_base"] = round(support(base), 4)
                    accept_rescue = (
                        diagnostics["nli_alt"] >= RESCUE_NLI_MIN
                        and diagnostics["nli_alt"] >= diagnostics["nli_base"] + RESCUE_NLI_MARGIN
                    )
                else:
                    accept_rescue = diagnostics["nli_alt"] >= RESCUE_NLI_MIN
                if accept_rescue:
                    final = alt
                    source = "3b"
                    diagnostics["trigger"] = "false_abstention_rescue"
    elif base is not None and constraints.get("is_yes_no") is False and dangling_answer(base.answer):
        # Completeness constraint: a base answer that ends in a dangling list
        # connector is incomplete; prefer the alternative only when NLI supports
        # it at least as well as the base answer.
        if alt_is_supported():
            if use_nli:
                nli_base = support(base)
                nli_alt = support(alt)
                diagnostics["nli_base"] = round(nli_base, 4)
                diagnostics["nli_alt"] = round(nli_alt, 4)
                accept_dangling = nli_alt >= nli_base
            else:
                accept_dangling = True
            if accept_dangling:
                final = alt
                source = "3b"
                diagnostics["trigger"] = (
                    "dangling_list_completion" if use_nli else "deterministic_dangling_list_completion"
                )

    if final is not None and constraints.get("is_yes_no") and final.verdict == "entailed":
        normalized = (final.answer or "").strip().lower()
        if "không" in normalized and not normalized.startswith(("có", "đúng")):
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
