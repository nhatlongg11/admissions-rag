from __future__ import annotations

import json
import sys
from pathlib import Path

import fitz
import requests

sys.stdout.reconfigure(encoding="utf-8")
base = Path(__file__).resolve().parent.parent
manifest = json.loads((base / "data" / "sources_manifest.json").read_text(encoding="utf-8"))
raw = base / "data" / "raw"
raw.mkdir(parents=True, exist_ok=True)
headers = {"User-Agent": "Mozilla/5.0 (research ingestion; local use)"}

for rec in manifest:
    path = raw / f"{rec['doc_id']}.pdf"
    if not path.exists() or path.stat().st_size < 1000:
        r = requests.get(rec["source_url"], headers=headers, timeout=90)
        print(rec["doc_id"], "HTTP", r.status_code, "bytes", len(r.content))
        r.raise_for_status()
        path.write_bytes(r.content)
    try:
        doc = fitz.open(path)
        print("===", rec["doc_id"], "pages:", doc.page_count, "size:", path.stat().st_size)
        for page_no in range(min(2, doc.page_count)):
            text = doc[page_no].get_text("text")
            print(f"--- page {page_no + 1} ---")
            print(text[:1800])
        doc.close()
    except Exception as exc:  # noqa: BLE001
        print("EXTRACT ERROR", rec["doc_id"], repr(exc))
