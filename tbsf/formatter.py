from __future__ import annotations

from typing import Any


def format_table_row(eval_data: dict[str, Any]) -> str:
    tags = " | ".join(eval_data.get("topic_tags") or ["вне экосистемы"])
    score = eval_data["score"]
    emoji = eval_data["rating_emoji"]
    category = eval_data.get("priority_category", "")
    flag = " да" if eval_data.get("new_attack_discovery") else " нет"
    return (
        f"| {eval_data['title']} | {eval_data.get('url', '')} | {emoji} {category} {score} "
        f"| {eval_data.get('published_date', '')} | {tags} |{flag} | {eval_data['description']} |"
    )


def format_rating_line(eval_data: dict[str, Any]) -> str:
    emoji = eval_data["rating_emoji"]
    score = eval_data["score"]
    category = eval_data.get("priority_category", "")
    title = eval_data.get("title", "Без названия")
    url = eval_data.get("url", "")
    flag = "  ✦ NEW_ATTACK_DISCOVERY" if eval_data.get("new_attack_discovery") else ""
    if len(title) > 72:
        title = title[:69] + "..."
    return f"{emoji} {category} {score}  {title}  {url}{flag}"


def format_rating_list(results: list[dict[str, Any]]) -> str:
    if not results:
        return "Ссылки не найдены."
    return "\n".join(format_rating_line(r) for r in results)


def format_expansion(eval_data: dict[str, Any]) -> str:
    report = eval_data.get("report") or eval_data
    assessment = report.get("assessment", {})
    breakdown = report.get("score_breakdown", {})
    score = assessment.get("priority_score", eval_data.get("score"))
    title = (report.get("article") or {}).get("title", eval_data.get("title", ""))
    category = assessment.get("priority_category", eval_data.get("priority_category", ""))
    emoji = eval_data.get("rating_emoji", "")
    lines = [
        f"## {title}",
        "",
        f"{emoji} {category} {score}/100. Новый механизм: "
        f"{'да' if report.get('new_attack_discovery') else 'нет'}. "
        f"Статус: {report.get('analysis_status', '')}.",
        "",
        "| Показатель | Балл | Вес |",
        "|------------|------|-----|",
        f"| Новизна | {assessment.get('novelty_score', 0)}/100 | 40% |",
        f"| Применимость PoC | {assessment.get('poc_applicability_score', 0)}/100 | 35% |",
        f"| Релевантность | {assessment.get('relevance_score', 0)}/100 | 20% |",
        f"| Свежесть | {assessment.get('freshness_bonus', 0)}/5 | бонус |",
        "",
    ]
    blocks = (
        ("Релевантность", breakdown.get("relevance", {})),
        ("Новизна", breakdown.get("novelty", {})),
        ("Применимость PoC", breakdown.get("poc_applicability", {})),
    )
    for title_block, items in blocks:
        lines.append(f"### {title_block}")
        lines.append("")
        lines.append("| Критерий | Балл | Почему |")
        lines.append("|----------|------|--------|")
        for key, item in items.items():
            lines.append(f"| {key} | {item.get('score')}/{item.get('max')} | {item.get('reason', '')} |")
        lines.append("")
    decision = report.get("decision") or {}
    if decision:
        lines.append(f"Решение: {decision.get('poc_recommendation', '')}")
    for note in report.get("uncertainties") or []:
        lines.append(f"- {note}")
    return "\n".join(lines)
