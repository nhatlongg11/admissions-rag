# Trạng thái v0 — cập nhật 21/12/2026

## Đã có

- Repo `admissions-rag`, schema `Constraint`, **19 test pass**.
- Corpus v0: **5 tài liệu HUST** (2025–2027), **306 chunks**, overlap 250 ký tự; mỗi chunk có doc_id/page/year/source_url.
- **100 câu hỏi seed** (`eval/questions.jsonl`, seed v2; Q051–Q100 thêm 21/12/2026): 99 câu có gold evidence + 1 câu `insufficient`.
  Trạng thái từng câu: **100/100** `seed_v2_human_reviewed_ok`.
  AI cross-review 100/100 (4 reviewer độc lập). Human review 100/100: round 1 (Q001–Q064) + round 2 (Q065–Q100, tất cả OK); kết quả 98 OK, Q026/Q030 gắn cờ. Người review xác nhận Q030 bản sửa và Q026 giữ `insufficient` có chủ đích ngày 21/12/2026. Chi tiết: `eval/human_review_round2.md`; export gốc: `eval/review_round2_human.json`.
  - Q026 giữ nguyên vì là câu `insufficient` có chủ đích (phương án 2027 không nêu học phí).
  - Q030 đã sửa theo góp ý: nguồn dùng "được tiếp tục", không dùng "phải".
- Table-context retrieval: chunk continuation của bảng qua trang được ghép context "Bảng .../STT ..." từ cuối trang trước (500 ký tự). Q056–Q058 (bảng số lượng chương trình theo môn) đã được retrieve đúng trang/quote (page_rank=quote_rank=3).
  Test answer generation: qwen2.5:3b vẫn đọc sai bảng (Q056 trả 1 chương trình; Q058 chỉ nêu "Ngôn ngữ"); qwen2.5:7b trả đúng Q056 (18 chương trình) nhưng Q058 vẫn sai (verdict contradicted). Vấn đề generation bảng còn mở.
- Retriever:
  - BM25 + lọc năm.
  - Dense `bge-m3` qua Ollama (`src/admissions_rag/dense.py`, cache `data/processed/chunk_embeddings_bge_m3.npy`, 306 vectors × 1024 chiều).
  - Hybrid RRF BM25 + dense; `--retriever bm25|dense|hybrid` trong `tools/evaluate_retrieval.py` và `tools/ask.py`.
- `answer.py`: prompt v3 (few-shot cho nhiều giá trị và câu hỏi có/không + đoạn trích gợi ý), Pydantic `AnswerOut`, retry sửa JSON một lần.
- `verify.py`: semantic citation verifier bằng LLM (gọi local model), kèm `--verify-citations` trong `tools/ask.py` và `tools/eval_answers.py`.
- `check_grounding()`: kiểm tra số trong câu trả lời có trong evidence được cite (bỏ qua năm 19xx–21xx).
- `tools/build_embeddings.py`, `tools/eval_answers.py` lưu JSONL kết quả.

## Retrieval baseline (99 câu có evidence, seed v2, lọc theo năm, top-5)

| Retriever | Page hit@5 | Quote hit@5 | Quote MRR |
|---|---:|---:|---:|
| BM25 | 97.98% | 95.96% | 0.784 |
| Dense bge-m3 | 87.88% | 82.83% | 0.635 |
| Hybrid RRF (BM25 + dense) | 95.96% | 93.94% | 0.727 |

- Kết quả sau khi thêm table-context (Q005 cũng đã được tách gold quote thành 2 sub-quote; Q056–Q058 đều page_rank=3, quote_rank=3).
- BM25 không lọc năm (99 câu): page 93.94%, quote 91.92%, MRR 0.720.
- BM25 filtered còn miss page Q038, Q080; miss quote thêm Q073, Q093.
- Kết luận tạm thời: trên 100 câu seed v2, BM25 vẫn tốt nhất; dense yếu hơn; RRF fusion chưa có lợi thế. Cần điều chỉnh trọng số/retrieval trước khi dùng hybrid làm mặc định.
- Chi tiết: `eval/results/retrieval_seed_v2_tablectx_*`; bản trước table-context ở `retrieval_seed_v2_*_filtered.json`.

