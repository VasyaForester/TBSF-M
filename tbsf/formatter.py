from __future__ import annotations

from typing import Any


def format_table_row(eval_data: dict[str, Any]) -> str:
    tags = " | ".join(eval_data.get("topic_tags", ["другое"]))
    score = eval_data["score"]
    emoji = eval_data["rating_emoji"]
    return (
        f"| {eval_data['title']} | {eval_data.get('url', '')} | {emoji} {score}% "
        f"| {eval_data.get('published_date', '')} | {tags} | {eval_data['description']} |"
    )


def format_expansion(eval_data: dict[str, Any]) -> str:
    bd = eval_data.get("breakdown", {})
    score = eval_data["score"]
    title = eval_data["title"]
    emoji = eval_data["rating_emoji"]
    lines = [
        f"## Расшифровка оценки: {title} ({score}%)",
        "",
        "| Компонент | Балл | Обоснование |",
        "|-----------|------|-------------|",
        f"| **Topic Relevance** | {bd.get('topic', 0)}/35 | vector={eval_data.get('topic_vector')} |",
        f"| **Freshness** | {bd.get('freshness', 0)}/15 | |",
        f"| **Code Repository** | {bd.get('code', 0)}/18 | |",
        f"| **Dataset** | {bd.get('dataset', 0)}/8 | |",
        f"| **License** | {bd.get('license', 0)}/4 | |",
        f"| **Author Authority** | {bd.get('author', 0)}/12 | |",
        f"| **Venue Rating** | {bd.get('venue', 0)}/8 | |",
        f"| **Штрафы** | {bd.get('penalties', 0)} | |",
        f"| **ИТОГО** | **{score}/100** | {emoji} |",
    ]
    return "\n".join(lines)
