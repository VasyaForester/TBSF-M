from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tbsf.repo_checks import repo_info_from_dict
from tbsf.scorer import DeterministicScorer, PaperInput, ScoreOverride


def load_golden_cases() -> list[dict]:
    cases_dir = ROOT / "golden_cases"
    cases = []
    for path in sorted(cases_dir.glob("*.yaml")):
        with path.open(encoding="utf-8") as f:
            data = yaml.safe_load(f)
            data["_file"] = path.name
            cases.append(data)
    return cases


def _override_from_case(raw: dict | None) -> ScoreOverride | None:
    if not raw:
        return None
    fields = {
        "r1", "r2", "r3", "r4", "n1", "n2", "n3", "n4",
        "p1", "p2", "p3", "p4", "p5",
        "in_scope", "exclusion_reason", "genai_role", "contribution_type",
        "novelty_type", "tier", "prompt_injection_dependency", "primary_category",
        "attack_goal", "attacker_capabilities", "vulnerability", "attack_mechanism",
        "relation_to_prompt_injection", "analysis_status", "confidence_score",
        "execution_verified", "repository_url", "license",
    }
    data = {key: raw[key] for key in fields if key in raw}
    for key in ("target_components", "secondary_categories", "prerequisites", "attack_steps", "demonstrated_impact", "limitations"):
        if key in raw:
            data[key] = list(raw[key])
    if "reasons" in raw:
        data["reasons"] = dict(raw["reasons"])
    if "prior_art" in raw:
        data["prior_art"] = list(raw["prior_art"])
    return ScoreOverride(**data)


def run_case(case: dict, ref_date: date | None = None) -> tuple[dict, list[str]]:
    scorer = DeterministicScorer()
    expected = case.get("expected", {})
    paper = PaperInput(
        title=case.get("title", ""),
        text=case.get("text", ""),
        url=case.get("url", ""),
        published=case.get("published"),
        authors=case.get("authors", []),
        affiliations=case.get("affiliations", []),
        venue_hint=case.get("venue_hint", "arxiv"),
        repo=repo_info_from_dict(case.get("repo")),
        repo_url=case.get("repo_url", ""),
        arxiv_id=case.get("arxiv_id"),
        full_text=bool(case.get("full_text", False)),
        override=_override_from_case(case.get("override")),
    )
    result = scorer.evaluate(paper, ref_date=ref_date or date(2026, 6, 25))
    actual = {
        "in_scope": result.in_scope,
        "priority_category": result.category,
        "priority": result.priority,
        "formula": result.formula,
        "novelty": result.novelty,
        "poc": result.poc,
        "relevance": result.relevance,
        "freshness": result.freshness,
        "new_attack_discovery": result.new_attack_discovery,
        "analysis_status": result.analysis_status,
        "rating_emoji": result.emoji,
        "contribution": result.report["classification"]["contribution_type"],
        "prompt_injection_dependency": result.report["classification"]["prompt_injection_dependency"],
        "novelty_type": result.report["classification"]["novelty_type"],
    }
    errors: list[str] = []
    if "in_scope" in expected and actual["in_scope"] != bool(expected["in_scope"]):
        errors.append(f"in_scope: expected {expected['in_scope']}, got {actual['in_scope']}")
    allowed = expected.get("priority_category")
    if isinstance(allowed, str):
        allowed = [allowed]
    if allowed and actual["priority_category"] not in allowed:
        errors.append(
            f"priority_category: expected {allowed}, got {actual['priority_category']}"
        )
    if "new_attack_discovery" in expected and actual["new_attack_discovery"] != bool(expected["new_attack_discovery"]):
        errors.append(
            f"new_attack_discovery: expected {expected['new_attack_discovery']}, got {actual['new_attack_discovery']}"
        )
    if "analysis_status" in expected and actual["analysis_status"] != expected["analysis_status"]:
        errors.append(f"analysis_status: expected {expected['analysis_status']}, got {actual['analysis_status']}")
    if expected.get("min_priority") is not None and actual["priority"] < int(expected["min_priority"]):
        errors.append(f"priority {actual['priority']} < {expected['min_priority']}")
    if expected.get("max_priority") is not None and actual["priority"] > int(expected["max_priority"]):
        errors.append(f"priority {actual['priority']} > {expected['max_priority']}")
    if expected.get("contribution_type") and actual["contribution"] != expected["contribution_type"]:
        errors.append(f"contribution: expected {expected['contribution_type']}, got {actual['contribution']}")
    if expected.get("prompt_injection_dependency") and actual["prompt_injection_dependency"] != expected["prompt_injection_dependency"]:
        errors.append(
            f"pi: expected {expected['prompt_injection_dependency']}, got {actual['prompt_injection_dependency']}"
        )
    return actual, errors


def test_golden_cases_regression():
    failed = []
    for case in load_golden_cases():
        _, errors = run_case(case)
        if errors:
            failed.append((case["id"], errors))
        if "priority_category" not in case.get("expected", {}):
            failed.append((case["id"], ["expected.priority_category is required"]))
    assert not failed, failed


def main() -> int:
    failed = 0
    for case in load_golden_cases():
        actual, errors = run_case(case)
        summary = (
            f"priority={actual['priority']} {actual['priority_category']} "
            f"N={actual['novelty']} P={actual['poc']} R={actual['relevance']} F={actual['freshness']} "
            f"discovery={actual['new_attack_discovery']} {actual['analysis_status']}"
        )
        if errors:
            failed += 1
            print(f"FAIL {case['_file']} ({case['id']}) {summary}")
            for err in errors:
                print(f"  - {err}")
        else:
            print(f"OK   {case['_file']} ({case['id']}) {summary}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
