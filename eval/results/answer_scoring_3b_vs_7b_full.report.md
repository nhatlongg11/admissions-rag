# Full comparison — qwen2.5:3b vs qwen2.5:7b (100 câu seed v2)

Cùng prompt v3, BM25, top_k=5, lọc theo năm, semantic verifier tắt; 100 câu seed v2; chấm bởi 4 AI scorer độc lập theo cùng rubric.

## Tổng hợp

| Metric | qwen2.5:3b | qwen2.5:7b |
|---|---:|---:|
| Answer correct | 70 | 78 |
| Answer partial | 6 | 8 |
| Answer incorrect | 24 | 14 |
| Verdict match | 86 | 89 |
| Strict correct | **69** | **77** |
| Citation precision avg | 0.5104 | 0.6646 |
| JSON schema pass | 99/100 (99%) | 98/100 (98%) |
| Grounding warning rows | 4 | 3 |
| Latency mean (s) | 5.45 | 27.26 |
| Latency median (s) | 5.1 | 24.85 |
| Latency min (s) | 3.8 | 16.9 |
| Latency p90 (s) | 6.21 | 37.05 |
| Latency p95 (s) | 6.5 | 40.31 |
| Latency max (s) | 26.8 | 85.0 |
| Peak VRAM (MiB) | not instrumented at baseline | 3560 (remaining 69 run) |

## Fixed / regression / unchanged (theo strict_correct)

- Fixed (3B sai strict → 7B đúng strict): **14** — Q015, Q018, Q023, Q026, Q028, Q031, Q032, Q068, Q070, Q071, Q090, Q094, Q095, Q100
- Regressed (3B đúng strict → 7B sai strict): **6** — Q005, Q036, Q039, Q049, Q065, Q079
- Unchanged: 80 câu

## Fixed / regression answer correctness (không xét verdict)

- Improved: 16 — Q015, Q018, Q023, Q026, Q027, Q028, Q031, Q032, Q068, Q070, Q071, Q074, Q080, Q094, Q095, Q100
- Regressed: 8 — Q005, Q036, Q039, Q049, Q065, Q079, Q088, Q096

## Theo question_type

| Loại | n | 3B correct | 7B correct | 3B strict | 7B strict |
|---|---:|---:|---:|---:|---:|
| condition | 45 | 35 | 33 | 35 | 33 |
| lookup | 15 | 10 | 12 | 10 | 12 |
| missing_info | 1 | 0 | 1 | 0 | 1 |
| negation | 5 | 2 | 4 | 1 | 4 |
| numeric | 25 | 19 | 21 | 19 | 21 |
| version | 9 | 4 | 7 | 4 | 6 |

## Error types

| Error type | 3B | 7B |
|---|---:|---:|
| wrong_verdict | 14 | 11 |
| incomplete | 12 | 8 |
| wrong_fact | 6 | 5 |
| abstention_error | 5 | 5 |
| off_topic | 5 | 2 |
| wrong_polarity | 5 | 1 |
| table_reading | 3 | 0 |
| schema | 1 | 2 |
| hallucination | 1 | 0 |

## Retrieval reuse

- Retrieved top-5 metadata (doc_id/page) trùng baseline 3B: 100/100 câu.

## Human spot-check

- **Chưa phải human spot-check độc lập**: lead agent đã rà soát thủ công các bất đồng và ca high-impact; cần người xác nhận cuối.
- Bất đồng scorer: **Q074** (hard31 chấm partial, full100 chấm correct) → adjudication **partial** vì có thêm công thức sai `Điểm thi ĐGTD × 40/60`; đã cập nhật full scoring (7B: 78 correct / 8 partial / 14 incorrect, strict 77).
- Các ca ảnh hưởng kết luận (Q026, Q027, Q005, Q036, Q039, Q049, Q065, Q079, Q056–Q058, Q088/Q096, Q090) đã được kiểm tra; chi tiết: `eval/results/answer_scoring_3b_vs_7b_full_spotcheck.md`.
- Không có bất đồng nhãn nào khác giữa scoring hard31 cũ và full100 mới; một số khác biệt error-type không làm đổi điểm.

## File

- 7B full predictions: `eval/results/answer_full_100_seed_v2_qwen2.5-7b.jsonl`
- 7B full scoring: `eval/results/answer_scoring_full_100_7b.jsonl`
- 7B summary: `eval/results/answer_scoring_full_100_7b.summary.json`
- Baseline 3B giữ nguyên: `answer_full_100_seed_v2_qwen2.5-3b.*`, `answer_scoring_full_100_seed_v2.*`
- Hard31 giữ nguyên: `answer_hard31_*`, `hard31_7b_batch_*.json`
