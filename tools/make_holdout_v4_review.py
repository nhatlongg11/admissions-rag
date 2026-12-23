"""Export blinded human-review cards for held-out v4.

Selection (plan section 6):
- every question where verifier v3 and 7B differ on at least one reported
  score component (strict_correct, answer_correct, verdict_match): include
  both systems' answer cards;
- plus 30 random cards sampled, without replacement, from the remaining
  unique blinded answer cards.

Public cards and HTML contain opaque R... IDs only: no system names, model
names, candidate verdicts, or AI labels. The separate *_key.jsonl is private
and is used later to compare/record any human label corrections. No human
labels are fabricated or applied here.
"""
from __future__ import annotations

import hashlib
import html
import json
import random
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "eval"
RESULTS = EVAL / "results"
SCORING = EVAL / "scoring"
TEMPLATE = EVAL / "review_pack_seed_v2.html"
OUT_HTML = EVAL / "review_pack_holdout_v4_human_review.html"
REVIEW_SEED = 20261223
N_RANDOM = 30
SCORE_DIMENSIONS = ("strict_correct", "answer_correct", "verdict_match")


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def dump_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def text(value: object) -> str:
    return html.escape(re.sub(r"\s+", " ", str(value or "")).strip(), quote=True)


def build_cards(cards: list[dict]) -> str:
    parts = []
    for c in cards:
        cid = c["card_id"]
        ev_html = "".join(
            f'''<div class="ev">
              <div><strong>{text(ev.get("doc_id", ""))}</strong> · p.{text(ev.get("page", ""))}</div>
              <div class="ev-quote">{text(ev.get("quote", ""))}</div>
              <div class="ev-src">{text(ev.get("source_url", ""))}</div>
            </div>'''
            for ev in c.get("gold_evidence", [])
        )
        if not ev_html:
            ev_html = '<div class="ev-empty">Không có gold_evidence (câu insufficient).</div>'
        if c.get("valid_json", True) and c.get("answer") is not None:
            answer_html = text(c.get("answer"))
        else:
            answer_html = "<em>(Không có câu trả lời hợp lệ — JSON lỗi/thiếu.)</em>"
        parts.append(
            f'''<article class="q-card" id="card-{cid}" data-id="{cid}" data-year="{c["admission_year"]}" data-type="{text(c["question_type"])}" data-decision="">
      <div class="q-head">
        <span class="qid">{cid}</span>
        <span class="badge year">{c["admission_year"]}</span>
        <span class="badge type">{text(c["question_type"])}</span>
        <span class="badge label {text(c["gold_label"])}">gold: {text(c["gold_label"])}</span>
      </div>
      <div class="question">{text(c["question"])}</div>
      <div class="gold"><strong>Gold answer:</strong> {text(c["gold_answer"])}</div>
      <div class="candidate-answer"><strong>Câu trả lời cần chấm:</strong> {answer_html}</div>
      <div class="meta">Năm: {c["admission_year"]} · Loại: {text(c["question_type"])} · Gold label: {text(c["gold_label"])}</div>
      <div class="evidence">
        <details>
          <summary>Bằng chứng (mở nếu cần)</summary>
          <div class="ev-list">{ev_html}</div>
        </details>
      </div>
      <div class="review-box">
        <div class="decisions" role="radiogroup" aria-label="Chấm {cid}">
          <label class="decision ok"><input type="radio" name="d-{cid}" value="ok"> Đúng</label>
          <label class="decision fix"><input type="radio" name="d-{cid}" value="fix"> Một phần</label>
          <label class="decision reject"><input type="radio" name="d-{cid}" value="reject"> Sai</label>
          <button type="button" class="clear-one no-print">Bỏ đánh dấu</button>
        </div>
        <textarea class="notes" id="n-{cid}" placeholder="Ghi chú: thiếu ý, thêm chi tiết sai, nghi gold sai..." rows="2"></textarea>
      </div>
    </article>'''
        )
    return "\n".join(parts)


