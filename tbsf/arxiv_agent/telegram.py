from __future__ import annotations

import os
from typing import Any

import httpx

from tbsf.formatter import format_table_row


def send_telegram_message(
    text: str,
    token: str | None = None,
    chat_id: str | None = None,
    timeout: float = 30.0,
) -> dict[str, Any]:
    token = token or os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = chat_id or os.environ.get("TELEGRAM_CHAT_ID", "")
    if not token or not chat_id:
        raise ValueError("TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are required")

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True,
    }
    with httpx.Client(timeout=timeout) as client:
        resp = client.post(url, json=payload)
        resp.raise_for_status()
        return resp.json()


def should_publish(eval_data: dict[str, Any], threshold: int | None = None) -> bool:
    threshold = threshold if threshold is not None else int(os.environ.get("SCORE_THRESHOLD", "65"))
    if eval_data.get("priority_category") == "OUT_OF_SCOPE":
        return False
    if eval_data.get("new_attack_discovery"):
        return True
    if eval_data.get("priority_category") not in ("PRIORITY_A", "PRIORITY_B"):
        return False
    return int(eval_data.get("score", 0)) >= threshold


def publish_evaluation(eval_data: dict[str, Any], threshold: int | None = None) -> bool:
    if not should_publish(eval_data, threshold):
        return False
    row = format_table_row(eval_data)
    send_telegram_message(row)
    return True
