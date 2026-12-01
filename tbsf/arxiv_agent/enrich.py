from __future__ import annotations

import re
from typing import Any

from tbsf.arxiv_agent.fetch_arxiv import ArxivPaper
from tbsf.repo_checks import check_github_repo, extract_github_urls
from tbsf.scorer import PaperInput, RepoInfo

_URL_RE = re.compile(r"https?://[^\s\]>]+", re.IGNORECASE)


def extract_urls(text: str) -> list[str]:
    return list(dict.fromkeys(_URL_RE.findall(text or "")))


def enrich_paper(paper: ArxivPaper) -> dict[str, Any]:
    combined = f"{paper.title}\n{paper.abstract}"
    github_urls = extract_github_urls(combined)
    repo_info: RepoInfo | None = None
    repo_url: str | None = None
    if github_urls:
        repo_url = github_urls[0]
        result = check_github_repo(repo_url)
        repo_info = result.info

    return {
        "arxiv_id": paper.arxiv_id,
        "title": paper.title,
        "text": paper.abstract,
        "authors": paper.authors,
        "affiliations": [],
        "venue_hint": "arxiv",
        "published": paper.published.date().isoformat(),
        "url": paper.url,
        "repo_url": repo_url,
        "repo": repo_info,
        "all_urls": extract_urls(combined),
    }


def enriched_to_paper_input(data: dict[str, Any]) -> PaperInput:
    return PaperInput(
        title=data.get("title", ""),
        text=data.get("text", ""),
        url=data.get("url", ""),
        published=data.get("published"),
        authors=list(data.get("authors", [])),
        affiliations=list(data.get("affiliations", [])),
        venue_hint=data.get("venue_hint", "arxiv"),
        repo=data.get("repo"),
        repo_url=data.get("repo_url") or "",
        arxiv_id=data.get("arxiv_id"),
    )