def build_html(cards: list[dict], storage_key: str, n_total: int) -> str:
    tpl = TEMPLATE.read_text(encoding="utf-8")
    tpl = tpl.replace("<title>Review — Benchmark seed v2 (100 câu)</title>", "<title>Chấm câu trả lời — Held-out v4 (ẩn tên hệ)</title>")
    tpl = tpl.replace("<h1>Benchmark seed v2 — 100 câu rà soát</h1>", "<h1>Held-out v4 — thẻ cần người kiểm (ẩn tên hệ)</h1>")
    tpl = tpl.replace(
        '<p class="sub">Constraint-Aware RAG cho quy chế tuyển sinh HUST · Ngày 21/12/2026 · AI cross-review 100/100 · Human review 100/100 (98 OK; Q026/Q030 được xử lý)</p>',
        f'<p class="sub">Held-out v4 · {n_total} thẻ chấm nội dung câu trả lời · tên hệ và nhãn AI bị ẩn · không sửa câu hỏi/gold/verifier</p>',
    )
    tpl = tpl.replace('<span id="progressText">Đã tick 0/100</span>', f'<span id="progressText">Đã chấm 0/{n_total}</span>')
    tpl = tpl.replace(
        '<input id="search" type="search" placeholder="Tìm theo ID, câu hỏi, gold answer, bằng chứng...">',
        '<input id="search" type="search" placeholder="Tìm theo mã thẻ (R...), câu hỏi, gold answer, câu trả lời...">',
    )
    old_block = '''      <select id="typeFilter" aria-label="Lọc theo loại câu hỏi">
        <option value="">Tất cả loại</option>
        <option value="lookup">lookup</option>
        <option value="condition">condition</option>
        <option value="version">version</option>
        <option value="numeric">numeric</option>
        <option value="negation">negation</option>
        <option value="missing_info">missing_info</option>
      </select>'''
    new_block = '''      <select id="typeFilter" aria-label="Lọc theo loại câu hỏi">
        <option value="">Tất cả loại</option>
        <option value="table">table</option>
        <option value="negation">negation</option>
        <option value="insufficient">insufficient</option>
      </select>'''
    tpl = tpl.replace(old_block, new_block)
    tpl = tpl.replace(
        '''        <option value="unreviewed">Chưa tick</option>
        <option value="ok">OK</option>
        <option value="fix">Cần sửa</option>
        <option value="reject">Loại bỏ</option>''',
        '''        <option value="unreviewed">Chưa chấm</option>
        <option value="ok">Đúng</option>
        <option value="fix">Một phần</option>
        <option value="reject">Sai</option>''',
    )
    panel = f'''<section class="panel">
    <h2>Hướng dẫn nhanh — chấm nội dung câu trả lời (ẩn tên hệ)</h2>
    <ol>
      <li>Mỗi thẻ chỉ hiển thị câu hỏi, gold answer, bằng chứng và một câu trả lời cần chấm. <strong>Tên hệ, verdict và nhãn AI đã được ẩn</strong>; không cố suy đoán hệ nào.</li>
      <li>Chấm <code>answer_correct</code> <strong>chỉ theo nội dung</strong>: <strong>Đúng</strong> / <strong>Một phần</strong> / <strong>Sai</strong>. Không chấm verdict ở thẻ này.</li>
      <li>Với <code>gold_label = insufficient</code>, câu trả lời nói đúng rằng tài liệu chưa nêu/chưa công bố/sẽ thông báo sau được tính <strong>Đúng</strong>, bất kể verdict của hệ. Câu bịa giá trị bị tính Sai.</li>
      <li>Một số câu hỏi có thể xuất hiện nhiều thẻ với câu trả lời khác nhau; chấm độc lập từng thẻ.</li>
      <li>Tiến độ lưu tự động trong trình duyệt này; bấm <strong>Tải JSON kết quả</strong> để xuất file gửi lại.</li>
    </ol>
    <p><strong>Bộ thẻ:</strong> mọi thẻ thuộc các cặp khác điểm theo strict/answer_correct/verdict_match, cộng {N_RANDOM} thẻ ngẫu nhiên từ các thẻ còn lại. Các thẻ đã được xáo trộn; khóa ánh xạ và nhãn AI không nằm trong pack công khai.</p>
    <p class="meta">Không sửa câu hỏi, gold hay verifier. Nếu nghi gold sai, chỉ ghi chú lại. Không có nhãn người nào được tự động điền.</p>
    <div class="toc">
      <a href="questions_holdout_v4.jsonl">questions_holdout_v4.jsonl</a>
      <a href="results/heldout_v4_ablation.report.md">Báo cáo chấm mô tả</a>
      <a href="#card-R001">Đi tới R001</a>
      <a href="#card-R{n_total:03d}">Đi tới R{n_total:03d}</a>
    </div>
  </section>'''
    start = tpl.index('<section class="panel">')
    end = tpl.index("</section>", start) + len("</section>")
    tpl = tpl[:start] + panel + tpl[end:]

    cards_html = build_cards(cards)
    start = tpl.index('<div id="cards">') + len('<div id="cards">')
    end = tpl.index('<div id="emptyMsg"', start)
    tpl = tpl[:start] + "\n" + cards_html + "\n  " + tpl[end:]
    tpl = tpl.replace(
        '<div class="end-note">Hết 100 câu. Nhớ bấm <strong>Tải JSON kết quả</strong> sau khi review xong.</div>',
        f'<div class="end-note">Hết {n_total} thẻ. Nhớ bấm <strong>Tải JSON kết quả</strong> sau khi chấm xong.</div>',
    )
    extra_css = '''  <style>
    .candidate-answer { margin: 8px 0; padding: 10px 12px; background:#eef6ff; border-left:4px solid #2563eb; border-radius:6px; }
    .evidence details summary { cursor: pointer; font-weight: 600; }
    .evidence details .ev-list { margin-top: 8px; }
  </style>
'''
    tpl = tpl.replace("</head>", extra_css + "</head>")
    tpl = tpl.replace('const STORAGE_KEY = "admissions_rag_review_seed_v2_v1";', f'const STORAGE_KEY = "{storage_key}";')
    tpl = tpl.replace(
        "progressText.textContent = `Đã tick ${reviewed}/${total} · OK ${ok} · Cần sửa ${fix} · Loại bỏ ${reject} · có ghi chú ${noted}`;",
        "progressText.textContent = `Đã chấm ${reviewed}/${total} · Đúng ${ok} · Một phần ${fix} · Sai ${reject} · có ghi chú ${noted}`;",
    )
    tpl = tpl.replace("Đang hiển thị ${shown}/${cards.length} câu", "Đang hiển thị ${shown}/${cards.length} thẻ")
    tpl = tpl.replace('benchmark: "admissions-rag seed_v2",', 'benchmark: "admissions-rag holdout_v4_human_review",')
    tpl = tpl.replace("a.download = `review_seed_v2_${stamp}.json`;", "a.download = `review_holdout_v4_${stamp}.json`;")
    return tpl


