"""Step 2, post-hoc: rescue-rule variants on saved 3B/7B answers. No model is run.

Needs requirements.txt, the built corpus and paper/retrieval_v4.json (see CLAIMS.md).
Writes paper/ablation_numbers.json.
"""
import json
import statistics
import sys
from collections import Counter
from unittest.mock import patch

from reproduce_claims import RES, ROOT, answer_labels, load, predictions, strict, versus_7b

sys.path.insert(0, str(ROOT / "src"))
from admissions_rag import candidate_verifier_v3 as frozen  # noqa: E402
from admissions_rag.answer import build_prompt  # noqa: E402
from admissions_rag.retrieve import BM25Retriever  # noqa: E402

LABEL_FILE = {"v3": "answer_scoring_holdout_v3_{}.jsonl", "v4": "answer_scoring_holdout_v4_post_review_{}.jsonl"}
# (b) and (c) replace only the number check; every other rescue condition stays.
NUMBER_CHECK = {
    "b_no_number_check": lambda answer, evidence: True,
    "c_reject_no_number": lambda answer, evidence: frozen.grounded_number_ratio(answer, evidence) == 1.0,
}


def variants(q, base, alt, evidence):
    """Return {variant: (source, final prediction)}. Variants differ only where 7B abstained or was invalid."""
    run = lambda: frozen.verify_candidate_v3(q["question"], q["admission_year"], base, alt, evidence)
    results = {"v3": run()}
    rescue_case = not base["valid_json"] or base["verdict"] == "insufficient"
    for name, check in NUMBER_CHECK.items():
        with patch.object(frozen, "numbers_grounded", check):
            results[name] = run() if rescue_case else results["v3"]
    out = {n: (r["source"], {**(r["final"] or {"verdict": None, "answer": None}), "valid_json": r["final"] is not None})
           for n, r in results.items()}
    out["a_no_rescue"] = ("7b", base) if rescue_case else out["v3"]
    return out


def self_check():
    q = {"question": "Nêu mức học phí.", "admission_year": 2026}
    ans = lambda v, a: {"valid_json": True, "verdict": v, "answer": a, "evidence_ids": ["E1"], "missing": []}
    base, ev = ans("insufficient", "Không nêu."), [{"text": "Học phí 26 triệu"}]
    picked = lambda text: {n: s for n, (s, _) in variants(q, base, ans("entailed", text), ev).items()}
    b, c = "b_no_number_check", "c_reject_no_number"
    assert picked("26 triệu") == {"v3": "3b", b: "3b", c: "3b", "a_no_rescue": "7b"}
    assert picked("99 triệu") == {"v3": "7b", b: "3b", c: "7b", "a_no_rescue": "7b"}
    assert picked("Miễn phí") == {"v3": "3b", b: "3b", c: "7b", "a_no_rescue": "7b"}


def run_set(name, retriever, saved=None, labels=None):
    """Score the saved run, or another run when its predictions and answer labels are given."""
    qs = load(ROOT / f"eval/questions_holdout_{name}.jsonl")
    saved = saved or predictions(name)
    labels = labels or {m: answer_labels(load(RES / LABEL_FILE[name].format(m))) for m in ("3b", "7b")}
    preds = {"3b": saved["3b"], "7b": saved["7b"], "v3": {}, "a_no_rescue": {}, **{n: {} for n in NUMBER_CHECK}}
    lab = {n: dict(labels.get(n, {})) for n in preds}
    source, prompt_chars = {n: {} for n in preds}, []
    for i, q in qs.items():
        evidence = retriever.search(q["question"], top_k=5, year=q["admission_year"])
        for m in ("3b", "7b"):
            assert [(e["doc_id"], e["page"]) for e in evidence] == \
                [(e["doc_id"], e["page"]) for e in saved[m][i]["retrieved"]], f"{i}: retrieval changed"
        prompt_chars.append(len(build_prompt(q["question"], evidence, q["admission_year"])))
        for n, (src, final) in variants(q, saved["7b"][i], saved["3b"][i], evidence).items():
            preds[n][i], source[n][i] = final, src[:2]
            # A selected answer keeps its label; None would mean the text was never scored.
            lab[n][i] = labels[src[:2]].get(i) if final["answer"] == saved[src[:2]][i]["answer"] else None
        assert all(preds["v3"][i][k] == saved["v3"][i][k] for k in ("verdict", "answer", "valid_json")), i
    flags = {n: {i: strict(qs[i], preds[n][i], lab[n][i]) for i in qs} for n in preds}
    groups = sorted({q["question_type"] for q in qs.values()})
    out = {"prompt_chars_median_max": [statistics.median(prompt_chars), max(prompt_chars)]}
    for n in preds:
        fixed, broken = versus_7b({"v3": flags[n], "7b": flags["7b"]})
        by_group = lambda ids: {g: sum(qs[i]["question_type"] == g for i in ids) for g in groups}
        abstained = [i for i in qs if preds[n][i]["verdict"] == "insufficient"]
        wrong = [i for i in abstained if qs[i]["gold_label"] != "insufficient"]
        out[n] = {
            "strict": sum(flags[n].values()),
            "strict_ids": [i for i in qs if flags[n][i]],
            "strict_by_group": by_group([i for i in qs if flags[n][i]]),
            "fixed_vs_7b": fixed, "fixed_by_group": by_group(fixed),
            "broken_vs_7b": broken, "broken_by_group": by_group(broken),
            "rescued": sum(source[n].get(i) == "3b" and (not saved["7b"][i]["valid_json"]
                           or saved["7b"][i]["verdict"] == "insufficient") for i in qs),
            "unscored": [i for i in qs if lab[n][i] is None],
            "abstain_total": len(abstained), "abstain_correct": len(abstained) - len(wrong),
            "abstain_wrong": len(wrong), "abstain_wrong_by_group": by_group(wrong),
            "abstain_wrong_ids": wrong, "invalid_json": sum(not preds[n][i]["valid_json"] for i in qs),
        }
    return out


def quote_table(v4):
    rows = [r for r in json.loads((ROOT / "paper/retrieval_v4.json").read_text(encoding="utf-8"))["rows"]
            if not r["skipped"]]
    hit = {r["id"]: r["quote_hit@k"] for r in rows}
    out = {"by_group": {}, "missing_quote_ids": [i for i in hit if not hit[i]], "abstain_wrong_split": {}}
    for g in ("table", "negation"):
        rr = [r for r in rows if r["question_type"] == g]
        out["by_group"][g] = {"n": len(rr), "quote_in_top5": sum(r["quote_hit@k"] for r in rr),
                              "gold_page_in_top5": sum(r["page_hit@k"] for r in rr)}
    for n, r in v4.items():
        if isinstance(r, dict):
            c = Counter(hit[i] for i in r["abstain_wrong_ids"])
            out["abstain_wrong_split"][n] = {"quote_in_top5": c[True], "quote_missing": c[False]}
    return out


if __name__ == "__main__":
    self_check()
    bm25 = BM25Retriever()
    result = {s: run_set(s, bm25) for s in ("v3", "v4")}
    result["v4_quote"] = quote_table(result["v4"])
    text = json.dumps(result, ensure_ascii=False, indent=1)
    (ROOT / "paper/ablation_numbers.json").write_text(text + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for s in ("v3", "v4"):
        print(s, result[s].pop("prompt_chars_median_max"))
        for n, r in result[s].items():
            print(n, json.dumps(r))
    print(json.dumps(result["v4_quote"], indent=1))
