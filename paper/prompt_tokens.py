"""Token counts and truncation of every rebuilt v3/v4 prompt. Generates no answers.

The tokenizer is read from the local Ollama model files. v4 counts are checked against the log
of the original run (paper/ollama_v4_log_extract.txt). Writes paper/prompt_tokens.json.
"""
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from gguf import GGUFReader
from tokenizers import AddedToken, Regex, Tokenizer, decoders, models, pre_tokenizers

from reproduce_claims import RES, ROOT, answer_labels, load, predictions, strict

sys.path.insert(0, str(ROOT / "src"))
from admissions_rag.answer import build_prompt  # noqa: E402
from admissions_rag.ingest import normalize_text  # noqa: E402
from admissions_rag.retrieve import BM25Retriever  # noqa: E402

NUM_CTX, NUM_PREDICT, KEEP = 4096, 256, 4  # answer.py settings in the original runs (up to 32f4d90); Ollama's default num_keep
TAIL = 2046  # Ollama 0.40.25, llm/llama_server.go: over 4095 tokens, keep the first 4 and last 2046
SYSTEM = "You are Qwen, created by Alibaba Cloud. You are a helpful assistant."
TEMPLATE = "<|im_start|>system\n" + SYSTEM + "<|im_end|>\n<|im_start|>user\n{}<|im_end|>\n<|im_start|>assistant\n"
QWEN2_SPLIT = (r"(?i:'s|'t|'re|'ve|'m|'ll|'d)|[^\r\n\p{L}\p{N}]?\p{L}+|\p{N}| ?[^\s\p{L}\p{N}]+[\r\n]*"
               r"|\s*[\r\n]+|\s+(?!\S)|\s+")
LABELS = {"v3": "answer_scoring_holdout_v3_{}.jsonl", "v4": "answer_scoring_holdout_v4_post_review_{}.jsonl"}


def read_vocab(model):
    modelfile = subprocess.run(["ollama", "show", model, "--modelfile"], capture_output=True, check=True)
    path = re.search(r"^FROM (.+)$", modelfile.stdout.decode("utf-8"), re.M)[1].strip()
    fields = GGUFReader(path).fields
    return tuple(fields[f"tokenizer.ggml.{k}"].contents() for k in ("tokens", "merges", "token_type"))


def build_tokenizer(vocab):
    tokens, merges, types = vocab
    tok = Tokenizer(models.BPE({t: i for i, t in enumerate(tokens)}, [tuple(m.split(" ")) for m in merges]))
    tok.pre_tokenizer = pre_tokenizers.Sequence([
        pre_tokenizers.Split(Regex(QWEN2_SPLIT), "isolated"),
        pre_tokenizers.ByteLevel(add_prefix_space=False, use_regex=False)])
    tok.decoder = decoders.ByteLevel()
    tok.add_special_tokens([AddedToken(t, normalized=False, special=True)
                            for t, k in zip(tokens, types) if k == 3])
    return tok


def read_log():
    """One entry per original v4 request, in order: full token count, truncated, context shifted."""
    out, cur = [], {"shift": False, "cut": False}
    for line in (ROOT / "paper/ollama_v4_log_extract.txt").read_text(encoding="utf-8").splitlines():
        if m := re.search(r"limit=(\d+) prompt=(\d+) keep=(\d+)", line):
            assert (int(m[1]), int(m[3])) == (KEEP + TAIL, KEEP)
            cur.update(tokens=int(m[2]), cut=True)
        elif (m := re.search(r"task\.n_tokens = (\d+)", line)) and not cur["cut"]:
            cur["tokens"] = int(m[1])
        elif "slot context shift" in line:
            cur["shift"] = True
        elif "/api/generate" in line:
            out.append(cur)
            cur = {"shift": False, "cut": False}
    return out


def squash(text):  # same matching rule as tools/evaluate_retrieval.py
    return re.sub(r"\s+", " ", normalize_text(text)).strip()


def pct(flags, ids):
    return {"n": len(ids), "strict": sum(flags[i] for i in ids)}


