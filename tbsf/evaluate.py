from __future__ import annotations

from typing import Any

from tbsf.arxiv_agent.enrich import enrich_paper, enriched_to_paper_input
from tbsf.ingest import extract_arxiv_id, fetch_arxiv_by_id
from tbsf.scorer import DeterministicScorer, PaperInput


def evaluate_paper_input(paper: PaperInput, url: str = "") -> dict[str, Any]:
    scorer = DeterministicScorer()
    bd = scorer.evaluate(paper)
    if url:
        paper.url = url
    return {
        "title": paper.title,
        "url": url or paper.url,
        "score": bd.total,
        "rating_emoji": scorer.rating_emoji(bd.total),
        "published_date": scorer.format_date(paper.published),
        "topic_tags": ["другое"],
        "description": (
            f"Автооценка TBSF v{scorer.rubric.version}, vector={bd.topic_vector or 'нет'}. "
            f"Выглядит частично релевантной: для полного описания нужен LLM."
        ),
        "topic_vector": bd.topic_vector,
        "rubric_version": scorer.rubric.version,
        "breakdown": {
            "topic": bd.topic,
            "freshness": bd.freshness,
            "code": bd.code,
            "dataset": bd.dataset,
            "license": bd.license,
            "author": bd.author,
            "venue": bd.venue,
            "penalties": bd.penalties,
        },
    }


def evaluate_url(url: str) -> dict[str, Any]:
    arxiv_id = extract_arxiv_id(url)
    if not arxiv_id:
        raise ValueError(f"Не удалось распознать arXiv ID: {url}")
    paper = fetch_arxiv_by_id(arxiv_id)
    enriched = enrich_paper(paper)
    pin = enriched_to_paper_input(enriched)
    canonical = enriched.get("url") or f"https://arxiv.org/abs/{arxiv_id}"
    return evaluate_paper_input(pin, url=canonical)