## Answer smoke v3 — qwen2.5:3b, prompt v3, top_k=3 (7 câu)

Kết quả: `eval/results/answer_smoke_v3.jsonl` + `answer_smoke_v3.summary.json`.

- **7/7 output hợp lệ schema**; **6/7 verdict khớp gold** (chỉ Q013 sai).
- Nội dung đúng hoàn toàn (chấm thủ công): **Q001, Q003, Q006, Q008, Q018 (5/7)**;
  - Q005: đúng một phần — nêu VSTEP B1 và IELTS 5.0 và ngưỡng 6.5 nhưng không nêu rõ môn ngoại ngữ tương ứng;
  - Q013: sai — lặp lại câu hỏi với verdict `entailed` thay vì "Không"/`contradicted`.
- Q006 đã sửa (TROY-IT 5.5; EET-AU 6.5). Q018 đã sửa ("Có, nếu đăng ký") nhờ đoạn trích gợi ý + quy tắc phủ định điều kiện.
- Citation precision trung bình: **0.762**; numeric grounding warnings: 1 (cảnh báo năm 2026; đã bỏ qua năm 19xx–21xx sau lần chạy).
- Semantic verifier (3B): chỉ 5/7 trả về JSON hợp lệ; 2 lỗi evidence_id (model trả doc_id); trong 5 báo cáo chỉ 1 `overall_supported=true`, và một số phán quyết sai (ví dụ Q003/Q018 bị đánh dấu unsupported dù được bằng chứng ủng hộ).
  ⇒ Verifier 3B **chưa đáng tin** để tự động gate; cần model mạnh hơn/NLI hoặc chỉnh prompt.
- **qwen2.5:7b (đã pull) test riêng Q013:** trả đúng `contradicted`, cite E1 (đoạn loại trừ FL1–FL4); chưa chạy toàn bộ 7 câu với 7B vì 4 GB VRAM sẽ chậm.

## Full answer eval — 100 câu, qwen2.5:3b, top_k=5

- 99/100 pass JSON schema (Q091 fail: answer rỗng sau retry).
- 86/100 verdict khớp gold_label; citation precision trung bình 0.51; 4 câu có numeric grounding warning.
- Theo loại: negation 1/5 verdict đúng, version 6/9, lookup 14/15, condition 42/45, numeric 23/25.
- Lỗi nổi bật: Q026 bịa "400 triệu đồng" (gold `insufficient`); Q056–Q058 đọc bảng kém; Q070/Q071/Q080/Q099 trả `insufficient` dù nguồn có thông tin; Q091 fail schema.
- **Verdict match 86/100 không phải answer accuracy.** Chấm bởi 4 AI scorer độc lập: **70 correct / 6 partial / 24 incorrect; strict correct 69/100**.
  - 17 câu verdict khớp gold nhưng answer chưa đúng; Q090 answer đúng nhưng verdict sai.
  - Answer correct theo loại: condition 35/45, lookup 10/15, numeric 19/25, version 4/9, negation 2/5, missing_info 0/1.
  - Lỗi phổ biến: wrong_verdict 14, incomplete 12, wrong_fact 6, wrong_polarity 5, off_topic 5, abstention_error 5, table_reading 3, hallucination 1, schema 1.
- Chi tiết: `eval/results/answer_full_100_seed_v2_qwen2.5-3b.report.md`; chấm answer: `eval/results/answer_scoring_full_100_seed_v2.report.md`; kết quả gốc JSONL + summary cùng thư mục.

## 7B trên 31 câu hard — so với 3B

