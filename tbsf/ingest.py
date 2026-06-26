from __future__ import annotations

import re
from typing import Any

_ARXIV_ID_RE = re.compile(
    r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})(?:v\d+)?",
    re.IGNORECASE,
)
_URL_RE = re.compile(r"https?://[^\s\]<>,;]+", re.IGNORECASE)


def extract_urls(text: str) -> list[str]:
    return list(dict.fromkeys(_URL_RE.findall(text or "")))


def extract_arxiv_id(url_or_text: str) -> str | None:
    m = _ARXIV_ID_RE.search(url_or_text)
    if m:
        return m.group(1)
    bare = re.fullmatch(r"\d{4}\.\d{4,5}(?:v\d+)?", (url_or_text or "").strip())
    if bare:
        return bare.group(0).split("v")[0]
    return None


def fetch_arxiv_by_id(arxiv_id: str):
    from tbsf.arxiv_agent.fetch_arxiv import fetch_arxiv

    papers = fetch_arxiv(query=f"id:{arxiv_id}", max_results=1)
    if not papers:
        raise ValueError(f"arXiv paper not found: {arxiv_id}")
    return papers[0]
