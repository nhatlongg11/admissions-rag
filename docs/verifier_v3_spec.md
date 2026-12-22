# Verifier v3 — deterministic candidate selection

**Chốt hướng:** verifier v3 dùng **deterministic constraint gate** để chọn giữa candidate 7B (base) và 3B (alternative). Không dùng NLI, không gọi LLM để sửa/viết lại câu trả lời.

> **Sửa sau review 22/12/2026.** Bản v3 đầu tiên dùng polarity guard quá rộng (mọi answer yes/no `entailed` có chữ “không”) và number grounding dạng substring (`"5"` khớp trong `"2025"`). Đã sửa: number grounding tách token số nguyên; polarity guard chỉ bật khi answer bắt đầu bằng “Không” đứng riêng (theo sau là dấu câu/hết câu) hoặc chứa trực tiếp `không +` các từ đầu của predicate sau “có” trong câu hỏi “có … không?”. Đã thêm unit test. Kết quả held-out sau sửa: verdict **96** (trước 97), strict vẫn 80, answer correct 80; 7B 91 / 3B 8 / 7b+polarity 1 (trước 90 / 8 / 2). Dev unchanged: strict 81, verdict 95. Vì sửa dựa trên việc soi held-out, v3 post-review không còn là test tinh khiết — cần held-out mới nếu muốn claim sạch.

> **Review lần 2 (22/12/2026).** Chặn thêm trường hợp answer mở đầu bằng “Có”/“Đúng” (không bao giờ đảo, kể cả có “không” ở mệnh đề sau); regex số đổi thành `\d+(?:[.,]\d+)*` để giữ `1.500.000` là một token. Chạy lại 200 dòng dev + held-out: không dòng nào đổi verdict/nguồn; metrics giữ nguyên 80/96 và 81/95. Giới hạn chấp nhận: bỏ sót phủ định diễn đạt khác và không chuẩn hoá định dạng số. **Luật đã đóng băng** — tag `verifier-v3-frozen-2026-12-22`, chi tiết `docs/verifier_v3_freeze.md`.

## Cấu hình

- Base: qwen2.5:7b, prompt v3, BM25 top_k=5, lọc năm.
- Alternative: qwen2.5:3b, cùng retrieval/prompt.
- Candidate answers đã sinh sẵn; verifier chỉ chọn candidate hoặc đổi verdict label theo luật.
- Không dùng gold labels/answers ở inference.

## Luật chọn (v3)

Gọi `alt_ok` khi tất cả điều kiện sau đúng:

1. Alternative là JSON valid, answer không rỗng, verdict ≠ `insufficient`.
2. Mọi **token số** trong answer alternative đều xuất hiện như một token số nguyên trong top-5 evidence; không so khớp chuỗi con kiểu `"5"` nằm trong `"2025"`.
3. Nếu câu hỏi hỏi số lượng (“bao nhiêu”), answer phải có một con số sau khi bỏ các tham chiếu kiểu `Bảng 1` / `Table 1` / `STT 1`.

Quyết định:

- **False-abstention rescue:** nếu base invalid hoặc `insufficient` và `alt_ok` → chọn 3B.
- **Dangling-list completion:** nếu base là câu hỏi mở, đã trả lời, nhưng answer kết thúc bằng “hoặc”, “và”, “;”, “+” (danh sách dở) và `alt_ok` → chọn 3B.
- **Polarity label guard (sau review):** chỉ khi câu hỏi có/không, verdict `entailed`, và answer phủ định trực tiếp câu hỏi: (a) bắt đầu bằng “Không” đứng riêng (theo sau là dấu câu/hết câu), hoặc (b) có `không` trực tiếp trước tối đa 4 từ đầu của predicate sau “có” trong câu hỏi “có … không?”. Khi đó đổi verdict thành `contradicted`; không đổi nội dung answer. Không còn quét mọi chữ “không” — ví dụ “được đăng ký không quá 5 nguyện vọng” không bị đảo.
- Trường hợp khác: giữ 7B.

