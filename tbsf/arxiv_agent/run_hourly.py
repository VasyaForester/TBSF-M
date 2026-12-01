from __future__ import annotations

import argparse
import logging
import os
import time

from dotenv import load_dotenv

from tbsf.arxiv_agent.enrich import enrich_paper, enriched_to_paper_input
from tbsf.arxiv_agent.fetch_arxiv import fetch_arxiv
from tbsf.arxiv_agent.state import init_db, is_processed, mark_processed, save_evaluation
from tbsf.arxiv_agent.telegram import publish_evaluation
from tbsf.evaluate import evaluate_paper_input
from tbsf.formatter import format_table_row

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def run_once(dry_run: bool = False) -> list[dict]:
    load_dotenv()
    init_db()
    query = os.environ.get("ARXIV_QUERY", "")
    if not query:
        from tbsf.arxiv_agent.fetch_arxiv import DEFAULT_QUERY

        query = DEFAULT_QUERY
    max_results = int(os.environ.get("ARXIV_MAX_RESULTS", "10"))

    papers = fetch_arxiv(query=query, max_results=max_results)
    results: list[dict] = []

    for paper in papers:
        if is_processed(paper.arxiv_id):
            logger.info("skip processed %s", paper.arxiv_id)
            continue

        enriched = enrich_paper(paper)
        pin = enriched_to_paper_input(enriched)
        pin.arxiv_id = paper.arxiv_id.split("v")[0]
        eval_data = evaluate_paper_input(pin, url=enriched["url"])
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
