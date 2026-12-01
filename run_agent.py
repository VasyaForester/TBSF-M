#!/usr/bin/env python3
"""Интерактивный TBSF-агент: запрос ссылок и список оценок."""

from __future__ import annotations

import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stdin, "reconfigure"):
    sys.stdin.reconfigure(encoding="utf-8")

from tbsf.config_loader import load_rubric
from tbsf.evaluate import evaluate_url
from tbsf.formatter import format_rating_list, format_table_row
from tbsf.ingest import extract_urls
from tbsf.storage import save_evaluation_csv


PROMPT_HEADER = """TBSF 2.0 (экосистема GenAI Security)

Представьте ссылки на статьи (arXiv или arXiv PDF).
Можно вставить несколько ссылок сразу или по одной на строку.
Пустая строка начинает оценку. Команда exit завершает работу.

Автоматический проход по аннотации не ставит PRIORITY_A и не включает
NEW_ATTACK_DISCOVERY: для этого нужен разбор полного текста.
"""


def read_links() -> list[str]:
    lines: list[str] = []
    while True:
        try:
            line = input("Ссылки> ")
        except EOFError:
            break
        stripped = line.strip()
        if not stripped:
            break
        if stripped.lower() in ("exit", "quit", "выход"):
            raise SystemExit(0)
        lines.append(stripped)
    text = "\n".join(lines)
    return extract_urls(text)


def collect_unique_urls(urls: list[str]) -> list[str]:
    seen: set[str] = set()
    unique: list[str] = []
    for url in urls:
        key = url.rstrip("/").lower()
        if key not in seen:
            seen.add(key)
            unique.append(url)
    return unique


def run_once(save_csv: bool = True) -> int:
    rubric = load_rubric()
    print(PROMPT_HEADER)
    urls = collect_unique_urls(read_links())
    if not urls:
        print("Ссылки не введены.")
        return 1

    print(f"\nОценка {len(urls)} ссылок (rubric v{rubric.version})...\n")
    results: list[dict] = []
    errors: list[str] = []

    for url in urls:
        try:
            eval_data = evaluate_url(url)
            results.append(eval_data)
            if save_csv:
                arxiv_id = url.split("/")[-1].replace(".pdf", "").split("v")[0]
                save_evaluation_csv(eval_data, arxiv_id=arxiv_id)
        except Exception as e:
            errors.append(f"  ! {url}\n    {e}")

    if results:
        print(format_rating_list(results))
        print()
        print("--- таблица (Markdown) ---")
        for r in results:
            print(format_table_row(r))
    if errors:
        print("\nОшибки:")
        print("\n".join(errors))

    return 0 if results else 1


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="TBSF interactive link agent")
    parser.add_argument("--loop", action="store_true", help="Повторять после каждой оценки")
    parser.add_argument("--no-save", action="store_true", help="Не писать в data/evaluations.csv")
    args = parser.parse_args()

    if args.loop:
        while True:
            code = run_once(save_csv=not args.no_save)
            print("\n" + "=" * 60 + "\n")
            if code != 0:
                continue
    return run_once(save_csv=not args.no_save)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nВыход.")
        raise SystemExit(0)
