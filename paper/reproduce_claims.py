"""Recompute the CLAUDE.md starting numbers from saved outputs (standard library only).

Strict is recomputed from question gold + saved prediction + saved answer label; the
stored strict/verdict fields are only cross-checked. Writes paper/claims_numbers.json.
Optional: --rerun-v3/--rerun-v4 compare a fresh verifier run with the saved one.
"""
import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "eval" / "results"
SYSTEMS = ("3b", "7b", "v3")
DECISION = {"ok": "correct", "fix": "partial", "reject": "incorrect"}
# Values stated in CLAUDE.md, used only for comparison.
EXPECTED = {
    "v3_strict": {"3b": 59, "7b": 76, "v3": 80},
    "v4_strict": {"3b": 18, "7b": 40, "v3": 28},
    "v4_unanswerable_strict": {"3b": 5, "7b": 25, "v3": 10},
    "v3_mcnemar_p": 0.125,
    "v4_types": {"insufficient": 30, "negation": 15, "table": 55},
}


def load(path):
    rows = [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    by_id = {r["id"]: r for r in rows}
    assert len(by_id) == len(rows), f"duplicate ids in {path}"
    return by_id


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p from the two discordant counts."""
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, k) for k in range(min(b, c) + 1)) / 2**n)


def strict(question, pred, label):
    return bool(pred["valid_json"]) and label == "correct" and pred["verdict"] == question["gold_label"]


def predictions(s):
    out = {m: load(RES / f"answer_holdout_{s}_qwen2.5-{m}.jsonl") for m in ("3b", "7b")}
    out["v3"] = load(RES / f"verifier_v3_final_holdout_{s}.jsonl")
    return out


def score(questions, preds, labels):
    for name in SYSTEMS:
        assert set(preds[name]) == set(labels[name]) == set(questions), f"id mismatch: {name}"
        assert all(v in DECISION.values() for v in labels[name].values()), f"bad label: {name}"
    return {n: {q: strict(questions[q], preds[n][q], labels[n][q]) for q in questions} for n in SYSTEMS}


def total(flags, ids):
    return {n: sum(flags[n][q] for q in ids) for n in SYSTEMS}


def versus_7b(flags):
    fixed = sorted(q for q in flags["v3"] if flags["v3"][q] and not flags["7b"][q])
    broken = sorted(q for q in flags["v3"] if flags["7b"][q] and not flags["v3"][q])
    return fixed, broken


def answer_labels(rows):
    return {q: r["answer_correct"] for q, r in rows.items()}


def compare_rerun(saved, path):
    new = load(path)
    drop = lambda r: {k: v for k, v in r.items() if k != "elapsed_s"}
    return sorted(q for q in saved.keys() | new.keys() if drop(saved.get(q, {})) != drop(new.get(q, {})))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rerun-v3")
    ap.add_argument("--rerun-v4")
    args = ap.parse_args()
    assert (mcnemar_exact(4, 0), mcnemar_exact(0, 0), mcnemar_exact(1, 1)) == (0.125, 1.0, 1.0)
    out, problems = {}, []

    # Held-out v3 set. The verifier selects an answer, so it inherits that answer's label.
    qs = load(ROOT / "eval/questions_holdout_v3.jsonl")
    preds = predictions("v3")
    scored = {m: load(RES / f"answer_scoring_holdout_v3_{m}.jsonl") for m in ("3b", "7b")}
    labels = {m: answer_labels(scored[m]) for m in scored}
    labels["v3"] = {}
    for q, r in preds["v3"].items():
        m = r["source"][:2]
        assert r["answer"] == preds[m][q]["answer"], f"{q}: v3 answer is not the {m} answer"
        labels["v3"][q] = labels[m][q]
    flags = score(qs, preds, labels)
    problems += [f"v3 {m} {q}: stored strict differs" for m in scored for q in qs
                 if scored[m][q]["strict_correct"] != flags[m][q]]
    fixed, broken = versus_7b(flags)
    out["v3_strict"] = total(flags, qs)
    out["v3_fixed"], out["v3_broken"] = fixed, broken
    out["v3_mcnemar_p"] = mcnemar_exact(len(fixed), len(broken))
    out["v3_gold_labels"] = dict(Counter(q["gold_label"] for q in qs.values()))
    if args.rerun_v3:
        out["v3_rerun_differs"] = compare_rerun(preds["v3"], args.rerun_v3)

    # Held-out v4 set: AI labels, then human decisions (with corrections) on reviewed cards.
    qs = load(ROOT / "eval/questions_holdout_v4.jsonl")
    preds = predictions("v4")
    ai = {n: answer_labels(load(RES / f"answer_scoring_holdout_v4_{n}.jsonl")) for n in SYSTEMS}
    read = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
    decisions = {c: d["decision"] for c, d in
                 read("review_holdout_v4_2026-12-23.json")["counts"]["decisions"].items()}
    raw = dict(decisions)
    for c in read("review_holdout_v4_corrections_2026-12-23.json")["corrections"]:
        assert decisions[c["card_id"]] == c["from_decision"]
        decisions[c["card_id"]] = c["to_decision"]
    keys = [json.loads(x) for x in (ROOT / "eval/holdout_v4_human_review_key.jsonl")
            .read_text(encoding="utf-8").splitlines() if x.strip()]
    assert {k["card_id"] for k in keys} == set(decisions)

    def merged(dec):
        lab = {n: dict(ai[n]) for n in SYSTEMS}
        for k in keys:
            for n in k["systems"]:
                p = preds[n][k["question_id"]]
                assert (p["verdict"], p["answer"] or "") == (k["model_verdict"], k["answer"] or ""), k["card_id"]
                lab[n][k["question_id"]] = DECISION[dec[k["card_id"]]]
        return lab

    unans = [q for q in qs if qs[q]["gold_label"] == "insufficient"]
    rest = [q for q in qs if q not in unans]
    out["v4_types"] = dict(sorted(Counter(q["question_type"] for q in qs.values()).items()))
    out["v4_unique_cards"] = len({(q, preds[n][q]["verdict"], preds[n][q]["answer"]) for n in SYSTEMS for q in qs})
    out["v4_human_cards"] = len(decisions)
    out["v4_human_cards_corrected"] = sorted(c for c in raw if raw[c] != decisions[c])
    for tag, lab in (("ai_only", ai), ("human_uncorrected", merged(raw)), ("final", merged(decisions))):
        flags = score(qs, preds, lab)
        suffix = "" if tag == "final" else f"_{tag}"
        out[f"v4_strict{suffix}"] = total(flags, qs)
        out[f"v4_unanswerable_strict{suffix}"] = total(flags, unans)
        out[f"v4_other_strict{suffix}"] = total(flags, rest)
    fixed, broken = versus_7b(flags)
    out["v4_fixed"], out["v4_broken"] = fixed, broken
    out["v4_broken_by_group"] = dict(Counter(qs[q]["question_type"] for q in broken))
    out["v4_broken_by_trigger"] = dict(Counter(preds["v3"][q]["diagnostics"]["trigger"] or "none" for q in broken))
    out["v4_broken_7b_verdict"] = dict(Counter(preds["7b"][q]["verdict"] for q in broken))
    for n in SYSTEMS:
        stored = load(RES / f"answer_scoring_holdout_v4_post_review_{n}.jsonl")
        problems += [f"v4 {n} {q}: stored strict/label differs" for q in qs
                     if stored[q]["strict_correct"] != flags[n][q] or stored[q]["answer_correct"] != lab[n][q]]
    if args.rerun_v4:
        out["v4_rerun_differs"] = compare_rerun(preds["v3"], args.rerun_v4)

    out["stored_field_problems"] = problems
    out["mismatch_with_claude_md"] = {k: {"claude_md": v, "recomputed": out[k]}
                                      for k, v in EXPECTED.items() if out[k] != v}
    text = json.dumps(out, ensure_ascii=False, indent=2)
    (ROOT / "paper/claims_numbers.json").write_text(text + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
