# admissions-rag

**Constraint-Aware RAG cho quy chế tuyển sinh đại học Việt Nam** — repo khởi đầu cho dự án nghiên cứu (mục tiêu: hồ sơ ứng tuyển lab NLP năm 2027).

> Tài liệu lộ trình: `F:\RAG_LEARNING.docx` (Impact Edition 2.0).
> Báo cáo trạng thái: `docs/status_v0.md`.

## Snapshot hiện tại (cập nhật 22/12/2026)

- **Dữ liệu:** Đại học Bách khoa Hà Nội (HUST), các năm 2025–2027; 5 tài liệu chính thức được index, **306 chunks**. HUST-2026-CAPNHAT là PDF scan nên tạm bỏ.
- **Benchmark seed:** 100 câu hỏi (`eval/questions.jsonl`, seed v2), 99 câu có gold evidence + 1 câu `insufficient`. AI cross-review: 100/100 (`eval/review_seed_v2.md`). Human review: 100/100 (`eval/human_review_round2.md`); 98 OK, Q026 giữ `insufficient` có chủ đích, Q030 đã sửa theo nguồn; cả hai đã được xác nhận. Review sheet HTML: `eval/review_pack_seed_v2.html`. Cảnh báo: `HUST-2026-CAPNHAT` là PDF scan chưa index.
- **Retrieval baseline (99 câu có evidence, seed v2, table-context, lọc năm, top-5):** BM25 97.98% page / 95.96% quote / MRR 0.784; dense bge-m3 87.88% / 82.83% / 0.635; hybrid RRF 95.96% / 93.94% / 0.727. BM25 đang tốt nhất trên seed.
- **Answer smoke v3 (qwen2.5:3b, top_k=3, 7 câu):** 7/7 JSON hợp lệ schema; 6/7 verdict khớp gold; 5/7 nội dung đúng hoàn toàn, Q005 một phần, Q013 sai (prompt v3 làm Q013 hồi quy; qwen2.5:7b trả đúng Q013 khi test riêng). Citation precision trung bình 0.762. Semantic verifier 3B chưa ổn định.
- **Full answer eval (qwen2.5:3b, top_k=5, 100 câu):** 99/100 JSON hợp lệ; 86/100 verdict khớp gold; 4 AI scorer: **70 correct / 6 partial / 24 incorrect; strict correct 69/100**; citation precision 0.51; negation 1/5 verdict (2/5 correct), version 4/9 correct; Q091 fail schema; Q026 bịa học phí dù gold `insufficient`. Verdict match **không phải** answer accuracy. Báo cáo: `eval/results/answer_full_100_seed_v2_qwen2.5-3b.report.md`; `eval/results/answer_scoring_full_100_seed_v2.report.md`.
- **7B hard subset (31 câu 3B chưa strict-correct):** 3B 1 correct / 6 partial / 24 incorrect, strict 0/31. 7B **15 correct / 3 partial / 13 incorrect, strict 14/31**; verdict match 17→22/31. 7B cải thiện nhiều nhưng vẫn sai Q004, Q013, Q052, Q056–Q058, Q066, Q088, Q089, Q091, Q096, Q098, Q099. Full 100 đã chạy; xem mục dưới. Báo cáo: `eval/results/answer_hard31_3b_vs_7b.report.md`.
- **Full 7B vs 3B (100 câu, seed v2):** 3B 70 correct / 6 partial / 24 incorrect, strict 69/100, verdict 86/100, citation 0.5104. 7B **78 correct / 8 partial / 14 incorrect, strict 77/100, verdict 89/100, citation 0.6646**. Schema: 3B 99/100, 7B 98/100. 7B latency mean 27.26s vs 3B 5.45s; peak VRAM 3560 MiB (đo ở lượt 69 câu). Fixed strict 14; regressed 6 (Q005, Q036, Q039, Q049, Q065, Q079). Báo cáo: `eval/results/answer_scoring_3b_vs_7b_full.report.md`; spot-check: `eval/results/answer_scoring_3b_vs_7b_full_spotcheck.md`.
- **Constraint-aware verifier v1 (100 câu):** 3B verifier + guardrails; base 7B strict 77 → v1 **79** (Q027 label, Q049 false-abstention rescue; 0 regression); answer correct 78→79, verdict 89→91. Aggressive verifier sửa quá tay (nhiều câu đúng bị đổi); v1 vì vậy giữ base cho câu đã trả lời. Spec: `docs/verifier_v1_spec.md`; báo cáo: `eval/results/verifier_v1_ablation.report.md`.
- **Constraint/NLI verifier v2 (100 câu):** deterministic constraints + multilingual mDeBERTa NLI trên candidate pool 3B/7B. Base 7B strict 77 → v2 **81** (+4), verdict 89→93, answer correct 78→81; strict fixed Q005/Q027/Q039/Q049, 0 regression; citation precision giảm 0.6646→0.6452. v2 chọn 3B cho Q005/Q039/Q049/Q088. Spec: `docs/verifier_v2_spec.md`; báo cáo: `eval/results/verifier_v2_ablation.report.md`.
- **Verifier v3 — chốt hướng deterministic candidate selection:** bỏ NLI và LLM rewriting; chỉ chọn giữa 3B/7B bằng constraint gate. Held-out v3 (post-review): strict **80** (+4 so với 7B), verdict **96**, answer correct 80, citation 0.6683, 0 strict regression. Dev seed v2: strict 81, verdict 95 (bằng v2 NLI nhưng đơn giản hơn). Spec: `docs/verifier_v3_spec.md`; **báo cáo tiếng Anh đầy đủ + error analysis: `docs/verifier_v3_report_en.md`**; code: `src/admissions_rag/candidate_verifier_v3.py`, `tools/run_verifier_v3.py`.
- **Review correction 22/12/2026:** đã siết polarity guard (chỉ đổi nhãn khi câu trả lời phủ định trực tiếp predicate của câu hỏi “có … không?” hoặc bắt đầu bằng “Không” đứng riêng; không đổi chỉ vì có chữ “không”) và sửa number grounding sang so khớp **token số nguyên** thay vì substring. Thêm test cho cả hai lỗi. Held-out sau sửa: strict **80** vẫn giữ, verdict **96** (trước 97), answer correct 80; nguồn: 7B 91, 3B 8, 7b+polarity 1 (trước: 90/8/2). Dev giữ nguyên strict 81, verdict 95. Vì bản sửa dùng quan sát held-out, v3 post-review không còn là held-out tinh khiết cho công bố; xem review note trong báo cáo.
- **Second review fix (22/12/2026):** answer mở đầu bằng “Có”/“Đúng” không bao giờ bị đảo nhãn (kể cả có “không” ở mệnh đề sau); regex số giữ nguyên số nhiều dấu phân cách (`1.500.000` là một token). Đã thêm test cho cả hai. Chạy lại đủ 200 dòng dev + held-out: **không dòng nào đổi verdict/nguồn**; metrics giữ nguyên 80/96 (held-out) và 81/95 (dev). Giới hạn chấp nhận: bỏ sót cách diễn đạt phủ định khác (`không được phép…`), và không chuẩn hoá định dạng số. **Luật v3 đã đóng băng** theo tag `verifier-v3-frozen-2026-12-22` — xem `docs/verifier_v3_freeze.md`.
- **Held-out seed v3 (100 câu):** 25 câu 2025, 70 câu 2026, 5 câu 2027; 87 entailed / 13 contradicted. 4 AI reviewer độc lập review 100% (93 OK, 7 findings; đã sửa H018/H028/H030/H032/H034/H055/H100). **Human spot-check 30 câu: 30/30 OK** (H098 note đã kiểm tra link/page). File: `eval/questions_holdout_v3.jsonl`; review: `eval/holdout_v3_review_summary.md`; human: `eval/holdout_v3_human_review_30.md`; HTML: `eval/review_pack_holdout_v3_30.html`.
- **Held-out v3 ablation (bản pre-review; xem review correction ở trên):** 3B strict 59; 7B strict 76 (answer correct 77, verdict 89, citation 0.678); **verifier v3 strict 80 (+4 over 7B); v2/NLI strict 78 (+2)**; không có strict regression. NLI threshold cố định từ seed v2 không generalize tốt hơn v3. Report: `eval/results/heldout_v3_ablation.report.md`; summary: `eval/results/heldout_v3_ablation.summary.json`.
- **Human answer-scoring spot-check:** **30/30 thẻ đồng thuận** với AI label (13 correct / 6 partial / 11 incorrect; v3 22/22, 7B 8/8). Mẫu risk-focused: tất cả câu v3 thay đổi, mọi câu partial, 8 câu random — không phải random toàn bộ 100. Chi tiết: `eval/holdout_v3_human_answer_review_30.md`; agreement: `eval/results/answer_scoring_spotcheck30_agreement.json`.
- **Chưa có:** NLI mới chưa thử; v1 rerun trên held-out; human evaluation toàn bộ 100 câu; dense/hybrid answer-level; văn bản Bộ GD&ĐT; held-out mới cho v3 post-review; demo UI.
- **Held-out v4 (kế hoạch, chưa sinh câu):** `docs/heldout_v4_plan.md` — 300 câu (270 trả lời được + 30 `insufficient`), kế hoạch khóa trước khi sinh và tiêu chí review/chấm.