def main() -> None:
    questions = {r["id"]: r for r in load_jsonl(EVAL / "questions_holdout_v4.jsonl")}
    key = {r["card_id"]: r for r in load_jsonl(SCORING / "holdout_v4_unique_key.jsonl")}
    labeled = {
        r["card_id"]: r
        for r in load_jsonl(RESULTS / "answer_scoring_holdout_v4_unique.jsonl")
    }
    scores = {
        name: {r["id"]: r for r in load_jsonl(RESULTS / f"answer_scoring_holdout_v4_{name}.jsonl")}
        for name in ("3b", "7b", "v3")
    }
    assert set(key) == set(labeled)

    # One pair (v3, 7B) per question where any reported score component differs.
    score_diff_questions: dict[str, list[str]] = {}
    for qid in sorted(questions):
        dims = [
            dim
            for dim in SCORE_DIMENSIONS
            if scores["v3"][qid][dim] != scores["7b"][qid][dim]
        ]
        if dims:
            score_diff_questions[qid] = dims
    assert score_diff_questions, "no v3-vs-7B score differences found"

    forced: dict[str, list[dict]] = {}
    for qid, dims in score_diff_questions.items():
        for system in ("7b", "v3"):
            cid = scores[system][qid]["source_answer_card"]
            assert key[cid]["question_id"] == qid and system in key[cid]["systems"]
            forced.setdefault(cid, []).append(
                {
                    "question_id": qid,
                    "systems_in_pair": ["7b", "v3"],
                    "candidate_system": system,
                    "score_diff_dimensions": dims,
                }
            )
    remaining = sorted(set(key) - set(forced))
    assert len(remaining) >= N_RANDOM, len(remaining)
    rng = random.Random(REVIEW_SEED)
    random_ids = rng.sample(remaining, N_RANDOM)
    assert len(set(random_ids)) == N_RANDOM and not (set(random_ids) & set(forced))

    selected = [{"card_id": cid, "reason": "score_diff_pair"} for cid in sorted(forced)]
    selected += [{"card_id": cid, "reason": "random"} for cid in random_ids]
    rng.shuffle(selected)

    public_cards: list[dict] = []
    private_key: list[dict] = []
    for n, pick in enumerate(selected, 1):
        cid = pick["card_id"]
        item = key[cid]
        q = questions[item["question_id"]]
        rid = f"R{n:03d}"
        public_cards.append(
            {
                "card_id": rid,
                "question": q["question"],
                "gold_answer": q["gold_answer"],
                "gold_label": q["gold_label"],
                "question_type": q.get("question_type"),
                "admission_year": q.get("admission_year"),
                "gold_evidence": q.get("gold_evidence") or [],
                "answer": item["answer"],
                "valid_json": item["valid_json"],
            }
        )
        entry = {
            "card_id": rid,
            "source_answer_card": cid,
            "question_id": item["question_id"],
            "systems": item["systems"],
            "selection_reason": pick["reason"],
            "expected_answer_correct": labeled[cid]["answer_correct"],
            "error_types": labeled[cid]["error_types"],
            "reason": labeled[cid]["reason"],
            "model_verdict": item["verdict"],
            "answer": item["answer"],
            "valid_json": item["valid_json"],
        }
        if pick["reason"] == "score_diff_pair":
            entry["score_diff_pairs"] = forced[cid]
        private_key.append(entry)

    assert len(public_cards) == len(private_key) == len(forced) + N_RANDOM
    assert len({r["card_id"] for r in public_cards}) == len(public_cards)
    assert len({r["source_answer_card"] for r in private_key}) == len(private_key)
    # The public export must not carry hidden system/label identifiers.
    forbidden = {"system", "systems", "model", "model_name", "source", "model_verdict", "expected_answer_correct", "answer_correct", "error_types", "reason"}
    for card in public_cards:
        assert not (forbidden & set(card)), (card["card_id"], forbidden & set(card))
        assert set(card) == {
            "card_id", "question", "gold_answer", "gold_label", "question_type",
            "admission_year", "gold_evidence", "answer", "valid_json",
        }

    public_path = EVAL / "holdout_v4_human_review_cards.jsonl"
    key_path = EVAL / "holdout_v4_human_review_key.jsonl"
    dump_jsonl(public_path, public_cards)
    dump_jsonl(key_path, private_key)

    storage_key = "admissions_rag_holdout_v4_human_review_v1"
    html_text = build_html(public_cards, storage_key, len(public_cards))
    OUT_HTML.write_text(html_text, encoding="utf-8")

    # Basic visibility audit of the public pack: hidden-system tokens should not
    # occur in the HTML itself or in public card values.
    hidden_tokens = ("qwen", "7b", "3b", "v3", "verifier_v3", "answer_scoring_holdout_v4", "source_answer_card")
    hits = {token: len(re.findall(re.escape(token), html_text, flags=re.IGNORECASE)) for token in hidden_tokens}
    public_text = public_path.read_text(encoding="utf-8")
    hits_public = {token: len(re.findall(re.escape(token), public_text, flags=re.IGNORECASE)) for token in hidden_tokens}

    manifest = {
        "review_seed": REVIEW_SEED,
        "random_cards_requested": N_RANDOM,
        "selection": {
            "score_diff_dimensions": list(SCORE_DIMENSIONS),
            "score_diff_question_ids": sorted(score_diff_questions),
            "score_diff_dimension_counts": {
                dim: sum(dim in dims for dims in score_diff_questions.values())
                for dim in SCORE_DIMENSIONS
            },
            "forced_unique_answer_cards": len(forced),
            "random_pool_remaining_unique_cards": len(remaining),
            "random_cards_selected": N_RANDOM,
            "total_public_cards": len(public_cards),
        },
        "counts_by_selection_reason": dict(Counter(r["selection_reason"] for r in private_key)),
        "counts_by_expected_label": dict(Counter(r["expected_answer_correct"] for r in private_key)),
        "public_card_contains_hidden_names_or_labels": False,
        "files": {
            "public_cards": {
                "path": str(public_path.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha256(public_path),
                "n": len(public_cards),
            },
            "html_pack": {
                "path": str(OUT_HTML.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha256(OUT_HTML),
                "chars": len(html_text),
            },
            "private_key": {
                "path": str(key_path.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha256(key_path),
                "warning": "Private mapping to systems and AI labels; do not give to the blind reviewer before scoring.",
            },
        },
        "hidden_token_audit": {"html": hits, "public_cards": hits_public},
        "human_review_status": "exported only; no human labels collected or applied",
    }
    manifest_path = EVAL / "holdout_v4_human_review_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
