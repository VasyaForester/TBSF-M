from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from tbsf import ROOT

DEFAULT_CSV = ROOT / "data" / "evaluations.csv"
PROCESSED_CSV = ROOT / "data" / "processed_arxiv.csv"

CSV_FIELDS = [
    "created_at",
    "arxiv_id",
    "title",
    "url",
    "score",
    "priority_category",
    "new_attack_discovery",
    "rating_emoji",
    "published_date",
    "topic_tags",
    "description",
    "novelty_score",
    "poc_applicability_score",
    "relevance_score",
    "freshness_bonus",
    "analysis_status",
    "in_scope",
    "rubric_version",
    "report_json",
]


def _ensure_csv(path: Path, fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with path.open("w", encoding="utf-8", newline="") as f:
            csv.DictWriter(f, fieldnames=fieldnames).writeheader()


def save_evaluation_csv(payload: dict, arxiv_id: str | None = None, root: Path | None = None) -> None:
    root = root or ROOT
    path = root / "data" / "evaluations.csv"
    _ensure_csv(path, CSV_FIELDS)
    report = payload.get("report")
    row = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "arxiv_id": arxiv_id or "",
        "title": payload.get("title", ""),
        "url": payload.get("url", ""),
        "score": int(payload.get("score", 0)),
        "priority_category": payload.get("priority_category", ""),
        "new_attack_discovery": payload.get("new_attack_discovery", False),
        "rating_emoji": payload.get("rating_emoji", ""),
        "published_date": payload.get("published_date", ""),
        "topic_tags": " | ".join(payload.get("topic_tags", [])),
        "description": payload.get("description", ""),
        "novelty_score": payload.get("novelty_score", ""),
        "poc_applicability_score": payload.get("poc_applicability_score", ""),
        "relevance_score": payload.get("relevance_score", ""),
        "freshness_bonus": payload.get("freshness_bonus", ""),
        "analysis_status": payload.get("analysis_status", ""),
        "in_scope": payload.get("in_scope", ""),
        "rubric_version": payload.get("rubric_version", ""),
        "report_json": json.dumps(report, ensure_ascii=False) if report else "",
    }
    with path.open("a", encoding="utf-8", newline="") as f:
        csv.DictWriter(f, fieldnames=CSV_FIELDS).writerow(row)


def is_processed_csv(arxiv_id: str, root: Path | None = None) -> bool:
    root = root or ROOT
    path = root / "data" / "processed_arxiv.csv"
    _ensure_csv(path, ["arxiv_id", "processed_at"])
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row.get("arxiv_id") == arxiv_id:
                return True
    return False


def mark_processed_csv(arxiv_id: str, root: Path | None = None) -> None:
    root = root or ROOT
    path = root / "data" / "processed_arxiv.csv"
    _ensure_csv(path, ["arxiv_id", "processed_at"])
    with path.open("a", encoding="utf-8", newline="") as f:
        csv.DictWriter(f, fieldnames=["arxiv_id", "processed_at"]).writerow(
            {"arxiv_id": arxiv_id, "processed_at": datetime.now(timezone.utc).isoformat()}
        )