Lưu ý chất lượng dữ liệu: 2 PDF của HUST (Thông tin tuyển sinh 2026, Quy chế 2026) có trường ngày/ký hiệu để trống; cần xác minh bản ký khi trích dẫn. Năm 2027 là phương án dự kiến.

## Cài đặt & chạy

```powershell
cd F:\admissions-rag
uv venv
.venv\Scripts\Activate.ps1
uv pip install -r requirements.txt
pytest -q

# Dựng corpus từ PDF trong data/raw (tự tải nếu thiếu)
python tools\build_corpus.py

# Sinh 100 câu seed + tự tìm page cho quote (fail nếu quote không khớp)
python tools\make_seed_questions.py

# Tìm top-k đoạn liên quan
python tools\search.py "Năm 2027 tổng chỉ tiêu tuyển sinh là bao nhiêu?" --year 2027 --top-k 5

# Đánh giá retrieval (có/không lọc theo năm)
python tools\evaluate_retrieval.py --filter-year --top-k 5
python tools\evaluate_retrieval.py --no-filter-year --top-k 5

# Hỏi–đáp qua Ollama (đã cài trên máy này; xem mục dưới)
python tools\ask.py "Năm 2027, chương trình liên kết quốc tế yêu cầu IELTS bao nhiêu?" --year 2027
python tools\ask.py "..." --year 2027 --evidence-only

# Dùng ID câu hỏi seed để tránh lỗi encoding tiếng Việt trong Windows PowerShell
python tools\ask.py --id Q001 --top-k 3
python tools\ask.py --id Q001 --top-k 3 --evidence-only
python tools\ask.py --id Q001 --top-k 3 --show-gold

# Chạy 7 câu smoke, lưu JSONL kết quả answer-level + file summary
python tools\eval_answers.py --ids Q001,Q003,Q005,Q006,Q008,Q013,Q018 --top-k 3

# Tạo embeddings bge-m3 (Ollama) rồi đánh giá dense/hybrid retrieval
python tools\build_embeddings.py
python tools\evaluate_retrieval.py --retriever dense --filter-year --top-k 5
python tools\evaluate_retrieval.py --retriever hybrid --filter-year --top-k 5

# Verifier v2/NLI (archive — không phải hệ thống chính)
python tools\run_verifier_v2.py
python tools\score_verifier_v2.py

# Verifier v3: chọn giữa prediction 7B/3B đã sinh (không gọi Ollama)
python tools\run_verifier_v3.py --questions eval\questions_holdout_v3.jsonl --base eval\results\answer_holdout_v3_qwen2.5-7b.jsonl --alt eval\results\answer_holdout_v3_qwen2.5-3b.jsonl --out eval\results\verifier_v3_final_holdout_v3.jsonl --summary eval\results\verifier_v3_holdout_v3.summary.json

# Kiểm tra sau khi sửa luật v3
pytest -q
```