Không có NLI threshold, không có LLM rewriting. Bản pre-review không tune trên held-out v3; bản sửa polarity post-review đã dùng quan sát held-out (xem note trên).

## Kết quả

### Held-out seed v3 (test độc lập, 100 câu)

| Condition | Correct | Partial | Incorrect | Verdict match | Strict | Schema valid | Citation precision |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3B | 59 | 12 | 29 | 85 | 59 | 98 | 0.6216 |
| 7B | 77 | 6 | 17 | 89 | 76 | 100 | 0.6780 |
| **v3 (deterministic, post-review)** | **80** | **4** | **16** | **96** | **80** | **100** | **0.6683** |
| v2 (NLI, tham chiếu) | 78 | 6 | 16 | 94 | 78 | 100 | 0.6667 |

- v3: **+4 strict so với 7B**, 0 strict regression; strict fixed: H040, H063, H090, H093.
- Verifier v3 dùng 3B cho 8 câu, đổi polarity label cho 1 câu; 91 câu giữ 7B.
- NLI v2 chỉ +2 và thua v3 trên held-out; NLI gate không được dùng trong v3.
- Held-out schema 100/100; citation precision giảm nhẹ so với 7B (0.6780 → 0.6683).
- v3 inference: mean 0.006s/câu, max 0.011s (không tính thời gian sinh 3B/7B); so với v2 NLI phải load model NLI.

### Seed v2 (dev, chỉ để tham khảo)

- 7B: strict 77, answer correct 78, verdict 89, schema valid 98.
- v3: **strict 81**, answer correct 81, verdict 95, schema valid 98, citation 0.6338.
- Strict fixed: Q005, Q027, Q039, Q049; 0 strict regression.
- v3 đạt cùng strict 81 với v2 NLI trên dev nhưng đơn giản hơn và không cần torch/transformers.

## Hạn chế / cần làm

- Đây là **candidate selection/reranker 3B+7B**, không phải self-verification thuần 7B. Kết quả phải được đọc trong setup đó.
- v1 chưa rerun trên held-out; cần sinh/scoring câu trả lời mới.
- **Human answer-scoring spot-check đã làm (2026-12-22):** 30/30 thẻ đồng thuận với AI scorer (v3 22/22, 7B 8/8; 13 correct / 6 partial / 11 incorrect). Mẫu risk-focused gồm tất cả câu v3 thay đổi, mọi câu partial và 8 câu random; không phải random toàn bộ 100. Chi tiết: `eval/holdout_v3_human_answer_review_30.md`.
- Human evaluation toàn bộ 100 câu / human eval độc lập vẫn chưa có.
- Held-out v3 không có câu `insufficient`; không đo được abstention recall.
- Citation precision của v3 giảm nhẹ; cần cải thiện citation selection nếu muốn báo cáo citation.
- Luật ban đầu được thiết kế trên seed v2. Bản sửa polarity sau review có dùng quan sát held-out v3, nên các con số held-out hiện tại là **post-review**; cần benchmark mới cho một đánh giá sạch.

## Artifacts

- **Full English report + error analysis:** `docs/verifier_v3_report_en.md`
- Report statistics: `eval/results/verifier_v3_analysis.json`
- Code: `src/admissions_rag/candidate_verifier_v3.py`, `tools/run_verifier_v3.py`
- Held-out v3 final predictions: `eval/results/verifier_v3_final_holdout_v3.jsonl`
- Held-out v3 run summary: `eval/results/verifier_v3_holdout_v3.summary.json`
- Held-out v3 ablation (post-review; condition `deterministic` = v3 sau sửa): `eval/results/heldout_v3_ablation.summary.json` / `.report.md`
- Rule freeze: `docs/verifier_v3_freeze.md`
- Dev seed v2 final predictions: `eval/results/verifier_v3_final_seed_v2.jsonl`; summary: `eval/results/verifier_v3_seed_v2.summary.json`
