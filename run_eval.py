#!/usr/bin/env python3
"""CLI: evaluate text or run golden-case regression."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from tbsf.formatter import format_expansion, format_table_row
from tbsf.llm_eval import llm_result_from_dict, merge_llm_result
from tbsf.repo_checks import check_github_repo, extract_github_urls
from tbsf.scorer import DeterministicScorer, PaperInput, RepoInfo


def main() -> int:
    parser = argparse.ArgumentParser(description="TBSF evaluator CLI")
    parser.add_argument("--title", default="")
    parser.add_argument("--text", default="")
    parser.add_argument("--url", default="")
    parser.add_argument("--published", default="")
    parser.add_argument("--file", type=Path, help="Read text from file")
    parser.add_argument("--github", help="GitHub repo URL for code checks")
    parser.add_argument("--expand", action="store_true", help="Print score breakdown")
    parser.add_argument("--json", action="store_true", help="Print JSON result")
    args = parser.parse_args()

    text = args.text
    if args.file:
        text = args.file.read_text(encoding="utf-8")

    repo: RepoInfo | None = None
    github = args.github
    if not github:
        urls = extract_github_urls(text)
        github = urls[0] if urls else None
    if github:
        repo = check_github_repo(github).info

    paper = PaperInput(
        title=args.title or "Untitled",
        text=text,
        url=args.url,
        published=args.published or None,
        repo=repo,
    )
    scorer = DeterministicScorer()
    bd = scorer.evaluate(paper)
    eval_data = {
        "title": paper.title,
        "url": paper.url,
        "score": bd.total,
        "rating_emoji": scorer.rating_emoji(bd.total),
        "published_date": scorer.format_date(paper.published),
        "topic_tags": ["другое"],
        "description": (
            f"Автооценка TBSF v{scorer.rubric.version}, vector={bd.topic_vector}. "
            f"Выглядит частично релевантной: для описания нужен LLM."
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

    if args.json:
        print(json.dumps(eval_data, ensure_ascii=False, indent=2))
    elif args.expand:
        print(format_expansion(eval_data))
    else:
        print(format_table_row(eval_data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
