from __future__ import annotations

from tbsf.storage import (
    is_processed_csv,
    mark_processed_csv,
    save_evaluation_csv,
)

__all__ = [
    "init_db",
    "save_evaluation",
    "is_processed",
    "mark_processed",
    "get_last_run",
]


def init_db() -> None:
    return None


def save_evaluation(payload: dict, arxiv_id: str | None = None, **_) -> None:
    save_evaluation_csv(payload, arxiv_id=arxiv_id)


def is_processed(arxiv_id: str, **_) -> bool:
    return is_processed_csv(arxiv_id)


def mark_processed(arxiv_id: str, **_) -> None:
    mark_processed_csv(arxiv_id)


def get_last_run(**_) -> str | None:
    return None
