"""Rerun v3 and v4 with num_ctx 8192, following paper/RERUN_PLAN.md.

  preflight   check hashes, versions and every prompt length; sends one 1-token request per model
  run         generate 400 answers, run the frozen verifier, export blind cards
  cards       export the blind cards only (answers already generated)

Prints progress, token counts and card counts only: no scores, no verdicts.
"""
import contextlib
import hashlib
import io
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

import requests

import prompt_tokens as pt
from reproduce_claims import RES, ROOT, answer_labels, load

sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
import eval_answers  # noqa: E402
import make_holdout_v4_review as review  # noqa: E402
from admissions_rag import answer  # noqa: E402

OUT = ROOT / "paper/rerun_ctx8192"
NUM_CTX, NUM_PREDICT, TIMEOUT, SEED, CONTROLS = 8192, 256, 600, 20261225, 10
SETS, MODELS = ("v3", "v4"), ("3b", "7b")
HOST = answer.OLLAMA_HOST
SERVER_LOG = Path(os.environ.get("OLLAMA_SERVER_LOG") or Path(os.environ.get("LOCALAPPDATA", "")) / "Ollama/server.log")
OLD_MANIFEST = RES / "answer_holdout_v4_run_manifest.json"
BAD_LOG = re.compile(r"truncating input prompt|slot context shift|truncated = 1")


class Stop(SystemExit):
    """Not an Exception, so eval_answers.py cannot swallow it and carry on."""


def need(ok, message):
    if not ok:
        raise Stop(f"STOP: {message}")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def questions_file(s):
    return ROOT / f"eval/questions_holdout_{s}.jsonl"


def write_new(path, text):
    need(not path.exists(), f"{path} already exists")
    path.write_text(text, encoding="utf-8")


def dump(rows):
    return "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n"


class Guard:
    """Replaces answer.call_ollama: same request except num_ctx and timeout, plus the stop checks."""

    def __init__(self, tok):
        self.tok, self.calls = tok, []
        need(SERVER_LOG.is_file(), f"Ollama log not found: {SERVER_LOG} (set OLLAMA_SERVER_LOG)")
        self.log_pos, self.log_lines = SERVER_LOG.stat().st_size, []

    def tokens(self, prompt):
        return len(self.tok.encode(pt.TEMPLATE.format(prompt)).ids)

    def check_log(self):
        need(SERVER_LOG.stat().st_size >= self.log_pos, "Ollama restarted during the run (log was reset)")
        with SERVER_LOG.open("rb") as f:
            f.seek(self.log_pos)
            chunk = f.read()
        self.log_pos += len(chunk)
        lines = chunk.decode("utf-8", errors="replace").splitlines()
        self.log_lines += [x for x in lines if BAD_LOG.search(x) or "task.n_tokens" in x or "/api/generate" in x]
        bad = [x for x in lines if BAD_LOG.search(x)]
        need(not bad, f"Ollama cut a prompt: {bad[:1]}")

    def __call__(self, prompt, model, host=HOST, timeout=None, num_predict=NUM_PREDICT):
        n = self.tokens(prompt)
        need(n + NUM_PREDICT <= NUM_CTX, f"prompt too long: {n} tokens")
        body = {"model": model, "prompt": prompt, "stream": False,
                "options": {"temperature": 0, "num_ctx": NUM_CTX, "num_predict": num_predict}}
        for attempt in (1, 2, 3):  # infrastructure errors only; an answer is never regenerated
            try:
                resp = requests.post(f"{host.rstrip('/')}/api/generate", json=body, timeout=TIMEOUT)
                resp.raise_for_status()
                break
            except requests.RequestException as exc:
                self.calls.append({"model": model, "infrastructure_error": f"{type(exc).__name__}: {exc}"})
                print(f"  infrastructure error, attempt {attempt}/3: {type(exc).__name__}", file=sys.__stdout__, flush=True)
                need(attempt < 3, "three infrastructure errors on one prompt")
                time.sleep(10)
        data = resp.json()
        need(data.get("prompt_eval_count") == n, f"Ollama read {data.get('prompt_eval_count')} tokens, expected {n}")
        self.check_log()
        self.calls.append({"model": model, "prompt_tokens": n, "output_tokens": data.get("eval_count"),
                           "done_reason": data.get("done_reason")})
        return data.get("response", "")


def ollama_state():
    version = requests.get(f"{HOST}/api/version", timeout=10).json()["version"]
    digests = {m["name"]: m["digest"] for m in requests.get(f"{HOST}/api/tags", timeout=10).json()["models"]}
    return version, {f"qwen2.5:{m}": digests.get(f"qwen2.5:{m}") for m in MODELS}


