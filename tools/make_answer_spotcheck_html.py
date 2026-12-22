"""Build the blind HTML answer-scoring pack for held-out v3 (30 cards)."""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "eval" / "review_pack_seed_v2.html"
CARDS = ROOT / "eval" / "answer_scoring_spotcheck_30_key.jsonl"
OUT = ROOT / "eval" / "review_pack_answer_holdout_v3_30.html"


def text(value: object) -> str:
    return html.escape(re.sub(r"\s+", " ", str(value or "")).strip(), quote=True)


def build_cards(cards: list[dict]) -> str:
    parts = []
    for c in cards:
        cid = c["card_id"]
        ev_html = "".join(
            f'''<div class="ev">
              <div><strong>{text(ev["doc_id"])}</strong> · p.{text(ev["page"])}</div>
              <div class="ev-quote">{text(ev["quote"])}</div>
              <div class="ev-src">{text(ev.get("source_url", ""))}</div>
            </div>'''
            for ev in c.get("gold_evidence", [])
        )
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
      <div class="candidate-answer"><strong>Câu trả lời cần chấm:</strong> {text(c["answer"])}</div>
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
        <textarea class="notes" id="n-{cid}" placeholder="Ghi chú: thiếu ý, thêm chi tiết sai, từ chối khi có đáp án..." rows="2"></textarea>
      </div>
    </article>'''
        )
    return "\n".join(parts)


def main() -> None:
    cards = [json.loads(l) for l in CARDS.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(cards) == 30 and len({c["card_id"] for c in cards}) == 30
    # The HTML receives only public fields; model name and AI label stay in the key file.
    questions = {r["id"]: r for r in (json.loads(l) for l in (ROOT / "eval" / "questions_holdout_v3.jsonl").read_text(encoding="utf-8").splitlines() if l.strip())}
    for c in cards:
        c["gold_evidence"] = questions[c["question_id"]]["gold_evidence"]

    tpl = TEMPLATE.read_text(encoding="utf-8")
    tpl = tpl.replace("<title>Review — Benchmark seed v2 (100 câu)</title>", "<title>Chấm câu trả lời — Held-out seed v3 (30 thẻ)</title>")
    tpl = tpl.replace("<h1>Benchmark seed v2 — 100 câu rà soát</h1>", "<h1>Held-out seed v3 — chấm câu trả lời (30 thẻ)</h1>")
    tpl = tpl.replace(
        '<p class="sub">Constraint-Aware RAG cho quy chế tuyển sinh HUST · Ngày 21/12/2026 · AI cross-review 100/100 · Human review 100/100 (98 OK; Q026/Q030 được xử lý)</p>',
        '<p class="sub">Constraint-Aware RAG cho quy chế tuyển sinh HUST · 30 thẻ chấm câu trả lời · model &amp; AI score bị ẩn · không tune lại verifier</p>',
    )
    tpl = tpl.replace(
        '<input id="search" type="search" placeholder="Tìm theo ID, câu hỏi, gold answer, bằng chứng...">',
        '<input id="search" type="search" placeholder="Tìm theo mã thẻ (S01…), câu hỏi, gold answer, câu trả lời...">',
    )
    tpl = tpl.replace('<option value="unreviewed">Chưa tick</option>', '<option value="unreviewed">Chưa chấm</option>')
    tpl = tpl.replace('<option value="ok">OK</option>', '<option value="ok">Đúng</option>')
    tpl = tpl.replace('<option value="fix">Cần sửa</option>', '<option value="fix">Một phần</option>')
    tpl = tpl.replace('<option value="reject">Loại bỏ</option>', '<option value="reject">Sai</option>')
    tpl = tpl.replace(
        "progressText.textContent = `Đã tick ${reviewed}/${total} · OK ${ok} · Cần sửa ${fix} · Loại bỏ ${reject} · có ghi chú ${noted}`;",
        "progressText.textContent = `Đã chấm ${reviewed}/${total} · Đúng ${ok} · Một phần ${fix} · Sai ${reject} · có ghi chú ${noted}`;",
    )
    tpl = tpl.replace(
        "a.download = `review_seed_v2_${stamp}.json`;",
        "a.download = `review_answer_holdout_v3_30_${stamp}.json`;",
    )
    tpl = tpl.replace('benchmark: "admissions-rag seed_v2",', 'benchmark: "admissions-rag holdout_v3_answer_spotcheck30",')
    tpl = tpl.replace('const STORAGE_KEY = "admissions_rag_review_seed_v2_v1";', 'const STORAGE_KEY = "admissions_rag_holdout_v3_answer_spotcheck30_v1";')
    tpl = tpl.replace("Hết 100 câu. Nhớ bấm <strong>Tải JSON kết quả</strong> sau khi review xong.", "Hết 30 thẻ. Nhớ bấm <strong>Tải JSON kết quả</strong> sau khi chấm xong.")

    panel = '''<section class="panel">
    <h2>Hướng dẫn nhanh — chấm nội dung câu trả lời</h2>
    <ol>
      <li>Mỗi thẻ là một câu trả lời của model. <strong>Nhãn AI và model nguồn đã được ẩn</strong> để bạn chấm độc lập.</li>
      <li>Đọc câu hỏi, gold answer và câu trả lời cần chấm; chọn <strong>Đúng</strong>, <strong>Một phần</strong> hoặc <strong>Sai</strong>.</li>
      <li>Một số câu hỏi xuất hiện hai thẻ với hai câu trả lời khác nhau (bản trước/sau kiểm chứng) — hãy chấm độc lập từng thẻ.</li>
      <li>Không cần chấm verdict label; chỉ chấm nội dung answer so với gold answer. Mở “Bằng chứng” khi cần đối chiếu quote.</li>
      <li>Tiến độ lưu tự động trong trình duyệt; bấm <strong>Tải JSON kết quả</strong> để gửi lại.</li>
    </ol>
    <p><strong>Lưu ý:</strong> pack gồm 30 thẻ: tất cả câu verifier v3 thay đổi (gồm 8 cặp answer 7B/v3 và 2 câu chỉ đổi verdict), tất cả câu partial theo AI, và 8 câu random. Không mở file key chấm điểm trước khi chấm xong.</p>
    <p class="meta" style="margin-top:10px">Gợi ý: dùng phần Ghi chú cho ca ranh giới (thiếu ý / thêm chi tiết sai / từ chối khi có đáp án).</p>
    <div class="toc">
      <a href="questions_holdout_v3.jsonl">questions_holdout_v3.jsonl</a>
      <a href="heldout_v3_ablation.report.md">Ablation report</a>
      <a href="verifier_v3_spec.md">Verifier v3 spec</a>
      <a href="#card-S01">Đi tới S01</a>
      <a href="#card-S30">Đi tới S30</a>
    </div>
  </section>'''
    start = tpl.index('<section class="panel">')
    end = tpl.index("</section>", start) + len("</section>")
    tpl = tpl[:start] + panel + tpl[end:]

    cards_html = build_cards(cards)
    start = tpl.index('<div id="cards">') + len('<div id="cards">')
    end = tpl.index('<div id="emptyMsg"', start)
    tpl = tpl[:start] + "\n" + cards_html + "\n  " + tpl[end:]

    extra_css = '''  <style>
    .candidate-answer { margin: 8px 0; padding: 10px 12px; background:#eef6ff; border-left:4px solid #2563eb; border-radius:6px; }
    .evidence details summary { cursor: pointer; font-weight: 600; }
    .evidence details .ev-list { margin-top: 8px; }
  </style>
'''
    tpl = tpl.replace("</head>", extra_css + "</head>")
    OUT.write_text(tpl, encoding="utf-8")
    print("wrote", OUT, "cards", len(cards), "chars", len(tpl))


if __name__ == "__main__":
    main()
