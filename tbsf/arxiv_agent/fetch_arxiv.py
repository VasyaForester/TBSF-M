from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from xml.etree import ElementTree

import httpx

ATOM_NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}

DEFAULT_QUERY = (
    'all:"agent security" OR all:"agentic security" OR all:"model context protocol" '
    'OR all:"prompt injection" OR all:"RAG poisoning" OR all:"model extraction" '
    'OR all:"vector database" OR all:"LLM serving" OR all:"sandbox escape" '
    'OR all:"function hijacking" OR all:"multimodal attack" OR all:"model backdoor"'
)


@dataclass
class ArxivPaper:
    arxiv_id: str
    title: str
    abstract: str
    authors: list[str]
    published: datetime
    url: str
    pdf_url: str
    categories: list[str]


def _parse_arxiv_id(entry_id: str) -> str:
    m = re.search(r"arxiv\.org/abs/([^/\s]+)", entry_id)
    return m.group(1) if m else entry_id.rsplit("/", 1)[-1]


def parse_atom_feed(xml_text: str) -> list[ArxivPaper]:
    root = ElementTree.fromstring(xml_text)
    papers: list[ArxivPaper] = []
    for entry in root.findall("atom:entry", ATOM_NS):
        entry_id = entry.findtext("atom:id", default="", namespaces=ATOM_NS)
        arxiv_id = _parse_arxiv_id(entry_id)
        title = (entry.findtext("atom:title", default="", namespaces=ATOM_NS) or "").strip()
        abstract = (entry.findtext("atom:summary", default="", namespaces=ATOM_NS) or "").strip()
        published_raw = entry.findtext("atom:published", default="", namespaces=ATOM_NS)
        published = datetime.fromisoformat(published_raw.replace("Z", "+00:00"))
        authors = [
            a.findtext("atom:name", default="", namespaces=ATOM_NS)
            for a in entry.findall("atom:author", ATOM_NS)
        ]
        authors = [a for a in authors if a]
        categories = [
            c.attrib.get("term", "")
            for c in entry.findall("atom:category", ATOM_NS)
        ]
        url = f"https://arxiv.org/abs/{arxiv_id}"
        pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
        papers.append(
            ArxivPaper(
                arxiv_id=arxiv_id,
                title=title,
                abstract=abstract,
                authors=authors,
                published=published,
                url=url,
                pdf_url=pdf_url,
                categories=categories,
            )
        )
    return papers


def fetch_arxiv(
    query: str = DEFAULT_QUERY,
    max_results: int = 20,
    start: int = 0,
    timeout: float = 30.0,
) -> list[ArxivPaper]:
    params = {
        "search_query": query,
        "start": start,
        "max_results": max_results,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }
    url = "https://export.arxiv.org/api/query"
    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        resp = client.get(url, params=params)
        resp.raise_for_status()
    return parse_atom_feed(resp.text)


def paper_to_dict(paper: ArxivPaper) -> dict[str, Any]:
    return {
        "arxiv_id": paper.arxiv_id,
        "title": paper.title,
        "abstract": paper.abstract,
        "authors": paper.authors,
        "published": paper.published.date().isoformat(),
        "url": paper.url,
        "pdf_url": paper.pdf_url,
        "categories": paper.categories,
    }