def preflight(guard):
    old = json.loads(OLD_MANIFEST.read_text(encoding="utf-8"))
    version, digests = ollama_state()
    need(version == old["ollama_version"], f"Ollama is {version}, v4 ran on {old['ollama_version']}")
    need(digests == {k: v["digest"] for k, v in old["ollama_models"].items()}, "model digest changed")
    need(sha(ROOT / old["chunks_path"]) == old["chunks_sha256"], "chunks.jsonl changed")
    need(sha(questions_file("v4")) == old["questions_sha256"], "v4 questions changed")
    clean = lambda ref, *paths: subprocess.run(["git", "diff", "--quiet", ref, "--", *paths], cwd=ROOT).returncode == 0
    need(clean("verifier-v3-frozen-2026-12-22", "src/admissions_rag/candidate_verifier_v3.py"), "frozen verifier changed")
    need(clean(old["git_commit"], "src", "tools/eval_answers.py", "tools/run_verifier_v3.py",
               "eval/questions_holdout_v3.jsonl", "eval/questions_holdout_v4.jsonl"), "code or questions differ from the v4 run")
    need(clean("HEAD", "src", "tools", "eval"), "uncommitted changes in src, tools or eval")
    old_tokens = json.loads((ROOT / "paper/prompt_tokens.json").read_text(encoding="utf-8"))
    retriever, longest = eval_answers.BM25Retriever(), (0, "")
    for s in SETS:
        saved = load(RES / f"answer_holdout_{s}_qwen2.5-7b.jsonl")
        for i, q in load(questions_file(s)).items():
            ev = retriever.search(q["question"], top_k=5, year=q["admission_year"])
            need([(e["doc_id"], e["page"]) for e in ev] == [(e["doc_id"], e["page"]) for e in saved[i]["retrieved"]],
                 f"{i}: retrieved evidence changed")
            prompt = answer.build_prompt(q["question"], ev, q["admission_year"])
            n = guard.tokens(prompt)
            need(n == old_tokens[s]["rows"][i]["tokens"], f"{i}: prompt length changed")
            need(n + NUM_PREDICT <= NUM_CTX, f"{i}: {n} tokens do not fit")
            longest = max(longest, (n, prompt))
    print(f"200 prompts checked, longest {longest[0]} tokens, limit {NUM_CTX - NUM_PREDICT}", flush=True)
    ps = {}
    for m in MODELS:
        t0 = time.time()
        guard(longest[1], f"qwen2.5:{m}", num_predict=1)
        info = requests.get(f"{HOST}/api/ps", timeout=10).json()["models"]
        ps[m] = [{k: x.get(k) for k in ("name", "size", "size_vram", "context_length")}
                 for x in info if x["name"] == f"qwen2.5:{m}"]
        need(ps[m] and ps[m][0]["context_length"] == NUM_CTX, f"{m} not loaded with num_ctx {NUM_CTX}")
        print(f"{m}: longest prompt read whole in {time.time() - t0:.0f}s, "
              f"{ps[m][0]['size_vram'] / ps[m][0]['size']:.0%} in GPU memory", flush=True)
    return {"ollama_version": version, "digests": digests, "ollama_ps": ps, "longest_prompt": longest[0],
            "sha256": {"chunks": old["chunks_sha256"], "questions_v3": sha(questions_file("v3")),
                       "questions_v4": old["questions_sha256"], "answer.py": sha(ROOT / "src/admissions_rag/answer.py"),
                       "this_script": sha(__file__)},
            "git_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
            "options": {"num_ctx": NUM_CTX, "num_predict": NUM_PREDICT, "temperature": 0, "seed": None,
                        "timeout_s": TIMEOUT, "max_retries": 1}}