- Cùng cấu hình: prompt v3, BM25 top_k=5, lọc năm; tập 31 câu chưa strict-correct của 3B.
- 3B trên 31 câu: 1 correct / 6 partial / 24 incorrect; verdict match 17/31; strict 0/31.
- 7B trên 31 câu: **15 correct / 3 partial / 13 incorrect; verdict match 22/31; strict 14/31**.
- 7B strict-correct các câu: Q015, Q018, Q023, Q026, Q028, Q031, Q032, Q068, Q070, Q071, Q090, Q094, Q095, Q100.
- 7B vẫn sai: Q004, Q013, Q052, Q056, Q057, Q058, Q066, Q088, Q089, Q091, Q096, Q098, Q099; partial: Q073, Q074, Q080. Q088/Q096 giảm so với 3B.
- Đã chạy tiếp 69 câu còn lại; kết quả full 100 ở mục dưới.
- Chi tiết: `eval/results/answer_hard31_3b_vs_7b.report.md`; điểm 7B hard31: `eval/results/answer_hard31_7b.scored.jsonl`.

## Full 7B — 100 câu (so với 3B)

- Cùng prompt v3, BM25 top_k=5, lọc năm, semantic verifier tắt; 4 AI scorer mới (25 câu/người); retrieval context metadata khớp baseline 3B 100/100.
- 3B: 70 correct / 6 partial / 24 incorrect; verdict 86/100; strict 69/100; citation 0.5104; schema 99/100.
- 7B: **78 correct / 8 partial / 14 incorrect; verdict 89/100; strict 77/100; citation 0.6646; schema 98/100**.
- Fixed strict (3B sai → 7B đúng): 14 câu — Q015, Q018, Q023, Q026, Q028, Q031, Q032, Q068, Q070, Q071, Q090, Q094, Q095, Q100.
- Regressed strict (3B đúng → 7B sai): 6 câu — Q005, Q036, Q039, Q049, Q065, Q079. Unchanged: 80.
- 7B latency: mean 27.26s, median 24.85s, p90 37.05s, max 85.0s (3B mean 5.45s). Peak VRAM 3560 MiB (đo ở lượt 69 câu; baseline 3B không được instrument).
- Spot-check: Q074 scorer cũ partial vs scorer mới correct → adjudication **partial**; nhiều error-type khác biệt không đổi điểm. Chi tiết: `eval/results/answer_scoring_3b_vs_7b_full_spotcheck.md`.
- 7B tốt hơn tổng thể trên benchmark/cấu hình này (strict +8) nhưng **không tốt đều**: condition 33 vs 35 correct; vẫn sai bảng Q056–Q057 (schema) và Q058; nhiều regression. Chưa chạy 7B với verifier/table-aware generation.
- Chi tiết: `eval/results/answer_scoring_3b_vs_7b_full.report.md`; `answer_scoring_full_100_7b.*`; 7B full predictions `answer_full_100_seed_v2_qwen2.5-7b.jsonl`.

## Constraint-Aware Verifier v1 (100 câu) — kết quả ban đầu

- Spec + code: `docs/verifier_v1_spec.md`, `src/admissions_rag/constraint_verifier.py`, `tools/run_constraint_verifier.py`, `tools/finalize_verifier_v1.py`.
- Verifier v1 dùng qwen2.5:3b (prompt v2 + constraint hints) trên 7B base; 92/100 verified, 8 fallback; aggressive verifier đổi answer 5 câu, verdict 9 câu nhưng phần lớn là sửa quá tay (Q002/Q010 ở pilot 7B; Q015/Q018/Q035/Q050/Q061/Q090 ở 3B).
- Policy cuối: giữ base cho câu đã trả lời; chỉ chấp nhận false-abstention rescue và polarity-label guard cho câu có/không. Kết quả: **base 7B strict 77 → v1 strict 79 (+2)**; answer correct 78→79; verdict 89→91; schema 98; citation trung bình không đổi. Chỉ Q027 (label) và Q049 (answer/verdict) thay đổi; 0 strict regression.
- 7B-as-verifier pilot dừng sớm (quá chậm, sửa quá tay). 3B verifier full cũng cần guardrails chặt.
- Chi tiết: `eval/results/verifier_v1_ablation.report.md`; `verifier_v1_ablation.summary.json`; raw `verifier_v1_qwen2.5-3b.jsonl`.
- Kết luận: verifier LLM hiện chưa đáng tin để cải thiện rộng; cần v2 (deterministic constraint/NLI, calibrated confidence, hoặc human-in-the-loop).

