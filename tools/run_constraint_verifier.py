from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from admissions_rag.answer import AnswerOut  # noqa: E402
from admissions_rag.constraint_verifier import verify_candidate  # noqa: E402
from admissions_rag.retrieve import BM25Retriever  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")


def _norm_answer(text: str | None) -> str:
    text = (text or "").lower()
    text = re.sub(r"[^\w\s]", "", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def _answer_contained(a: str | None, b: str | None) -> bool:
    na, nb = _norm_answer(a), _norm_answer(b)
    return bool(na and nb and (na in nb or nb in na))


def load_questions(path: Path | None = None) -> dict[str, dict]:
    path = path or (ROOT / "eval" / "questions.jsonl")
    return {
        row["id"]: row
        for row in (json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip())
    }


def load_predictions(path: Path) -> dict[str, dict]:
    return {
        row["id"]: row
        for row in (json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip())
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Constraint-Aware Verifier v1 over 7B predictions")
    parser.add_argument("--ids", default="", help="Comma-separated IDs; empty = all 100")
    parser.add_argument("--base", default=str(ROOT / "eval" / "results" / "answer_full_100_seed_v2_qwen2.5-7b.jsonl"))
    parser.add_argument("--questions", default=str(ROOT / "eval" / "questions.jsonl"))
    parser.add_argument("--out", default=str(ROOT / "eval" / "results" / "verifier_v1_qwen2.5-7b.jsonl"))
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--model", default="qwen2.5:7b")
    args = parser.parse_args()

    questions = load_questions(Path(args.questions))
    base = load_predictions(Path(args.base))
    ids = [x.strip() for x in args.ids.split(",") if x.strip()] or sorted(questions)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    done: dict[str, dict] = {}
    if out_path.exists():
        done = load_predictions(out_path)

    retriever = BM25Retriever()
    results = []
    for qid in ids:
        if qid in done:
            results.append(done[qid])
            print(f"{qid}: skip (already in {out_path.name})")
            continue
        q = questions[qid]
        pred = base[qid]
        retrieved = retriever.search(q["question"], top_k=args.top_k, year=q.get("admission_year"))
        base_fields = {
            "verdict": pred.get("verdict"),
            "answer": pred.get("answer"),
            "evidence_ids": pred.get("evidence_ids") or [],
            "missing": pred.get("missing") or [],
            "year": pred.get("year", q.get("admission_year")),
        }
        base_valid = bool(pred.get("valid_json"))
        candidate = None
        candidate_json = None
        if base_valid:
            try:
                candidate = AnswerOut.model_validate(base_fields)
                candidate_json = candidate.model_dump()
            except Exception:  # noqa: BLE001
                candidate = None
        start = time.perf_counter()
        try:
            verified = verify_candidate(
                q["question"],
                q.get("admission_year"),
                retrieved,
                candidate,
                candidate_json,
                model=args.model,
            )
        except Exception as exc:  # noqa: BLE001
            verified = {
                "validated": None,
                "error": f"{type(exc).__name__}: {exc}",
                "raw": "",
                "constraints": {},
                "warnings": [],
                "table_hints": [],
            }
        elapsed = time.perf_counter() - start
        validated = verified.get("validated")
        guardrails: list[str] = []
        if validated is not None:
            final_model = validated
            constraints = verified.get("constraints") or {}
            # Safe acceptance policy for v1 (documented in docs/verifier_v1_spec.md):
            # - never let the verifier turn a previously answered item into insufficient;
            # - for yes/no questions preserve the base answer text (only verdict/evidence may change);
            # - for open questions normalize a spurious `contradicted` label back to `entailed`.
            if (
                candidate is not None
                and candidate.verdict != "insufficient"
                and final_model.verdict == "insufficient"
            ):
                final_model = candidate
                guardrails.append("reject_insufficient_for_answered_base")
            elif (
                candidate is not None
                and candidate.verdict != "insufficient"
                and constraints.get("is_yes_no")
                and (final_model.answer != candidate.answer or final_model.missing != candidate.missing)
            ):
                final_model = final_model.model_copy(
                    update={"answer": candidate.answer, "missing": candidate.missing}
                )
                guardrails.append("preserve_base_answer_for_yes_no")
            elif (
                candidate is not None
                and candidate.verdict != "insufficient"
                and not constraints.get("is_yes_no")
                and not _answer_contained(candidate.answer, final_model.answer)
            ):
                final_model = candidate
                guardrails.append("reject_non_minimal_open_answer_change")
            elif (
                not constraints.get("is_yes_no")
                and final_model.verdict == "contradicted"
                and final_model.answer.strip()
            ):
                final_model = final_model.model_copy(update={"verdict": "entailed"})
                guardrails.append("normalize_open_question_verdict")
            final = final_model.model_dump()
            fallback = False
            err = None
        elif candidate is not None:
            final = candidate.model_dump()
            fallback = True
            err = verified.get("error") or "verifier output invalid; fallback to base"
        else:
            final = None
            fallback = True
            err = verified.get("error") or "verifier failed and base invalid"
        record = {
            "id": qid,
            "question": q["question"],
            "question_type": q.get("question_type"),
            "admission_year": q.get("admission_year"),
            "model": args.model,
            "verified": validated is not None,
            "fallback_to_base": fallback,
            "error": err,
            "verdict": final.get("verdict") if final else None,
            "answer": final.get("answer") if final else None,
            "evidence_ids": final.get("evidence_ids") if final else None,
            "missing": final.get("missing") if final else None,
            "year": final.get("year") if final else None,
            "base_verdict": pred.get("verdict"),
            "base_answer": pred.get("answer"),
            "base_evidence_ids": pred.get("evidence_ids"),
            "base_valid_json": base_valid,
            "changed_verdict": bool(final and final.get("verdict") != pred.get("verdict")),
            "changed_answer": bool(final and (final.get("answer") or "") != (pred.get("answer") or "")),
            "changed_evidence_ids": bool(final and final.get("evidence_ids") != (pred.get("evidence_ids") or [])),
            "constraints": verified.get("constraints"),
            "deterministic_warnings": verified.get("warnings"),
            "table_hints": verified.get("table_hints"),
            "guardrails": guardrails,
            "raw_verifier_output": verified.get("raw"),
            "elapsed_s": round(elapsed, 2),
            "retrieved": [
                {"evidence_id": f"E{i}", "doc_id": x["doc_id"], "page": x["page"]}
                for i, x in enumerate(retrieved, 1)
            ],
        }
        results.append(record)
        with out_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        print(f"{qid}: verified={validated is not None} fallback={fallback} verdict={record['verdict']} elapsed={record['elapsed_s']}s")

    # Summary
    all_rows = results
    summary = {
        "n": len(all_rows),
        "verified": sum(1 for r in all_rows if r.get("verified")),
        "fallback": sum(1 for r in all_rows if r.get("fallback_to_base")),
        "changed_answer": sum(1 for r in all_rows if r.get("changed_answer")),
        "changed_verdict": sum(1 for r in all_rows if r.get("changed_verdict")),
        "mean_elapsed_s": round(sum(float(r.get("elapsed_s") or 0) for r in all_rows) / len(all_rows), 2) if all_rows else 0,
    }
    summary_path = out_path.with_suffix(".summary.json")
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("SUMMARY", json.dumps(summary, ensure_ascii=False))
    print("wrote", out_path, "and", summary_path)


if __name__ == "__main__":
    main()
