"""Build the interactive HTML review pack for the 30-question held-out spot-check.

Uses eval/review_pack_seed_v2.html as the visual/JS template and replaces the
header, instruction panel, cards, and review-specific JS constants.
"""
from __future__ import annotations

import html
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "eval" / "review_pack_seed_v2.html"
QUESTIONS = ROOT / "eval" / "questions_holdout_v3.jsonl"
SPOTCHECK = ROOT / "eval" / "holdout_v3_human_spotcheck_30.md"
OUT = ROOT / "eval" / "review_pack_holdout_v3_30.html"
FIXED_IDS = {"H028", "H030", "H032", "H034", "H055", "H100"}


def text(value: object) -> str:
    return html.escape(re.sub(r"\s+", " ", str(value or "")).strip(), quote=True)


def build_cards(rows: list[dict]) -> str:
    out: list[str] = []
    for r in rows:
        rid = r["id"]
        flags = []
        if rid in FIXED_IDS:
            flags.append('<span class="badge subtle">AI-FIXED</span>')
        if rid == "H018":
            flags.append('<span class="badge subtle">AI-FLAGGED</span>')
        ev_html = []
        for ev in r["gold_evidence"]:
            ev_html.append(
                f'''<div class="ev">
          <div><strong>{text(ev["doc_id"])}</strong> · p.{text(ev["page"])}</div>
          <div class="ev-quote">{text(ev["quote"])}</div>
          <div class="ev-src">{text(ev["source_url"])}</div>
        </div>'''
            )
        out.append(
            f'''<article class="q-card" id="card-{rid}" data-id="{rid}" data-year="{r["admission_year"]}" data-type="{text(r["question_type"])}" data-decision="">
      <div class="q-head">
        <span class="qid">{rid}</span>
        <span class="badge year">{r["admission_year"]}</span>
        <span class="badge type">{text(r["question_type"])}</span>
        <span class="badge label {text(r["gold_label"])}">{text(r["gold_label"])}</span>
        <span class="badge subtle">độ khó: {text(r.get("difficulty", "medium"))}</span>
        {"".join(flags)}
      </div>
      <div class="question">{text(r["question"])}</div>
      <div class="gold"><strong>Gold answer:</strong> {text(r["gold_answer"])}</div>
      <div class="meta">Năm: {r["admission_year"]} · Loại: {text(r["question_type"])} · Nhãn: {text(r["gold_label"])} · Version: {text(r.get("version_scope", ""))}</div>
      <div class="evidence">
        <div class="ev-title">Bằng chứng</div>
        <div class="ev-list">{"".join(ev_html)}</div>
      </div>
      <div class="review-box">
        <div class="decisions" role="radiogroup" aria-label="Đánh giá {rid}">
          <label class="decision ok"><input type="radio" name="d-{rid}" value="ok"> OK</label>
          <label class="decision fix"><input type="radio" name="d-{rid}" value="fix"> Cần sửa</label>
          <label class="decision reject"><input type="radio" name="d-{rid}" value="reject"> Loại bỏ</label>
          <button type="button" class="clear-one no-print">Bỏ đánh dấu</button>
        </div>
        <textarea class="notes" id="n-{rid}" placeholder="Ghi chú / đề xuất sửa (nếu có)..." rows="2"></textarea>
      </div>
    </article>'''
        )
    return "\n".join(out)


