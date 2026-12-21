# Hard-subset comparison — qwen2.5:3b vs qwen2.5:7b (31 câu)

Tập con: 31 câu chưa strict-correct trong full 100 eval của qwen2.5:3b.
Cùng prompt v3, BM25 top-k=5, lọc năm; answer correctness được chấm bởi AI scorer độc lập.

| Model | correct | partial | incorrect | verdict match | strict correct |
|---|---:|---:|---:|---:|---:|
| qwen2.5:3b | 1 | 6 | 24 | 17 | 0 |
| qwen2.5:7b | 15 | 3 | 13 | 22 | 14 |

- Strict cải thiện: **+14**; verdict match cải thiện **+5**.
- 7B strict-correct: Q015, Q018, Q023, Q026, Q028, Q031, Q032, Q068, Q070, Q071, Q090, Q094, Q095, Q100
- Answer correctness được cải thiện: Q015, Q018, Q023, Q026, Q027, Q028, Q031, Q032, Q068, Q070, Q071, Q074, Q080, Q094, Q095, Q100
- Answer correctness bị giảm so với 3B: Q088, Q096
- 7B vẫn sai hoàn toàn: Q004, Q013, Q052, Q056, Q057, Q058, Q066, Q088, Q089, Q091, Q096, Q098, Q099
- 7B partial: Q073, Q074, Q080
- 7B vẫn fail schema: Q056, Q057

## Ghi chú

- 7B cải thiện rõ ở Q015, Q018, Q023, Q026, Q028, Q031, Q032, Q068, Q070, Q071, Q090, Q094, Q095, Q100.
- 7B vẫn sai ở Q013, Q052, Q056, Q057, Q058, Q066, Q088, Q089, Q091, Q096, Q098, Q099.
- Q088 và Q096 bị giảm độ đúng so với 3B (partial → incorrect).
- Q056/Q057 7B fail schema; Q058 vẫn đọc bảng kém.
- Q073/Q074 vẫn partial; Q080 partial; Q027 answer đúng nhưng verdict sai.

- Chi tiết 7B đã chấm: `eval/results/answer_hard31_7b.scored.jsonl`
