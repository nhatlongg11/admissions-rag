"""Score the num_ctx 8192 rerun and compare it with the saved run (RERUN_PLAN.md, section 7).

Post-hoc. Runs no model. Writes labels_{v3,v4}.jsonl, numbers.json and report.md in paper/rerun_ctx8192/.
Every number is given for the author's labels as submitted ("submitted") and after the author's corrections in the
separate corrections file ("final"). The submitted file is never changed.
"""
import json
import sys
from collections import Counter

import ablation
import rerun_ctx8192 as rr
from reproduce_claims import DECISION, RES, ROOT, answer_labels, load, mcnemar_exact

REVIEW = rr.OUT / "review_rerun_ctx8192_2026-12-25.json"
CORRECTIONS = rr.OUT / "review_corrections_2026-12-25.json"
NAMES = {"3b": "3B", "7b": "7B", "v3": "verifier v3", "a_no_rescue": "(a) không rescue",
         "b_no_number_check": "(b) bỏ kiểm tra số", "c_reject_no_number": "(c) bắt buộc có số"}
MAIN = ("3b", "7b", "v3")


def read_rows(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def bare_no(answer):
    return (answer or "").strip(" .").lower() == "không"


def apply_cards(kept, todo, decisions, key):
    """Final label per (set, id, model): kept labels plus one decision per scored card."""
    scored = {(k["set"], k["question_id"], k["answer"]): (decisions[k["card_id"]], k["models"])
              for k in key if k["kind"] == "score"}
    assert {k: sorted(m) for k, m in todo.items()} == {k: sorted(m) for k, (_, m) in scored.items()}, "cards differ"
    return {**kept, **{(s, i, m): label for (s, i, _), (label, models) in scored.items() for m in models}}


def self_check():
    key = [{"card_id": "R1", "set": "v4", "question_id": "W1", "answer": "x", "kind": "score", "models": ["3b", "7b"]},
           {"card_id": "R2", "set": "v4", "question_id": "W2", "answer": "y", "kind": "control", "models": None}]
    got = apply_cards({("v4", "W2", "3b"): "correct"}, {("v4", "W1", "x"): ["3b", "7b"]},
                      {"R1": "partial", "R2": "incorrect"}, key)
    assert got == {("v4", "W2", "3b"): "correct", ("v4", "W1", "3b"): "partial", ("v4", "W1", "7b"): "partial"}
    assert bare_no("Không.") and not bare_no("Không rõ") and not bare_no(None)


def table(head, rows):
    return ["| " + " | ".join(map(str, r)) + " |" for r in (head, ["---"] * len(head), *rows)] + [""]


def main():
    self_check()
    sys.stdout.reconfigure(encoding="utf-8")
    qs = {s: load(rr.questions_file(s)) for s in rr.SETS}
    old, new, old_labels = {}, {}, {}
    for s in rr.SETS:
        for m in rr.MODELS:
            saved, fresh = load(RES / f"answer_holdout_{s}_qwen2.5-{m}.jsonl"), load(rr.OUT / f"answer_{s}_{m}.jsonl")
            lab = answer_labels(load(RES / ablation.LABEL_FILE[s].format(m)))
            assert set(saved) == set(fresh) == set(lab) == set(qs[s])
            for i in qs[s]:
                old[s, i, m], new[s, i, m], old_labels[s, i, m] = saved[i], fresh[i], lab[i]
    kept, todo, _ = rr.plan_cards(old, new, old_labels)

    key = read_rows(rr.OUT / "cards_key.jsonl")
    review = json.loads(REVIEW.read_text(encoding="utf-8"))["counts"]["decisions"]
    assert set(review) == {k["card_id"] for k in key}
    author = {c: DECISION[d["decision"]] for c, d in review.items()}
    fixes = json.loads(CORRECTIONS.read_text(encoding="utf-8"))["corrections"]
    assert all(review[c["card_id"]]["decision"] == c["from_decision"] for c in fixes)
    final = {**author, **{c["card_id"]: DECISION[c["to_decision"]] for c in fixes}}
    bare = [k["card_id"] for k in key if bare_no(k["answer"]) and author[k["card_id"]] == "correct"
                 and qs[k["set"]][k["question_id"]]["gold_label"] == "contradicted"]
    assert sorted(bare) == sorted(c["card_id"] for c in fixes), "the rubric applies to every bare 'Không', not to some"
    decisions = {"submitted": author, "final": final}
    labels = {name: apply_cards(kept, todo, d, key) for name, d in decisions.items()}
    card_of = {(k["set"], k["question_id"], m): k["card_id"] for k in key if k["kind"] == "score" for m in k["models"]}

    for s in rr.SETS:
        (rr.OUT / f"labels_{s}.jsonl").write_text(rr.dump(
            {"id": i, "model": m, "answer_correct": labels["final"][s, i, m],
             "answer_correct_submitted": labels["submitted"][s, i, m], "card_id": card_of.get((s, i, m)),
             "source": "author_file" if (s, i, m) in card_of else "kept_or_invalid_json"}
            for i in qs[s] for m in rr.MODELS), encoding="utf-8")

    tokens = json.loads((ROOT / "paper/prompt_tokens.json").read_text(encoding="utf-8"))
    bm25 = ablation.BM25Retriever()
    out = {"post_hoc": True, "review_file": REVIEW.name, "corrected_cards": sorted(bare),
           "notes_filled": sum(bool(d["note"]) for d in review.values()), "sets": {}}
    for s in rr.SETS:
        runs = {"old": ablation.run_set(s, bm25)}
        preds = {m: load(rr.OUT / f"answer_{s}_{m}.jsonl") for m in rr.MODELS}
        preds["v3"] = load(rr.OUT / f"verifier_{s}.jsonl")
        for name, lab in labels.items():
            runs[name] = ablation.run_set(s, bm25, preds, {m: {i: lab[s, i, m] for i in qs[s]} for m in rr.MODELS})
        cut = set(tokens[s]["cut_ids"])
        for run in runs.values():
            run.pop("prompt_chars_median_max")
            for r in run.values():
                assert not r["unscored"]
                r["strict_cut"] = len(cut & set(r["strict_ids"]))
                r["strict_whole"] = r["strict"] - r["strict_cut"]
                if s == "v3":
                    r["mcnemar_p_vs_7b_post_hoc"] = mcnemar_exact(len(r["fixed_vs_7b"]), len(r["broken_vs_7b"]))
        changes = {}
        for m in rr.MODELS:
            differ = [i for i in qs[s] if any(old[s, i, m][k] != new[s, i, m][k] for k in ("valid_json", "verdict", "answer"))]
            changes[m] = {"changed_cut": sum(i in cut for i in differ), "changed_whole": sum(i not in cut for i in differ),
                          "verdict_changed_whole": sum(i not in cut and old[s, i, m]["verdict"] != new[s, i, m]["verdict"]
                                                       for i in differ),
                          "labels_from_cards": sum((s, i, m) in card_of for i in qs[s]),
                          "invalid_json_old": sum(not old[s, i, m]["valid_json"] for i in qs[s]),
                          "invalid_json_new": sum(not new[s, i, m]["valid_json"] for i in qs[s])}
        out["sets"][s] = {"n_cut_before": len(cut), "changes": changes, "runs": runs}

    controls = []
    for k in key:
        if k["kind"] == "control":
            was = {kept[k["set"], k["question_id"], m] for m in rr.MODELS
                   if (k["set"], k["question_id"], m) in kept and new[k["set"], k["question_id"], m]["answer"] == k["answer"]}
            assert len(was) == 1, k["card_id"]
            controls.append({"card_id": k["card_id"], "set": k["set"], "question_id": k["question_id"],
                             "old": was.pop(), "author": final[k["card_id"]]})
    out["controls"] = {"n": len(controls), "agree": sum(c["old"] == c["author"] for c in controls),
                       "old_labels": dict(Counter(c["old"] for c in controls)),
                       "disagree": [c for c in controls if c["old"] != c["author"]]}
    out["cards"] = {"scored": sum(k["kind"] == "score" for k in key), "by_set": dict(Counter(k["set"] for k in key if k["kind"] == "score"))}
    (rr.OUT / "numbers.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    md = ["# Chạy lại num_ctx 8192: số cũ và số mới", "", "Sinh bởi `paper/rerun_report.py`. Post-hoc; bộ v4 chỉ mô tả.",
          "Mới (cuối) = sau khi tác giả sửa 5 thẻ chỉ ghi \"Không\" thành partial theo rubric v4, sau khi đã mở khóa: "
          + ", ".join(sorted(bare)) + ". Mới (gửi) = nhãn như tác giả gửi lúc đầu.", ""]
    for s, d in out["sets"].items():
        o, a, r = (d["runs"][k] for k in ("old", "final", "submitted"))
        groups = list(o["7b"]["strict_by_group"])
        trio = lambda f, n: f"{f(o[n])} → {f(a[n])} / {f(r[n])}"
        md += [f"## Held-out {s}", "", "Mỗi ô: cũ → mới (cuối) / mới (gửi).", ""]
        md += table(["Hệ", "strict", *groups, f"từng bị cắt /{d['n_cut_before']}", f"nguyên vẹn /{100 - d['n_cut_before']}"],
                    [[NAMES[n], trio(lambda x: x["strict"], n), *(trio(lambda x: x["strict_by_group"][g], n) for g in groups),
                      trio(lambda x: x["strict_cut"], n), trio(lambda x: x["strict_whole"], n)] for n in NAMES])
        md += table(["Hệ", "sửa được so với 7B", "làm hỏng so với 7B"],
                    [[NAMES[n], trio(lambda x: len(x["fixed_vs_7b"]), n), trio(lambda x: len(x["broken_vs_7b"]), n)]
                     for n in list(NAMES)[2:]])
        md += ["Từ chối (không phụ thuộc nhãn chấm), cũ → mới:", ""]
        md += table(["Hệ", "tổng", "đúng", "sai"], [[NAMES[n], *(f"{o[n][k]} → {a[n][k]}" for k in
                    ("abstain_total", "abstain_correct", "abstain_wrong"))] for n in NAMES])
        md += table(["Model", *next(iter(d["changes"].values()))], [[NAMES[m], *c.values()] for m, c in d["changes"].items()])
        if s == "v3":
            md += ["McNemar chính xác so với 7B (post-hoc), cũ → cuối / gửi: "
                   + trio(lambda x: x["mcnemar_p_vs_7b_post_hoc"], "v3"), ""]
    c = out["controls"]
    md += ["## Thẻ đối chứng", "", f"Trùng nhãn cũ: {c['agree']}/{c['n']}. Khác: "
           + ("; ".join(f"{x['card_id']} ({x['old']} → {x['author']})" for x in c["disagree"]) or "không có") + ".", ""]
    (rr.OUT / "report.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