def main() -> None:
    rows = [json.loads(l) for l in QUESTIONS.read_text(encoding="utf-8").splitlines() if l.strip()]
    by_id = {r["id"]: r for r in rows}
    md = SPOTCHECK.read_text(encoding="utf-8")
    ids = re.findall(r"^### (H\d{3})", md, flags=re.M)
    assert len(ids) == 30 and len(set(ids)) == 30, (len(ids), len(set(ids)))
    selected = [by_id[i] for i in ids]
    for r in selected:
        assert r["status"] == "holdout_v3_ai_reviewed_pending_human_spotcheck"

    tpl = TEMPLATE.read_text(encoding="utf-8")

    # Header/title.
    tpl = tpl.replace(
        "<title>Review — Benchmark seed v2 (100 câu)</title>",
        "<title>Review — Held-out seed v3 (30 câu spot-check)</title>",
    )
    tpl = tpl.replace(
        "<h1>Benchmark seed v2 — 100 câu rà soát</h1>",
        "<h1>Held-out seed v3 — 30 câu rà soát</h1>",
    )
    tpl = tpl.replace(
        '<p class="sub">Constraint-Aware RAG cho quy chế tuyển sinh HUST · Ngày 21/12/2026 · AI cross-review 100/100 · Human review 100/100 (98 OK; Q026/Q030 được xử lý)</p>',
        '<p class="sub">Constraint-Aware RAG cho quy chế tuyển sinh HUST · Ngày 21/12/2026 · Held-out seed v3 (100 câu) · AI review 100% · Human spot-check 30 câu đang chờ</p>',
    )

    # Instruction panel.
    year_counts = Counter(r["admission_year"] for r in selected)
    type_counts = Counter(r["question_type"] for r in selected)
    label_counts = Counter(r["gold_label"] for r in selected)
    nli_links = []
    for n in range(1, 5):
        nli_links.append(f'<a href="reviews/holdout_v3_review_{n}.md">Review AI {n}</a>')
    panel = f'''<section class="panel">
    <h2>Hướng dẫn nhanh</h2>
    <ol>
      <li>Đây là <strong>30 câu spot-check</strong> trong held-out seed v3 (100 câu). Mục tiêu là kiểm tra độc lập, không thay thế AI review.</li>
      <li>Đọc câu hỏi, đối chiếu <strong>gold answer</strong>, <strong>gold label</strong> và <strong>quote nguồn</strong>; chọn <strong>OK</strong>, <strong>Cần sửa</strong> hoặc <strong>Loại bỏ</strong>.</li>
      <li>Nếu cần sửa, ghi rõ lý do/đề xuất vào ô <em>Ghi chú</em> (ví dụ: "gold answer thiếu ý...", "quote chưa đủ...", "nên đổi type...").</li>
      <li>Tiến độ được lưu tự động trong trình duyệt này; bấm <strong>Tải JSON kết quả</strong> để lưu dự phòng và gửi lại file đó.</li>
    </ol>
    <p><strong>Lưu ý:</strong> AI review gồm 4 reviewer độc lập, đã review 100/100 câu held-out (93 OK, 7 findings được xử lý); AI review <strong>không thay thế người thứ hai</strong>. 2026 vẫn có tài liệu CAPNHAT là PDF scan chưa index.</p>
    <div class="fixed-list"><strong>Đã sửa sau AI review:</strong> H018/H034 trùng → giữ H018, thay H034 · H028/H030/H100 sửa type · H032 bỏ câu dẫn lộ đáp án · H055 mở đúng phạm vi nguồn.</div>
    <p class="meta" style="margin-top:10px">30 câu được chọn: toàn bộ 5 câu 2027 + 6 câu AI-fixed + H018 + mẫu phân tầng 2025/2026. Năm: 2025:{year_counts.get(2025, 0)}, 2026:{year_counts.get(2026, 0)}, 2027:{year_counts.get(2027, 0)} · Loại: {", ".join(f"{k}:{v}" for k, v in sorted(type_counts.items()))} · Nhãn: {", ".join(f"{k}:{v}" for k, v in sorted(label_counts.items()))}.</p>
    <div class="toc">
      <a href="questions_holdout_v3.jsonl">questions_holdout_v3.jsonl (nguồn held-out)</a>
      <a href="holdout_v3_review_summary.md">Tóm tắt AI review</a>
      <a href="holdout_v3_human_spotcheck_30.md">Danh sách 30 câu (Markdown)</a>
      {"".join(nli_links)}
      <a href="#card-H001">Đi tới H001</a>
      <a href="#card-H100">Đi tới H100</a>
    </div>
  </section>'''
    start = tpl.index('<section class="panel">')
    end = tpl.index("</section>", start) + len("</section>")
    tpl = tpl[:start] + panel + tpl[end:]

    # Cards.
    cards_html = build_cards(selected)
    start = tpl.index('<div id="cards">') + len('<div id="cards">')
    end = tpl.index('<div id="emptyMsg"', start)
    tpl = tpl[:start] + "\n" + cards_html + "\n  " + tpl[end:]
    tpl = tpl.replace(
        "Hết 100 câu. Nhớ bấm <strong>Tải JSON kết quả</strong> sau khi review xong.",
        "Hết 30 câu spot-check. Nhớ bấm <strong>Tải JSON kết quả</strong> sau khi review xong.",
    )

    # JS constants (keep same logic).
    tpl = tpl.replace(
        'const STORAGE_KEY = "admissions_rag_review_seed_v2_v1";',
        'const STORAGE_KEY = "admissions_rag_holdout_v3_spotcheck30_v1";',
    )
    tpl = tpl.replace(
        'benchmark: "admissions-rag seed_v2",',
        'benchmark: "admissions-rag holdout_v3_spotcheck30",',
    )
    tpl = tpl.replace(
        "a.download = `review_seed_v2_${stamp}.json`;",
        "a.download = `review_holdout_v3_spotcheck30_${stamp}.json`;",
    )

    OUT.write_text(tpl, encoding="utf-8")
    print("wrote", OUT, "cards", len(selected), "chars", len(tpl))
    print("years", dict(year_counts), "types", dict(type_counts), "labels", dict(label_counts))
    print("ids", ", ".join(ids))


if __name__ == "__main__":
    main()
