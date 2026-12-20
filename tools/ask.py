from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from admissions_rag.answer import DEFAULT_MODEL, OLLAMA_HOST, answer_question  # noqa: E402
from admissions_rag.retrieve import BM25Retriever  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")


def print_results(results):
    for i, item in enumerate(results, 1):
        print(f"[E{i}] {item['doc_id']} p.{item['page']} ({item['admission_year']}) score={item['score']:.2f}")
        print("   ", item["text"][:450].replace("\n", " "))
        print("   ", item["source_url"])


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask a question against the admission corpus")
    parser.add_argument("question")
    parser.add_argument("--year", type=int, default=None)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--host", default=OLLAMA_HOST)
    parser.add_argument("--evidence-only", action="store_true")
    args = parser.parse_args()

    retriever = BM25Retriever()
    if args.evidence_only:
        print_results(retriever.search(args.question, top_k=args.top_k, year=args.year))
        return

    try:
        out = answer_question(
            args.question,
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
        print("\n=== EVIDENCE ===")
        print_results(out["retrieved"])
    except Exception as exc:  # noqa: BLE001
        print(f"Không gọi được Ollama ({type(exc).__name__}: {exc}).")
        print("Kiểm tra: cài Ollama, chạy `ollama serve` (hoặc mở app Ollama) và `ollama pull qwen2.5:3b`.")
        print("\nCác bằng chứng truy xuất được (chưa có câu trả lời của LLM):")
        print_results(retriever.search(args.question, top_k=args.top_k, year=args.year))


if __name__ == "__main__":
    main()
