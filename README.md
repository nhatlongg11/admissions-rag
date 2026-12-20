# admissions-rag

**Constraint-Aware RAG cho quy chế tuyển sinh đại học Việt Nam** — repo khởi đầu cho dự án nghiên cứu (mục tiêu: hồ sơ ứng tuyển lab NLP năm 2027).

> Tài liệu lộ trình đầy đủ: `F:\RAG_LEARNING.docx` (Impact Edition 2.0).
> Bản PDF: `F:\RAG_LEARNING.pdf`.

## Mục tiêu của repo

- Xây **benchmark tiếng Việt** 200–400 câu hỏi về quy chế tuyển sinh, có gold answer, gold evidence, nhãn `entailed / contradicted / insufficient`, cặp đối chứng và cặp phiên bản.
- Xây **pipeline constraint-aware**: clause-aware chunking → trích xuất ràng buộc có schema → hybrid retrieval có lọc năm/trường → NLI/rule verification → trả lời có citation hoặc `insufficient`.
- Đo lường nghiêm túc: baselines, ablation, phân tích lỗi, human eval nhỏ, báo cáo tiếng Anh.

## Trạng thái hiện tại

- [x] Dựng cấu trúc repo, schema `Constraint`, test cơ bản.
- [x] Xác nhận lab mục tiêu: NLP Lab, Kyung Hee University (PI: Seong-Bae Park); xem `docs/lab_target.md`.
- [ ] Điền `docs/scope.md`: chọn **một trường**, **2–3 năm**, danh mục tài liệu.
- [ ] Thu thập 10–15 tài liệu gốc (quy chế/thông tư + đề án tuyển sinh của trường).
- [ ] Viết 20–50 câu hỏi seed đầu tiên.
- [ ] Dựng baseline direct LLM + BM25/dense RAG.
- [ ] Tạo benchmark v1 và verifier.

## Cài đặt nhanh (PowerShell)

```powershell
cd F:\admissions-rag
uv venv
.venv\Scripts\Activate.ps1
uv pip install -r requirements.txt
pytest -q
```

Sau khi cài Ollama (cho LLM local), pull model:

```powershell
ollama pull qwen2.5:3b
ollama pull qwen2.5:7b
```

> Ghi chú phần cứng: laptop 16 GB RAM, RTX 3050 Laptop 4 GB VRAM. Chỉ chạy một LLM tại một thời điểm; embedding/rerank ưu tiên CPU.

## Cấu trúc thư mục

```
admissions-rag/
  data/
    raw/          # snapshot HTML/PDF gốc (không commit nếu bản quyền không cho)
    processed/    # text đã chuẩn hóa, chunk + metadata
  docs/
    proposal.md   # đề cương 1 trang
    scope.md      # phạm vi: trường, năm, tài liệu cần thu thập
    annotation_guide.md
    lab_target.md # thông tin lab mục tiêu + việc cần làm
  eval/
    seed_questions.md
    questions.example.json
    sources.csv
  src/admissions_rag/
    schema.py     # Pydantic model cho Constraint
  tests/
    test_schema.py
  requirements.txt
  pytest.ini
  README.md
  .gitignore
```

## Việc cần làm ngay (theo thứ tự)

1. Điền `docs/scope.md`: chọn trường, năm, danh sách tài liệu; kiểm tra trạng thái hiệu lực.
2. Tải tài liệu gốc vào `data/raw/` kèm `sources.csv`; chưa commit toàn văn tài liệu.
3. Điền `docs/lab_target.md`: tên lab, 3 bài gần đây, thời điểm nhận sinh viên.
4. Chọn 20 câu hỏi seed, điền tên trường/điều/khoản cụ thể.
5. Viết baseline đầu tiên (direct LLM + BM25 RAG) sau khi có 5–10 tài liệu.

## Nguyên tắc

- Không bịa số liệu; mọi con số trong báo cáo/CV lấy từ `eval/results/`.
- Không phát hành lại toàn văn tài liệu có bản quyền; chỉ phát hành câu hỏi/nhãn/trích dẫn ngắn + URL.
- Không dự đoán đỗ/trượt; hệ thống là công cụ tra cứu tài liệu, không phải cổng thông tin chính thức.
- AI được dùng để viết code nhanh, nhưng phải được kiểm chứng bằng test và đọc code.