def generate(guard, s, m):
    """Run the original eval_answers.py with only the Ollama call replaced."""
    path, start = OUT / f"answer_{s}_{m}.jsonl", len(guard.calls)
    need(not path.exists(), f"{path} already exists")
    print(f"{datetime.now():%H:%M} {s} {m}: started", flush=True)

    class Progress(io.StringIO):  # the original prints verdicts and answers; show only a counter
        done = 0

        def reconfigure(self, **_):
            pass

        def write(self, text):
            if re.match(r"[HW]\d{3}: ", text):
                self.done += 1
                if self.done % 10 == 0:
                    print(f"{datetime.now():%H:%M} {s} {m}: {self.done}/100", file=sys.__stdout__, flush=True)
            return len(text)

    argv, sys.argv = sys.argv, ["eval_answers.py", "--questions", str(questions_file(s)), "--retriever", "bm25",
                                "--top-k", "5", "--model", f"qwen2.5:{m}", "--out", str(path)]
    answer.call_ollama, original = guard, answer.call_ollama
    try:
        with contextlib.redirect_stdout(Progress()):
            eval_answers.main()
    finally:
        sys.argv, answer.call_ollama = argv, original
    path.with_suffix(".summary.json").unlink()  # holds a score; the final report recomputes it
    rows = load(path)
    need(len(rows) == 100 and all("attempts" in r for r in rows.values()), f"{s} {m}: a question raised an error")
    calls = [c for c in guard.calls[start:] if "prompt_tokens" in c]
    need(len(calls) == sum(r["attempts"] for r in rows.values()), f"{s} {m}: call count does not match")
    pos = 0
    for r in rows.values():
        r["num_ctx"], r["calls"] = NUM_CTX, calls[pos:pos + r["attempts"]]
        pos += r["attempts"]
    path.write_text(dump(rows.values()), encoding="utf-8")


def verify(s):
    out = OUT / f"verifier_{s}.jsonl"
    need(not out.exists(), f"{out} already exists")
    with tempfile.TemporaryDirectory() as tmp:  # the summary shows rescue counts, so it is not kept
        subprocess.run([sys.executable, str(ROOT / "tools/run_verifier_v3.py"), "--questions", str(questions_file(s)),
                        "--base", str(OUT / f"answer_{s}_7b.jsonl"), "--alt", str(OUT / f"answer_{s}_3b.jsonl"),
                        "--out", str(out), "--summary", str(Path(tmp) / "s.json")],
                       check=True, stdout=subprocess.DEVNULL, env={**os.environ, "PYTHONIOENCODING": "utf-8"})


def plan_cards(old, new, labels):
    """Apply section 6 of the plan. Keys are (set, question id, model).

    Returns (kept labels, cards to score {(set, id, answer): [models]}, control candidates).
    """
    kept, todo, by_text = {}, {}, {}
    for k, r in new.items():
        if r["valid_json"] and old[k]["valid_json"] and (r["verdict"], r["answer"]) == (old[k]["verdict"], old[k]["answer"]):
            kept[k] = labels[k]
            by_text[(*k[:2], r["answer"])] = labels[k]
    controls = sorted(by_text)
    for k, r in new.items():
        if k in kept:
            continue
        text = (*k[:2], r["answer"])
        if not r["valid_json"]:
            kept[k] = "incorrect"
        elif text in by_text:
            kept[k] = by_text[text]
        else:
            todo.setdefault(text, []).append(k[2])
    return kept, todo, controls


def self_check():
    row = lambda v, a, ok=True: {"valid_json": ok, "verdict": v, "answer": a}
    old = {("v4", "W1", "3b"): row("entailed", "a"), ("v4", "W1", "7b"): row("entailed", "b"),
           ("v4", "W2", "3b"): row("entailed", "a"), ("v4", "W2", "7b"): row("entailed", "b"),
           ("v4", "W3", "3b"): row("entailed", "a"), ("v4", "W3", "7b"): row("entailed", "b")}
    new = {("v4", "W1", "3b"): row("entailed", "a"), ("v4", "W1", "7b"): row("insufficient", "a"),
           ("v4", "W2", "3b"): row("entailed", "c"), ("v4", "W2", "7b"): row("entailed", "c"),
           ("v4", "W3", "3b"): row(None, None, False), ("v4", "W3", "7b"): row("insufficient", "b")}
    kept, todo, controls = plan_cards(old, new, dict.fromkeys(old, "correct"))
    assert kept == {("v4", "W1", "3b"): "correct", ("v4", "W1", "7b"): "correct", ("v4", "W3", "3b"): "incorrect"}
    assert todo == {("v4", "W2", "c"): ["3b", "7b"], ("v4", "W3", "b"): ["7b"]}
    assert controls == [("v4", "W1", "a")]


