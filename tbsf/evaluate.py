from __future__ import annotations

from typing import Any

from tbsf.arxiv_agent.enrich import enrich_paper, enriched_to_paper_input
from tbsf.ingest import extract_arxiv_id, fetch_arxiv_by_id
from tbsf.scorer import DeterministicScorer, PaperInput


def evaluate_paper_input(paper: PaperInput, url: str = "") -> dict[str, Any]:
    if url:
        paper.url = url
    if not paper.arxiv_id and paper.url:
        paper.arxiv_id = extract_arxiv_id(paper.url)
    scorer = DeterministicScorer()
    return scorer.project(scorer.evaluate(paper))


def evaluate_url(url: str) -> dict[str, Any]:
    arxiv_id = extract_arxiv_id(url)
    if not arxiv_id:
        raise ValueError(f"Не удалось распознать arXiv ID: {url}")
    paper = fetch_arxiv_by_id(arxiv_id)
    enriched = enrich_paper(paper)
    pin = enriched_to_paper_input(enriched)
    pin.arxiv_id = arxiv_id.split("v")[0]
    canonical = enriched.get("url") or f"https://arxiv.org/abs/{arxiv_id}"
    return evaluate_paper_input(pin, url=canonical)
