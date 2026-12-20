from __future__ import annotations

import re
import sys
from pathlib import Path

import requests
from bs4 import BeautifulSoup

sys.stdout.reconfigure(encoding="utf-8")

HEADERS = {"User-Agent": "Mozilla/5.0 (research ingestion; local use)"}
pages = {
    "2026_info": "https://hust.edu.vn/vi/tuyen-sinh/dai-hoc/de-an-tuyen-sinh-nam-2025-567354.html",
    "2026_reg": "https://hust.edu.vn/vi/tuyen-sinh/dai-hoc/quy-che-tuyen-sinh-567343.html",
    "2027_plan": "https://hust.edu.vn/vi/tuyen-sinh/dai-hoc/thong-tin-tuyen-sinh-dai-hoc-nam-2027-651881.html",
}

for name, url in pages.items():
    try:
        r = requests.get(url, headers=HEADERS, timeout=40)
        print("==", name, r.status_code, len(r.content), url)
        r.encoding = r.apparent_encoding
        soup = BeautifulSoup(r.text, "html.parser")
        links = []
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if ".pdf" in href.lower() or "uploads" in href.lower():
                links.append((a.get_text(" ", strip=True)[:100], href))
        for text, href in links:
            print("   ", text, "->", href)
    except Exception as exc:  # noqa: BLE001
        print("ERROR", name, repr(exc))