def main():
    vocab, vocab7 = read_vocab("qwen2.5:3b"), read_vocab("qwen2.5:7b")
    n = len(vocab[0])  # the 7B list only adds padding entries at the end
    assert vocab == (vocab7[0][:n], vocab7[1], vocab7[2][:n]), "3B and 7B tokenizers differ"
    assert all(t.startswith("[PAD") for t in vocab7[0][n:])
    tok, bm25, result = build_tokenizer(vocab), BM25Retriever(), {}
    log = read_log()
    for name in ("v3", "v4"):
        qs, preds = load(ROOT / f"eval/questions_holdout_{name}.jsonl"), predictions(name)
        rows = {}
        for i, q in qs.items():
            ev = bm25.search(q["question"], top_k=5, year=q["admission_year"])
            for m in ("3b", "7b"):
                assert [(e["doc_id"], e["page"]) for e in ev] == \
                    [(e["doc_id"], e["page"]) for e in preds[m][i]["retrieved"]], i
            ids = tok.encode(TEMPLATE.format(build_prompt(q["question"], ev, q["admission_year"]))).ids
            show = lambda x: squash(tok.decode(x, skip_special_tokens=False))
            full, cut = show(ids), len(ids) > NUM_CTX - 1
            seen = show(ids[:KEEP]) + " " + show(ids[-TAIL:]) if cut else full
            quotes = [squash(e["quote"]) for e in q["gold_evidence"]]
            asked, rules = "Câu hỏi: " + squash(q["question"]), "Quy tắc: 1. verdict phải là"
            assert asked in full and rules in full, i
            rows[i] = {"type": q["question_type"], "tokens": len(ids), "over_budget": len(ids) > NUM_CTX - NUM_PREDICT,
                       "cut": cut, "question_seen": asked in seen, "rules_seen": rules in seen,
                       "evidence_headers_seen": len(re.findall(r"\[E\d\] doc_id=", seen)),
                       "quote_retrieved": any(x in full for x in quotes) if quotes else None,
                       "quote_seen": any(x in seen for x in quotes) if quotes else None}
        if name == "v4":
            pos = 0
            for m in ("3b", "7b"):
                for i in qs:
                    entry = log[pos]
                    assert (entry["tokens"], entry["cut"]) == (rows[i]["tokens"], rows[i]["cut"]), (m, i, entry)
                    rows[i][f"shift_{m}"] = entry["shift"]
                    pos += preds[m][i]["attempts"]  # a retry sends one extra, shorter prompt
            assert pos == len(log)
        labels = {m: answer_labels(load(RES / LABELS[name].format(m))) for m in ("3b", "7b")}
        source = {i: preds["v3"][i]["source"][:2] for i in qs}
        labels["v3"] = {i: labels[source[i]][i] for i in qs}
        flags = {n: {i: strict(qs[i], preds[n][i], labels[n][i]) for i in qs} for n in labels}
        for i in qs:
            for n in flags:
                rows[i][n] = {"verdict": preds[n][i]["verdict"], "label": labels[n][i], "strict": flags[n][i]}
        pick = lambda f: [i for i in qs if f(rows[i])]
        cut, whole = pick(lambda r: r["cut"]), pick(lambda r: not r["cut"])
        types = sorted({r["type"] for r in rows.values()})
        verdicts = lambda n, ids: dict(Counter(str(rows[i][n]["verdict"]) for i in ids))
        result[name] = {
            "tokens_min_median_max": [f([r["tokens"] for r in rows.values()]) for f in
                                      (min, lambda x: sorted(x)[len(x) // 2], max)],
            "over_3840": len(pick(lambda r: r["over_budget"])), "cut": len(cut), "cut_ids": cut,
            "near_limit_ids": pick(lambda r: r["over_budget"] and not r["cut"]),
            "shift_ids": {m: pick(lambda r: r.get(f"shift_{m}")) for m in ("3b", "7b")} if name == "v4" else None,
            "cut_by_type": {t: sum(rows[i]["type"] == t for i in cut) for t in types},
            "cut_question_lost": sum(not rows[i]["question_seen"] for i in cut),
            "cut_rules_lost": sum(not rows[i]["rules_seen"] for i in cut),
            "cut_quote_retrieved": sum(bool(rows[i]["quote_retrieved"]) for i in cut),
            "cut_quote_lost_ids": [i for i in cut if rows[i]["quote_retrieved"] and not rows[i]["quote_seen"]],
            "quote_seen_by_type": {t: [sum(bool(r["quote_seen"]) for r in rows.values() if r["type"] == t),
                                       sum(bool(r["quote_retrieved"]) for r in rows.values() if r["type"] == t),
                                       sum(r["type"] == t for r in rows.values())] for t in types},
            "strict_cut": {n: pct(flags[n], cut) for n in flags},
            "strict_whole": {n: pct(flags[n], whole) for n in flags},
            "strict_by_type_cut": {n: {t: pct(flags[n], [i for i in cut if rows[i]["type"] == t]) for t in types} for n in flags},
            "strict_by_type_whole": {n: {t: pct(flags[n], [i for i in whole if rows[i]["type"] == t]) for t in types} for n in flags},
            "verdicts_cut": {n: verdicts(n, cut) for n in flags},
            "abstain_wrong": {n: {k: sum(rows[i][n]["verdict"] == "insufficient" and qs[i]["gold_label"] != "insufficient"
                                         for i in ids) for k, ids in (("cut", cut), ("whole", whole))} for n in flags},
            "abstain_wrong_quote_seen": {n: sum(rows[i][n]["verdict"] == "insufficient" and bool(rows[i]["quote_seen"])
                                                for i in qs) for n in flags},
            "v3_fixed_broken_cut": [[i for i in cut if flags["v3"][i] and not flags["7b"][i]],
                                    [i for i in cut if flags["7b"][i] and not flags["v3"][i]]],
            "rows": rows,
        }
    result["v4_log_requests_matched"] = len(log)
    (ROOT / "paper/prompt_tokens.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for name in ("v3", "v4"):
        rows = result[name].pop("rows")
        for k, v in result[name].items():
            print(name, k, json.dumps(v))
        for i in result[name]["cut_ids"]:
            r = rows[i]
            print(i, r["type"], r["tokens"], "Q", r["question_seen"], "ev", r["evidence_headers_seen"], "quote",
                  r["quote_retrieved"], r["quote_seen"], *(f"{n}:{r[n]['verdict']}/{r[n]['label']}" for n in ("3b", "7b", "v3")))


if __name__ == "__main__":
    main()
