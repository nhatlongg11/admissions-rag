from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from admissions_rag.answer import DEFAULT_MODEL, OLLAMA_HOST, answer_question, check_grounding  # noqa: E402
from admissions_rag.dense import DenseRetriever, HybridRetriever  # noqa: E402
from admissions_rag.retrieve import BM25Retriever  # noqa: E402
from admissions_rag.verify import verify_citations  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")


def print_results(results):
    for i, item in enumerate(results, 1):
        print(f"[E{i}] {item['doc_id']} p.{item['page']} ({item['admission_year']}) score={item['score']:.2f}")
        print("   ", item["text"][:450].replace("\n", " "))
        print("   ", item["source_url"])


def load_question(qid: str):
    path = ROOT / "eval" / "questions.jsonl"
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            if row["id"] == qid:
                return row
    raise SystemExit(f"Không tìm thấy câu {qid} trong {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask a question against the admission corpus")
    parser.add_argument("question", nargs="?", help="Câu hỏi (hoặc dùng --id để tránh lỗi encoding PowerShell)")
    parser.add_argument("--id", help="ID câu hỏi trong eval/questions.jsonl, ví dụ Q001")
    parser.add_argument("--year", type=int, default=None)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--retriever", choices=["bm25", "dense", "hybrid"], default="bm25")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--host", default=OLLAMA_HOST)
    parser.add_argument("--max-retries", type=int, default=1)
    parser.add_argument("--evidence-only", action="store_true")
    parser.add_argument("--verify-citations", action="store_true")
    parser.add_argument("--show-gold", action="store_true", help="In gold answer/evidence nếu dùng --id")
    args = parser.parse_args()

    row = None
    if args.id:
        row = load_question(args.id)
        question = row["question"]
        if args.year is None:
            args.year = row.get("admission_year")
        print(f"Câu {args.id}: {question}")
        if args.show_gold:
            print(f"[GOLD] {row.get('gold_label')} | {row.get('gold_answer')}")
    elif args.question:
        question = args.question
    else:
        parser.error("Cần truyền question hoặc --id")
        return

    if args.retriever == "bm25":
        retriever = BM25Retriever()
    elif args.retriever == "dense":
        retriever = DenseRetriever()
    else:
        retriever = HybridRetriever()
    if args.evidence_only:
        print_results(retriever.search(question, top_k=args.top_k, year=args.year))
        return

    try:
        out = answer_question(
            question,
            retriever,
            year=args.year,
            top_k=args.top_k,
            model=args.model,
            host=args.host,
            max_retries=args.max_retries,
        )
        print("=== RAW LLM OUTPUT (last attempt) ===")
        print(out["raw"])
        if out["validated"] is not None:
            print("\n=== VALIDATED JSON ===")
            print(json.dumps(out["validated"].model_dump(), ensure_ascii=False, indent=2))
            warnings = check_grounding(out["validated"], out["retrieved"])
            if warnings:
                print("\n[CITATION WARNINGS]")
                for warning in warnings:
                    print(" -", warning)
            if args.verify_citations:
                verification = verify_citations(
                    question, out["validated"], out["retrieved"], model=args.model, host=args.host
                )
                print("\n=== SEMANTIC CITATION VERIFICATION ===")
                if verification["report"] is not None:
                    print(json.dumps(verification["report"].model_dump(), ensure_ascii=False, indent=2))
                else:
                    print("[ERROR]", verification["error"])
        else:
            print(f"\n[WARN] Output không hợp lệ sau {len(out['attempts'])} lần thử: {out['error']}")
            if out.get("parsed") is not None:
                print(json.dumps(out["parsed"], ensure_ascii=False, indent=2))
        if len(out["attempts"]) > 1:
            print("\n=== VALIDATION ATTEMPTS ===")
            for attempt in out["attempts"]:
                print(f"attempt {attempt['attempt']}: {attempt['error'] or 'OK'}")
        print("\n=== EVIDENCE ===")
        print_results(out["retrieved"])
    except Exception as exc:  # noqa: BLE001
        print(f"Không gọi được Ollama ({type(exc).__name__}: {exc}).")
        print("Kiểm tra: cài Ollama, chạy `ollama serve` (hoặc mở app Ollama) và `ollama pull qwen2.5:3b`.")
        print("\nCác bằng chứng truy xuất được (chưa có câu trả lời của LLM):")
        print_results(retriever.search(question, top_k=args.top_k, year=args.year))


if __name__ == "__main__":
    main()
