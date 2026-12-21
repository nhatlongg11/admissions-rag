from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from admissions_rag.answer import DEFAULT_MODEL, answer_question, check_grounding  # noqa: E402
from admissions_rag.dense import DenseRetriever, HybridRetriever  # noqa: E402
from admissions_rag.ingest import normalize_text  # noqa: E402
from admissions_rag.retrieve import BM25Retriever  # noqa: E402
from admissions_rag.verify import verify_citations  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
DEFAULT_IDS = ["Q001", "Q003", "Q005", "Q006", "Q008", "Q013", "Q018"]


def load_questions(path: Path | None = None) -> dict[str, dict]:
    path = path or (ROOT / "eval" / "questions.jsonl")
    return {
        row["id"]: row
        for row in (json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
    }


def squash(text: str) -> str:
    return " ".join(normalize_text(text).split())


def gold_sentences(q: dict) -> list[tuple[str, str]]:
    sentences: list[tuple[str, str]] = []
    for ev in q.get("gold_evidence") or []:
        for sentence in re.split(r"(?<=[.;!?])\s+", squash(ev["quote"])):
            sentence = sentence.strip()
            if len(sentence) >= 25:
                sentences.append((ev["doc_id"], sentence))
    return sentences


def main() -> None:
    parser = argparse.ArgumentParser(description="Run answer-level smoke evaluation and save JSONL results")
    parser.add_argument("--ids", default="", help="Danh sách ID cách nhau bởi dấu phẩy; bỏ trống = smoke IDs hoặc toàn bộ khi dùng --questions")
    parser.add_argument("--questions", default="", help="Đường dẫn question JSONL (mặc định eval/questions.jsonl)")
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--retriever", choices=["bm25", "dense", "hybrid"], default="bm25")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--max-retries", type=int, default=1)
    parser.add_argument("--verify-citations", action="store_true")
    parser.add_argument("--out", default=str(ROOT / "eval" / "results" / "answer_smoke_v1.jsonl"))
    args = parser.parse_args()

    questions_path = Path(args.questions) if args.questions else (ROOT / "eval" / "questions.jsonl")
    questions = load_questions(questions_path)
    if args.ids:
        ids = [x.strip() for x in args.ids.split(",") if x.strip()]
    elif args.questions:
        ids = sorted(questions)
    else:
        ids = DEFAULT_IDS
    if args.retriever == "bm25":
        retriever = BM25Retriever()
    elif args.retriever == "dense":
        retriever = DenseRetriever()
    else:
        retriever = HybridRetriever()
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    summary = {"n": 0, "valid": 0, "verdict_match_gold": 0, "errors": 0}
    with out_path.open("w", encoding="utf-8") as f:
        for qid in [x.strip() for x in ids if x.strip()]:
            if qid not in questions:
                print(f"[skip] không tìm thấy {qid}")
                continue
            q = questions[qid]
            start = time.perf_counter()
            try:
                out = answer_question(
                    q["question"], retriever, year=q.get("admission_year"),
                    top_k=args.top_k, model=args.model, max_retries=args.max_retries,
                )
                elapsed = time.perf_counter() - start
                validated = out["validated"]
                answer = validated.model_dump() if validated else None
                cited = []
                support_flags: list[bool] = []
                covered: set[int] = set()
                gold_sents = gold_sentences(q)
                if validated:
                    for eid in validated.evidence_ids:
                        idx = int(eid[1:]) - 1
                        if 0 <= idx < len(out["retrieved"]):
                            item = out["retrieved"][idx]
                            cited.append({"evidence_id": eid, "doc_id": item["doc_id"], "page": item["page"]})
                            text_s = squash(item["text"])
                            matched = [
                                j for j, (doc_id, sentence) in enumerate(gold_sents)
                                if doc_id == item["doc_id"] and sentence in text_s
                            ]
                            support_flags.append(bool(matched))
                            covered.update(matched)
                citation_precision = (
                    sum(support_flags) / len(support_flags) if support_flags else None
                )
                gold_coverage = (len(covered) / len(gold_sents)) if gold_sents else None
                grounding = check_grounding(validated, out["retrieved"]) if validated else []
                semantic = None
                semantic_error = None
                if args.verify_citations and validated:
                    verification = verify_citations(
                        q["question"], validated, out["retrieved"], model=args.model
                    )
                    if verification["report"] is not None:
                        semantic = verification["report"].model_dump()
                    else:
                        semantic_error = verification["error"]
                record = {
                    "id": qid,
                    "question": q["question"],
                    "gold_answer": q["gold_answer"],
                    "gold_label": q["gold_label"],
                    "admission_year": q["admission_year"],
                    "model": args.model,
                    "retriever": args.retriever,
                    "top_k": args.top_k,
                    "elapsed_s": round(elapsed, 1),
                    "valid_json": validated is not None,
                    "verdict": answer["verdict"] if answer else None,
                    "answer": answer["answer"] if answer else None,
                    "evidence_ids": answer["evidence_ids"] if answer else None,
                    "missing": answer["missing"] if answer else None,
                    "verdict_matches_gold": (answer["verdict"] == q["gold_label"]) if answer else None,
                    "manual_answer_correct": None,
                    "citation_precision": round(citation_precision, 3) if citation_precision is not None else None,
                    "citation_gold_sentence_coverage": round(gold_coverage, 3) if gold_coverage is not None else None,
                    "grounding_warnings": grounding,
                    "semantic_citations": semantic,
                    "semantic_citation_error": semantic_error,
                    "cited_evidence": cited,
                    "attempts": len(out["attempts"]),
                    "error": out["error"],
                    "raw_outputs": out["raw_outputs"],
                    "retrieved": [
                        {"evidence_id": f"E{i}", "doc_id": item["doc_id"], "page": item["page"]}
                        for i, item in enumerate(out["retrieved"], 1)
                    ],
                }
                print(f"{qid}: valid={validated is not None} verdict={record['verdict']} "
                      f"gold={q['gold_label']} answer={record['answer']!r} elapsed={record['elapsed_s']}s")
            except Exception as exc:  # noqa: BLE001
                record = {
                    "id": qid,
                    "question": q["question"],
                    "gold_answer": q["gold_answer"],
                    "gold_label": q["gold_label"],
                    "admission_year": q["admission_year"],
                    "model": args.model,
                    "top_k": args.top_k,
                    "elapsed_s": round(time.perf_counter() - start, 1),
                    "valid_json": False,
                    "error": f"{type(exc).__name__}: {exc}",
                }
                summary["errors"] += 1
                print(f"{qid}: ERROR {record['error']}")
            summary["n"] += 1
            summary["valid"] += int(bool(record.get("valid_json")))
            summary["verdict_match_gold"] += int(bool(record.get("verdict_matches_gold")))
            rows.append(record)
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
            f.flush()
    cps = [r["citation_precision"] for r in rows if r.get("citation_precision") is not None]
    summary["citation_precision_avg"] = round(sum(cps) / len(cps), 3) if cps else None
    summary["records_with_grounding_warnings"] = sum(1 for r in rows if r.get("grounding_warnings"))
    sem = [r for r in rows if r.get("semantic_citations")]
    summary["semantic_checked"] = len(sem)
    summary["semantic_overall_supported"] = sum(
        1 for r in sem if r["semantic_citations"].get("overall_supported")
    )
    summary["semantic_errors"] = sum(1 for r in rows if r.get("semantic_citation_error"))
    summary_path = out_path.with_suffix(".summary.json")
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("SUMMARY:", json.dumps(summary, ensure_ascii=False))
    print("wrote", out_path, "and", summary_path)


if __name__ == "__main__":
    main()
