from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from admissions_rag.answer import DEFAULT_MODEL, OLLAMA_HOST, answer_question, parse_json_response  # noqa: E402
from admissions_rag.retrieve import BM25Retriever  # noqa: E402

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
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--host", default=OLLAMA_HOST)
    parser.add_argument("--evidence-only", action="store_true")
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

    retriever = BM25Retriever()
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
        )
        print("=== RAW LLM OUTPUT ===")
        print(out["raw"])
        if out["parsed"] is not None:
            print("\n=== PARSED JSON ===")
            print(json.dumps(out["parsed"], ensure_ascii=False, indent=2))
        else:
            print("\n[WARN] Không parse được JSON từ output của model.")
        print("\n=== EVIDENCE ===")
        print_results(out["retrieved"])
    except Exception as exc:  # noqa: BLE001
        print(f"Không gọi được Ollama ({type(exc).__name__}: {exc}).")
        print("Kiểm tra: cài Ollama, chạy `ollama serve` (hoặc mở app Ollama) và `ollama pull qwen2.5:3b`.")
        print("\nCác bằng chứng truy xuất được (chưa có câu trả lời của LLM):")
        print_results(retriever.search(question, top_k=args.top_k, year=args.year))


if __name__ == "__main__":
    main()
