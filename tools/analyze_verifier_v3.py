"""Compute report numbers for verifier v3 on dev (seed v2) and held-out (seed v3)."""
from __future__ import annotations

import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(p):
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / (2 ** n)
    return min(1.0, 2 * tail)


def summarize(qfile, final, s7file, s3file, label):
    qs = {r["id"]: r for r in load(qfile)}
    v3 = {r["id"]: r for r in load(final)}
    s7 = {r["id"]: r for r in load(s7file)}
    s3 = {r["id"]: r for r in load(s3file)}
    rows = []
    for i in sorted(qs):
        f = v3[i]
        s = s3[i] if f["source"].startswith("3b") else s7[i]
        verdict_match = f["verdict"] == qs[i]["gold_label"]
        errs = list(s.get("error_types") or [])
        if verdict_match and "wrong_verdict" in errs:
            errs.remove("wrong_verdict")
        if not verdict_match and "wrong_verdict" not in errs:
            errs.append("wrong_verdict")
        rows.append(
            {
                "id": i,
                "type": qs[i]["question_type"],
                "year": qs[i]["admission_year"],
                "answer_correct": s["answer_correct"],
                "error_types": errs,
                "reason": s.get("reason", ""),
                "verdict_match": verdict_match,
                "strict": bool(f["valid_json"] and s["answer_correct"] == "correct" and verdict_match),
                "valid": bool(f["valid_json"] and s.get("valid_json", True)),
                "citation": s.get("citation_precision"),
                "source": f["source"],
                "trigger": (f.get("diagnostics") or {}).get("trigger") or ("polarity" if (f.get("diagnostics") or {}).get("polarity_guard") else "none"),
                "final_answer": f.get("answer"),
                "final_verdict": f.get("verdict"),
                "gold_answer": qs[i]["gold_answer"],
                "gold_label": qs[i]["gold_label"],
                "question": qs[i]["question"],
            }
        )

    def metrics(rr):
        acc = Counter(r["answer_correct"] for r in rr)
        cps = [r["citation"] for r in rr if r.get("citation") is not None]
        return {
            "n": len(rr),
            "answer_correct": {k: acc.get(k, 0) for k in ("correct", "partial", "incorrect")},
            "verdict_match": sum(r["verdict_match"] for r in rr),
            "strict": sum(r["strict"] for r in rr),
            "valid": sum(r["valid"] for r in rr),
            "citation_avg": round(statistics.mean(cps), 4) if cps else None,
            "error_types": dict(Counter(t for r in rr for t in r["error_types"]).most_common()),
        }

    b7 = []
    b3 = []
    for i in sorted(qs):
        b7.append(
            {
                "id": i,
                "strict": bool(s7[i]["strict_correct"]),
                "answer_correct": s7[i]["answer_correct"],
                "verdict_match": s7[i]["verdict_match"],
            }
        )
        b3.append(
            {
                "id": i,
                "strict": bool(s3[i]["strict_correct"]),
                "answer_correct": s3[i]["answer_correct"],
                "verdict_match": s3[i]["verdict_match"],
            }
        )
    # Pairwise McNemar input vs 7B for each metric.
    byid7 = {r["id"]: r for r in b7}
    byid3 = {r["id"]: r for r in b3}
    down = {r["id"] for r in rows}
    def discordant(key):
        v3set = {r["id"] for r in rows if r[key]}
        b7set = {r["id"] for r in b7 if r[key] if key == "strict"} if False else None
        b7set = {r["id"] for r in b7 if (r["strict"] if key == "strict" else r[key])}
        b = len(v3set - b7set)
        c = len(b7set - v3set)
        return b, c, mcnemar_exact(b, c)
    # 7B base metrics from scoring
    summary = {
        "label": label,
        "v3": metrics(rows),
        "base_7b": metrics(
            [
                {
                    "answer_correct": r["answer_correct"],
                    "verdict_match": r["verdict_match"],
                    "strict": r["strict"],
                    "valid": bool(s7[r["id"]]["valid_json"]),
                    "citation": s7[r["id"]].get("citation_precision"),
                    "error_types": s7[r["id"]].get("error_types") or [],
                }
                for r in b7
            ]
        ),
        "base_3b": metrics(
            [
                {
                    "answer_correct": r["answer_correct"],
                    "verdict_match": r["verdict_match"],
                    "strict": r["strict"],
                    "valid": bool(s3[r["id"]]["valid_json"]),
                    "citation": s3[r["id"]].get("citation_precision"),
                    "error_types": s3[r["id"]].get("error_types") or [],
                }
                for r in b3
            ]
        ),
        "by_type_v3": {},
        "by_year_v3": {},
        "v3_sources": dict(Counter(r["source"] for r in rows)),
        "v3_triggers": dict(Counter(r["trigger"] for r in rows)),
        "strict_fixed": [r["id"] for r in rows if r["strict"] and not byid7[r["id"]]["strict"]],
        "strict_regressed": [r["id"] for r in rows if not r["strict"] and byid7[r["id"]]["strict"]],
        "answer_correct_improved": [r["id"] for r in rows if r["answer_correct"] == "correct" and byid7[r["id"]]["answer_correct"] != "correct"],
        "answer_correct_regressed": [r["id"] for r in rows if byid7[r["id"]]["answer_correct"] == "correct" and r["answer_correct"] != "correct"],
        "union_3b_7b_strict": sum(1 for i in qs if byid7[i]["strict"] or byid3[i]["strict"]),
        "v3_of_union": sum(1 for r in rows if r["strict"]),
        "3b_only_strict_ids": [i for i in sorted(qs) if byid3[i]["strict"] and not byid7[i]["strict"]],
        "v3_fixed_ids": [r["id"] for r in rows if r["strict"] and not byid7[r["id"]]["strict"]],
        "trigger_perf": {},
        "discordance_vs_7b": {},
        "nonstrict": [{k: r[k] for k in ("id", "type", "answer_correct", "error_types", "source", "trigger", "verdict_match", "reason")} for r in rows if not r["strict"]],
    }
    for t in sorted({r["type"] for r in rows}):
        rr = [r for r in rows if r["type"] == t]
        summary["by_type_v3"][t] = {"n": len(rr), "strict": sum(r["strict"] for r in rr), "answer_correct": sum(r["answer_correct"] == "correct" for r in rr), "verdict_match": sum(r["verdict_match"] for r in rr)}
    for y in sorted({r["year"] for r in rows}):
        rr = [r for r in rows if r["year"] == y]
        summary["by_year_v3"][str(y)] = {"n": len(rr), "strict": sum(r["strict"] for r in rr), "answer_correct": sum(r["answer_correct"] == "correct" for r in rr), "verdict_match": sum(r["verdict_match"] for r in rr)}
    for trig in sorted(set(r["trigger"] for r in rows)):
        rr = [r for r in rows if r["trigger"] == trig]
        summary["trigger_perf"][trig] = {"n": len(rr), "strict": sum(r["strict"] for r in rr), "answer_correct": sum(r["answer_correct"] == "correct" for r in rr)}
    for key in ("strict", "verdict_match"):
        b, c, p = discordant(key)
        summary["discordance_vs_7b"][key] = {"v3_only": b, "7b_only": c, "mcnemar_exact_p": p}
    # answer-correct discordance
    av = {r["id"] for r in rows if r["answer_correct"] == "correct"}
    a7 = {i for i, r in byid7.items() if r["answer_correct"] == "correct"}
    b, c = len(av - a7), len(a7 - av)
    summary["discordance_vs_7b"]["answer_correct"] = {"v3_only": b, "7b_only": c, "mcnemar_exact_p": mcnemar_exact(b, c)}
    return summary, rows


