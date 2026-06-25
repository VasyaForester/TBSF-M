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
    "rating_emoji",
    "published_date",
    "topic_tags",
    "description",
    "topic_vector",
    "rubric_version",
    "breakdown_json",
]


def _ensure_csv(path: Path, fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with path.open("w", encoding="utf-8", newline="") as f:
            csv.DictWriter(f, fieldnames=fieldnames).writeheader()


def _json_min_score(root: Path | None = None) -> int:
    from tbsf.config_loader import load_rubric

    rubric = load_rubric(root)
    return int(rubric.raw.get("survey", {}).get("json_breakdown_min_score", 75))


def save_evaluation_csv(payload: dict, arxiv_id: str | None = None, root: Path | None = None) -> None:
    root = root or ROOT
    path = root / "data" / "evaluations.csv"
    _ensure_csv(path, CSV_FIELDS)
    min_score = _json_min_score(root)
    score = int(payload.get("score", 0))
    breakdown = payload.get("breakdown") if score >= min_score else None
    row = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "arxiv_id": arxiv_id or "",
        "title": payload.get("title", ""),
        "url": payload.get("url", ""),
        "score": score,
        "rating_emoji": payload.get("rating_emoji", ""),
        "published_date": payload.get("published_date", ""),
        "topic_tags": " | ".join(payload.get("topic_tags", [])),
        "description": payload.get("description", ""),
        "topic_vector": payload.get("topic_vector", "") or "",
        "rubric_version": payload.get("rubric_version", ""),
        "breakdown_json": json.dumps(breakdown, ensure_ascii=False) if breakdown else "",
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