## Constraint/NLI Verifier v2 (100 câu)

- Spec + code: `docs/verifier_v2_spec.md`, `src/admissions_rag/nli_verifier.py`, `tools/run_verifier_v2.py`, `tools/score_verifier_v2.py`, `requirements-nli.txt`.
- Setup: base 7B + candidate 3B; deterministic constraints (number grounding, count-answer, dangling list, yes/no polarity) + multilingual mDeBERTa-v3 XNLI entailment (max over top-5 evidence, threshold 0.20; base-vs-alt NLI margin 0.10).
- Kết quả: **base 7B strict 77 → v2 strict 81 (+4)**; answer correct 78→81; verdict 89→93; schema 98; citation 0.6646→0.6452.
- Strict fixed: Q005 (dangling), Q027 (polarity), Q039/Q049 (false-abstention rescue); 0 strict regression. Q088 được chọn nhưng vẫn partial.
- NLI chỉ chạy trên 6 câu cần thiết; model load ~11s, verify mean ~0.04s/câu. Model cần torch + transformers; nếu CPU sẽ rất chậm.
- Hạn chế: v2 là candidate verifier/reranker (3B+7B), không phải self-verification thuần 7B; citation precision giảm vì evidence 3B chưa khớp; chưa đạt mục tiêu 85 (còn Q036, Q065, Q079, Q058, Q074 partial).
- Chi tiết: `eval/results/verifier_v2_ablation.report.md`; `verifier_v2_ablation.summary.json`; predictions `verifier_v2_final.jsonl`.

## Held-out seed v3 (100 câu)

- File: `eval/questions_holdout_v3.jsonl`; H001–H100. Tách khỏi seed v2; chưa dùng để tune verifier.
- Phân bố: 2025:25, 2026:70 (TTTS 25, XTTN 25, QC 20), 2027:5; type lookup 27, condition 25, numeric 25, negation 13, version 10; label entailed 87, contradicted 13, insufficient 0.
- Toàn bộ 127 evidence quotes khớp đúng page nguồn (0 lỗi). 4 AI reviewer độc lập review 100%: 93 OK, 7 NEEDS_FIX, 0 REJECT. Đã xử lý: H018/H034 trùng → giữ H018, thay H034; H028/H030/H100 sửa type; H032 bỏ preamble leak; H055 mở đúng phạm vi nguồn + type numeric. Không còn same-year duplicate đã biết.
- **Human spot-check 30 câu: 30/30 OK** (file `eval/human_review_holdout_v3_spotcheck30.json`; summary `eval/holdout_v3_human_review_30.md`). H098 note đã kiểm tra link/page và ghi chú. 70 câu còn lại AI-reviewed, chưa human-review riêng.
- Hạn chế: held-out chưa có câu `insufficient`; 2027 chỉ 5 câu; cross-year counterparts là cố ý; `HUST-2026-CAPNHAT` vẫn chưa index.
- Chi tiết: `eval/holdout_v3_review_summary.md`; review reports `eval/reviews/holdout_v3_review_1..4.md`.

## Held-out seed v3 — ablation + review correction (100 câu)