def main():
    out = {}
    for args in [
        ("heldout_v3", "eval/questions_holdout_v3.jsonl", "eval/results/verifier_v3_final_holdout_v3.jsonl", "eval/results/answer_scoring_holdout_v3_7b.jsonl", "eval/results/answer_scoring_holdout_v3_3b.jsonl"),
        ("seed_v2", "eval/questions.jsonl", "eval/results/verifier_v3_final_seed_v2.jsonl", "eval/results/answer_scoring_full_100_7b.jsonl", "eval/results/answer_scoring_full_100_seed_v2.jsonl"),
    ]:
        summary, rows = summarize(*args[1:], args[0])
        out[args[0]] = summary
        print("===", args[0])
        for k in ("base_3b", "base_7b", "v3"):
            m = summary[k]
            print(k, m["answer_correct"], "verdict", m["verdict_match"], "strict", m["strict"], "valid", m["valid"], "cp", m["citation_avg"])
        for k in ("strict_fixed", "strict_regressed", "answer_correct_improved", "answer_correct_regressed", "union_3b_7b_strict", "3b_only_strict_ids", "v3_sources", "v3_triggers", "discordance_vs_7b", "trigger_perf"):
            print(k, summary[k])
    (ROOT / "eval" / "results" / "verifier_v3_analysis.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
