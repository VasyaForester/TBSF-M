#!/usr/bin/env python3
"""CLI: evaluate one or more arXiv URLs."""

from __future__ import annotations

import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tbsf.evaluate import evaluate_url
from tbsf.formatter import format_rating_list, format_table_row


def main() -> int:
    urls = [a for a in sys.argv[1:] if a.strip()]
    if not urls:
        print("Usage: python evaluate_links.py <url> [url2 ...]", file=sys.stderr)
        return 1
    results = []
    for url in urls:
        try:
            results.append(evaluate_url(url))
        except Exception as e:
            print(f"! {url}: {e}", file=sys.stderr)
    if not results:
        return 1
    print(format_rating_list(results))
    print()
    for r in results:
        print(format_table_row(r))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