- Chạy đúng config: prompt v3, BM25 top_k=5, lọc năm; 3B/7B sinh câu trả lời mới; 4 AI scorer cho mỗi model; deterministic/NLI chỉ chọn giữa candidate 3B/7B đã sinh, không viết lại answer.
- Kết quả: 3B strict 59 (answer correct 59, verdict 85, citation 0.6216); 7B strict 76 (answer correct 77, verdict 89, citation 0.678); **verifier v3 (deterministic candidate selection) strict 80 (+4 so với 7B, 0 regression)**; **v2/NLI strict 78 (+2, 0 regression)**. V3 citation 0.6683.
- Chốt hướng: **v3 deterministic candidate selection** — bỏ NLI, không LLM rewriting; spec `docs/verifier_v3_spec.md`; code `src/admissions_rag/candidate_verifier_v3.py`, `tools/run_verifier_v3.py`. Seed v2 dev: v3 strict 81 (7B 77), verdict 95, citation 0.6338.
- Strict fixed v3: H040, H063, H090, H093; v2: H040, H090. NLI bị loại ở H063/H093 do ngưỡng cố định từ seed v2 → không generalize.
- **Human answer-scoring spot-check: 30/30 agreement** (13 correct / 6 partial / 11 incorrect; v3 22/22, 7B 8/8). Mẫu risk-focused: tất cả câu thay đổi + partial + 8 random; không phải random toàn bộ 100. Chi tiết: `eval/holdout_v3_human_answer_review_30.md`; so khớp: `eval/results/answer_scoring_spotcheck30_agreement.json`.
- v1 chưa rerun trên held-out; cần sinh/scoring answer mới.
- Chi tiết: `eval/results/heldout_v3_ablation.report.md`; `heldout_v3_ablation.summary.json`; raw predictions `answer_holdout_v3_qwen2.5-3b/7b.jsonl`; scoring `answer_scoring_holdout_v3_3b/7b.jsonl`.
- **Báo cáo tiếng Anh đầy đủ (22/12/2026):** `docs/verifier_v3_report_en.md` — phương pháp, kết quả dev/held-out, paired stats, human validation, error analysis 20 ca fail còn lại và limitations. Số liệu thống kê: `eval/results/verifier_v3_analysis.json`.
- **Review correction 22/12/2026:** polarity guard được siết (chỉ đổi khi “Không” đứng riêng hoặc `không + predicate` trực tiếp của câu hỏi “có … không?”), number grounding so khớp token số nguyên; thêm test. Held-out post-review: strict 80 (giữ), verdict **96** (trước 97), answer correct 80; nguồn 7B 91 / 3B 8 / 7b+polarity 1 (trước 90/8/2). Dev giữ nguyên strict 81, verdict 95. Vì sửa dựa trên held-out, v3 post-review không còn là held-out tinh khiết; cần held-out mới cho công bố.
- **Review lần 2:** chặn mọi answer mở đầu bằng “Có”/“Đúng” khỏi polarity guard (kể cả “Có, nhưng không…”), số nhiều dấu phân cách (`1.500.000`) giữ nguyên một token. Chạy lại 200 dòng: 0 thay đổi source/verdict; metrics giữ nguyên. Giới hạn chấp nhận: bỏ sót một số cách nói phủ định, không chuẩn hoá định dạng số. **Luật v3 đã đóng băng** — tag `verifier-v3-frozen-2026-12-22`; xem `docs/verifier_v3_freeze.md`.

## Chưa có / cần làm

- Đã có **100 câu seed v2** (Q001–Q100, human review 100/100) và **100 câu held-out seed v3** (H001–H100, AI review 100%, human spot-check 30/30 OK).
- Verifier v2/NLI trên held-out chỉ +2 strict, thua v3 deterministic (+4); đã chốt v3 deterministic; human answer scoring đã hoàn tất 30/30 agreement.
- Hybrid retrieval chưa vượt BM25; cần tinh chỉnh fusion / kiểm tra theo nhóm câu hỏi.
- Dense/hybrid answer-level chưa chạy (mới chạy retrieval).
- Văn bản Bộ GD&ĐT chưa có trong corpus; mới có văn bản HUST.
- Chưa có held-out mới cho v3 post-review; chưa có human eval toàn bộ 100; chưa có demo UI.

## Việc tiếp theo

1. Xin feedback cho `docs/verifier_v3_report_en.md`; không tune thêm v3 trên held-out v3 (post-review đã không còn tinh khiết).
2. Nếu làm v4: tạo dev mới + held-out mới; ưu tiên table/list extraction (5 lỗi), multi-part (4), retrieval misses (4).
3. Bổ sung văn bản Bộ GD&ĐT và OCR `HUST-2026-CAPNHAT` nếu muốn mở coverage.
