from __future__ import annotations

import argparse
import logging
import os
import time
from datetime import date

from dotenv import load_dotenv

from tbsf.arxiv_agent.enrich import enrich_paper, enriched_to_paper_input
from tbsf.arxiv_agent.fetch_arxiv import DEFAULT_QUERY, fetch_arxiv
from tbsf.arxiv_agent.state import init_db, is_processed, mark_processed, save_evaluation
from tbsf.arxiv_agent.telegram import publish_evaluation
from tbsf.formatter import format_table_row
from tbsf.llm_eval import merge_llm_result
from tbsf.scorer import DeterministicScorer, PaperInput

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def evaluate_deterministic_only(paper: PaperInput, url: str = "") -> dict:
    scorer = DeterministicScorer()
    bd = scorer.evaluate(paper)
    total = bd.total
    return {
        "title": paper.title,
        "url": url,
        "score": total,
        "rating_emoji": scorer.rating_emoji(total),
        "published_date": scorer.format_date(paper.published),
        "topic_tags": ["другое"],
        "description": (
            f"Автоматическая оценка без LLM: vector={bd.topic_vector}. "
            f"Выглядит частично релевантной: требуется ручная проверка описания."
        ),
        "cyber_risk": bd.cyber_risk_bonus,
        "offensive": bd.offensive_bonus,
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


def run_once(dry_run: bool = False) -> list[dict]:
    load_dotenv()
    init_db()
    query = os.environ.get("ARXIV_QUERY", DEFAULT_QUERY)
    max_results = int(os.environ.get("ARXIV_MAX_RESULTS", "10"))
    ref = date.today()

    papers = fetch_arxiv(query=query, max_results=max_results)
    results: list[dict] = []
    scorer = DeterministicScorer()

    for paper in papers:
        if is_processed(paper.arxiv_id):
            logger.info("skip processed %s", paper.arxiv_id)
            continue

        enriched = enrich_paper(paper)
        pin = enriched_to_paper_input(enriched)
        pin.url = enriched["url"]
        eval_data = evaluate_deterministic_only(pin, url=enriched["url"])
        row = format_table_row(eval_data)
        logger.info("%s -> %s%%", paper.arxiv_id, eval_data["score"])
        print(row)

        if not dry_run:
            save_evaluation(eval_data, arxiv_id=paper.arxiv_id)
            mark_processed(paper.arxiv_id)
            try:
                publish_evaluation(eval_data)
            except ValueError as e:
                logger.warning("telegram skipped: %s", e)
            except Exception as e:
                logger.error("telegram failed: %s", e)

        results.append(eval_data)

    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="TBSF arXiv hourly agent")
    parser.add_argument("--once", action="store_true", help="Run single pass")
    parser.add_argument("--dry-run", action="store_true", help="Do not persist or publish")
    parser.add_argument("--loop", action="store_true", help="Run every hour")
    args = parser.parse_args()

    if args.loop:
        interval = int(os.environ.get("POLL_INTERVAL_SECONDS", "3600"))
        while True:
            run_once(dry_run=args.dry_run)
            time.sleep(interval)
    else:
        run_once(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