def page(cards):
    html = review.build_html(cards, "admissions_rag_rerun_ctx8192_v1", len(cards))
    edits = {  # the v4 page describes its own sample; correct what no longer applies
        r"Chấm câu trả lời — Held-out v4 \(ẩn tên hệ\)": "Chấm câu trả lời — chạy lại num_ctx 8192 (ẩn tên hệ)",
        r"Held-out v4 — thẻ cần người kiểm \(ẩn tên hệ\)": "Chạy lại num_ctx 8192 — thẻ cần chấm (ẩn tên hệ)",
        r'<p class="sub">Held-out v4 · ': '<p class="sub">Held-out v3 và v4 trộn chung · ',
        r"<p><strong>Bộ thẻ:</strong>.*?</p>": "<p><strong>Không dùng gợi ý AI khi chấm.</strong> Nếu có dùng, ghi "
                                                "<code>AI</code> vào ô ghi chú của thẻ đó. Không mở <code>cards_key.jsonl</code> "
                                                "trước khi chấm xong.</p>",
        r'<div class="toc">.*?</div>': "",
        r'<option value="table">table</option>': "".join(
            f'<option value="{t}">{t}</option>' for t in ("table", "lookup", "condition", "numeric", "version")),
        r"admissions-rag holdout_v4_human_review": "admissions-rag rerun_ctx8192",
        r"review_holdout_v4_\$": "review_rerun_ctx8192_$",
    }
    for pattern, text in edits.items():
        html, n = re.subn(pattern, lambda _: text, html, flags=re.S)
        need(n >= 1, f"review page template changed: {pattern}")
    return html


def export_cards():
    old, new, labels, qs = {}, {}, {}, {}
    for s in SETS:
        qs[s] = load(questions_file(s))
        for m in MODELS:
            saved, fresh = load(RES / f"answer_holdout_{s}_qwen2.5-{m}.jsonl"), load(OUT / f"answer_{s}_{m}.jsonl")
            need(set(saved) == set(fresh) == set(qs[s]), f"{s} {m}: question ids differ")
            lab = answer_labels(load(RES / pt.LABELS[s].format(m)))
            for i in qs[s]:
                old[s, i, m], new[s, i, m], labels[s, i, m] = saved[i], fresh[i], lab[i]
    kept, todo, candidates = plan_cards(old, new, labels)
    rng = random.Random(SEED)
    picked = [(c, None) for s in SETS for c in rng.sample([x for x in candidates if x[0] == s],
                                                         min(CONTROLS, sum(x[0] == s for x in candidates)))]
    items = [(k, models) for k, models in sorted(todo.items())] + picked
    rng.shuffle(items)
    cards, key = [], []
    for n, ((s, i, text), models) in enumerate(items, 1):
        q = qs[s][i]
        cards.append({"card_id": f"R{n:03d}", **{k: q[k] for k in ("question", "gold_answer", "gold_label", "question_type",
                      "admission_year", "gold_evidence")}, "answer": text, "valid_json": True})
        key.append({"card_id": f"R{n:03d}", "set": s, "question_id": i, "answer": text,
                    "kind": "score" if models else "control", "models": models})
    for name in ("cards.jsonl", "cards.html", "cards_key.jsonl"):
        need(not (OUT / name).exists(), f"{name} already exists")
    write_new(OUT / "cards.html", page(cards))
    write_new(OUT / "cards.jsonl", dump(cards))
    write_new(OUT / "cards_key.jsonl", dump(key))
    print(f"cards to score: {len(cards)}, of which {len(picked)} controls", flush=True)


def main():
    command = sys.argv[1] if len(sys.argv) == 2 else ""
    need(command in ("preflight", "run", "cards"), "use one of: preflight, run, cards")
    sys.stdout.reconfigure(encoding="utf-8")
    self_check()
    if command == "cards":
        return export_cards()
    guard = Guard(pt.build_tokenizer(pt.read_vocab("qwen2.5:3b")))
    manifest = {"started_at": datetime.now().astimezone().isoformat(timespec="seconds"), **preflight(guard)}
    if command == "preflight":
        return print("preflight passed", flush=True)
    need(not OUT.exists(), f"{OUT} already exists")
    OUT.mkdir()
    write_new(OUT / "manifest.json", json.dumps(manifest, indent=2) + "\n")
    try:
        for m in MODELS:
            for s in SETS:
                generate(guard, s, m)
        need(ollama_state() == (manifest["ollama_version"], manifest["digests"]), "Ollama changed during the run")
        manifest["completed_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
    finally:
        (OUT / "ollama_log_extract.txt").write_text("\n".join(guard.log_lines) + "\n", encoding="utf-8")
        manifest["infrastructure_errors"] = [c for c in guard.calls if "infrastructure_error" in c]
        (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    for s in SETS:
        verify(s)
    export_cards()
    print("done", flush=True)


if __name__ == "__main__":
    main()