Verifier v3 không cần NLI dependency. Verifier v2 (archive) cần `requirements-nli.txt`; model NLI được tải từ Hugging Face ở lần chạy đầu tiên; xem `docs/verifier_v2_spec.md`.

`data/raw` và `data/processed` không được commit (tránh phát hành lại toàn văn). Để tái lập kết quả held-out v3: chạy `python tools\build_corpus.py` — script tải 5 PDF từ manifest nếu thiếu và tạo lại 306 chunks — rồi chạy lệnh `run_verifier_v3.py` ở trên và `python tools\analyze_verifier_v3.py`. Cần mạng tới các URL HUST trong manifest.


`answer.py` validate JSON của LLM bằng Pydantic (`AnswerOut`: verdict chỉ nhận
`entailed | contradicted | insufficient`; `evidence_ids` phải có dạng `E1`, `E2`...; answer không rỗng).
Nếu schema sai, chương trình thử sửa một lần qua `build_repair_prompt`. `tools\ask.py` in kết quả ra màn hình;
các lần chạy `tools\eval_answers.py` ghi prediction + summary vào `eval/results/`.

> **PowerShell và tiếng Việt:** nếu câu hỏi truyền trực tiếp bị mất dấu (`t?ng ch? tiêu`), hãy dùng `--id Q...`
> hoặc đổi console sang UTF-8 (`chcp 65001` và `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8`).
> Output JSON của model thường bọc trong ```json ... ```; `parse_json_response()` đã xử lý việc này.

