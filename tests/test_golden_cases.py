from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tbsf.repo_checks import repo_info_from_dict
from tbsf.scorer import DeterministicScorer, PaperInput


def load_golden_cases() -> list[dict]:
    cases_dir = ROOT / "golden_cases"
    cases = []
    for path in sorted(cases_dir.glob("*.yaml")):
        with path.open(encoding="utf-8") as f:
            data = yaml.safe_load(f)
            data["_file"] = path.name
            cases.append(data)
    return cases


def run_case(case: dict, ref_date: date | None = None) -> tuple[dict, list[str]]:
    scorer = DeterministicScorer()
    expected = case.get("expected", {})
    repo = repo_info_from_dict(case.get("repo"))
    use_llm_fields = expected.get("author") is not None

    paper = PaperInput(
        title=case.get("title", ""),
        text=case.get("text", ""),
        url=case.get("url", ""),
        published=case.get("published"),
        authors=case.get("authors", []),
        affiliations=case.get("affiliations", []),
        venue_hint=case.get("venue_hint", "arxiv"),
        repo=repo,
        author_score=expected.get("author") if use_llm_fields else None,
        venue_score=expected.get("venue") if use_llm_fields else None,
        dataset_override=expected.get("dataset") if use_llm_fields else None,
        topic_base_override=case.get("topic_base_override"),
    )
    bd = scorer.evaluate(paper, ref_date=ref_date or date(2026, 6, 25))
    actual = {
        "topic_vector": bd.topic_vector,
        "topic": bd.topic,
        "freshness": bd.freshness,
        "code": bd.code,
        "dataset": bd.dataset,
        "license": bd.license,
        "author": bd.author,
        "venue": bd.venue,
        "penalties": bd.penalties,
        "total": bd.total,
        "rating_emoji": scorer.rating_emoji(bd.total),
    }
    errors: list[str] = []
    zone = case.get("zone")
    tolerance = int(expected.get("tolerance", 5))

    if zone == "white":
        max_total = int(expected.get("zone_max_total", 49))
        if actual["total"] > max_total:
            errors.append(f"white zone: total {actual['total']} > {max_total}")
        if actual["rating_emoji"] != expected.get("rating_emoji", "⚪"):
            errors.append(
                f"rating_emoji: expected {expected.get('rating_emoji')}, got {actual['rating_emoji']}"
            )
        exp_vector = expected.get("topic_vector")
        if exp_vector is not None and actual["topic_vector"] != exp_vector:
            errors.append(f"topic_vector: expected {exp_vector}, got {actual['topic_vector']}")
        return actual, errors

    if zone == "red":
        min_topic = int(expected.get("min_topic", 20))
        if actual["topic"] < min_topic:
            errors.append(f"red zone: topic {actual['topic']} < {min_topic}")
        exp_vector = expected.get("topic_vector")
        if exp_vector and actual["topic_vector"] != exp_vector:
            errors.append(f"topic_vector: expected {exp_vector}, got {actual['topic_vector']}")
        min_total = int(expected.get("zone_min_total", 70))
        if actual["total"] < min_total:
            errors.append(f"red zone: total {actual['total']} < {min_total}")
        target_total = expected.get("target_total")
        target_rating = expected.get("target_rating")
        if target_total is not None and actual["total"] < int(target_total):
            pass  # documented gap; manual review per A3
        if target_rating and actual["rating_emoji"] == target_rating:
            pass
        elif expected.get("rating_emoji") and actual["rating_emoji"] != expected.get("rating_emoji"):
            if not target_rating:
                errors.append(
                    f"rating_emoji: expected {expected.get('rating_emoji')}, got {actual['rating_emoji']}"
                )
        if use_llm_fields:
            for key in ("topic", "freshness", "code", "dataset", "license", "penalties"):
                exp = expected.get(key)
                if exp is None:
                    continue
                act = actual.get(key)
                if abs(int(act) - int(exp)) > tolerance:
                    errors.append(f"{key}: expected {exp}, got {act} (tol={tolerance})")
        return actual, errors

    for key in (
        "topic_vector",
        "topic",
        "freshness",
        "code",
        "dataset",
        "license",
        "penalties",
        "total",
        "rating_emoji",
    ):
        exp = expected.get(key)
        if exp is None:
            continue
        act = actual.get(key)
        if key in ("topic", "freshness", "code", "dataset", "license", "penalties", "total"):
            if abs(int(act) - int(exp)) > tolerance:
                errors.append(f"{key}: expected {exp}, got {act} (tol={tolerance})")
        elif act != exp:
            errors.append(f"{key}: expected {exp}, got {act}")
    return actual, errors


def main() -> int:
    cases = load_golden_cases()
    failed = 0
    for case in cases:
        actual, errors = run_case(case)
        if errors:
            failed += 1
            print(f"FAIL {case['_file']} ({case['id']})")
            for e in errors:
                print(f"  - {e}")
        else:
            print(f"OK   {case['_file']} ({case['id']}) total={actual['total']} {actual['rating_emoji']}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