### Ollama (đã cài và đã chạy thử trên máy này)

```powershell
winget install --id Ollama.Ollama -e --accept-source-agreements --accept-package-agreements
ollama pull qwen2.5:3b
ollama pull qwen2.5:7b
ollama serve
```

`tools\ask.py` sẽ gọi `http://localhost:11434`; mặc định model `qwen2.5:3b` (truyền `--model qwen2.5:7b` cho bản 7B), yêu cầu trả JSON có `verdict`, `answer`, `evidence_ids`. Nếu Ollama không chạy, script in các đoạn bằng chứng truy xuất được thay vì câu trả lời.

## Cấu trúc thư mục

```
admissions-rag/
  data/
    raw/                 # PDF gốc (không commit)
    processed/           # text theo trang + chunks.jsonl (không commit)
    sources_manifest.json
  docs/
    proposal.md          # đề cương 1 trang (đã điền lab, HUST, 2025–2027)
    scope.md             # phạm vi & danh mục tài liệu
    annotation_guide.md
    lab_target.md        # thông tin lab, kế hoạch liên hệ (bạn trong lab: [removed])
    status_v0.md         # trạng thái + kết quả retrieval hiện tại
    verifier_v3_spec.md  # luật v3 + kết quả post-review
    verifier_v3_report_en.md  # báo cáo tiếng Anh + error analysis
    verifier_v3_freeze.md  # đóng băng luật + giới hạn đã chấp nhận
  eval/
    questions.jsonl      # 100 câu seed + gold evidence
    questions_holdout_v3.jsonl  # 100 câu held-out + gold evidence
    seed_questions.md    # 20 câu khung để viết tiếp
    sources.csv          # metadata tài liệu đã tải + hash
    results/             # kết quả eval retrieval (JSON)
  src/admissions_rag/
    schema.py            # Pydantic model Constraint
    ingest.py            # tải PDF, extract text, chunk (overlap 250) + table context
    retrieve.py          # BM25 + lọc năm
    dense.py             # bge-m3 qua Ollama + RRF hybrid
    answer.py            # prompt v3 + Pydantic AnswerOut + retry + gọi Ollama
    verify.py            # semantic citation verifier
    constraint_verifier.py      # verifier v1 + heuristic is_yes_no/asks_count
    nli_verifier.py             # verifier v2/NLI (archive)
    candidate_verifier_v3.py    # verifier v3 (hệ thống chính)
  tools/
    build_corpus.py
    build_embeddings.py
    download_probe.py
    make_seed_questions.py
    evaluate_retrieval.py
    search.py
    ask.py
    eval_answers.py
    run_verifier_v3.py          # chạy v3 trên prediction 7B/3B đã lưu
    analyze_verifier_v3.py      # thống kê báo cáo dev/held-out
  tests/
  requirements.txt
  pytest.ini
  README.md
  .gitignore
```

## Việc cần làm ngay

1. Xin feedback cho `docs/verifier_v3_report_en.md`; không tune thêm v3 trên held-out v3 (sau review correction, nó không còn là test tinh khiết).
2. Nếu làm v4: cần dev mới + held-out mới; ưu tiên table/list extraction (5 lỗi), multi-part answers (4), retrieval misses (4).
3. Bổ sung văn bản Bộ GD&ĐT và `HUST-2026-CAPNHAT` (OCR) vào corpus nếu muốn mở coverage.

## Nguyên tắc

- Không bịa số liệu; mọi con số trong báo cáo/CV phải lấy từ `eval/results/`.
- Không phát hành lại toàn văn tài liệu có bản quyền; chỉ phát hành câu hỏi/nhãn/trích dẫn ngắn + URL.
- Không dự đoán đỗ/trượt; hệ thống là công cụ tra cứu tài liệu, không phải cổng thông tin chính thức.
- AI được dùng để viết code nhanh, nhưng phải được kiểm chứng bằng test và đọc code.
