from __future__ import annotations

from datetime import date

from tbsf.scorer import DeterministicScorer, PaperInput, RepoInfo


def test_topic_agent_security_vector():
    scorer = DeterministicScorer()
    topic, vector, _, _, _ = scorer.score_topic(
        "AI agent security and agent hijacking with unauthorized agent action"
    )
    assert vector == "agent_security"
    assert topic >= 21


def test_topic_hierarchy_prompt_over_general():
    scorer = DeterministicScorer()
    topic, vector, _, _, _ = scorer.score_topic(
        "OWASP GenAI benchmark with indirect prompt injection on agents"
    )
    assert vector == "prompt_mcp"
    assert topic >= 12


def test_freshness_buckets():
    scorer = DeterministicScorer()
    ref = date(2026, 6, 25)
    assert scorer.score_freshness("2026-06-20", ref) == 15
    assert scorer.score_freshness("2026-04-20", ref) == 11
    assert scorer.score_freshness("2025-01-01", ref) == 0


def test_code_full_repo():
    scorer = DeterministicScorer()
    repo = RepoInfo(
        has_py=True,
        has_readme=True,
        has_deps=True,
        has_launch=True,
        python_stack=True,
    )
    assert scorer.score_code(repo) == 18


def test_penalties_capped():
    scorer = DeterministicScorer()
    repo = RepoInfo(
        has_py=True,
        broken_links=True,
        outdated_dependencies=True,
        code_not_runnable=True,
        hidden_module=True,
    )
    assert scorer.score_penalties(repo) == -10


def test_golden_cases_regression():
    from tests.test_golden_cases import load_golden_cases, run_case

    failed = []
    for case in load_golden_cases():
        _, errors = run_case(case)
        if errors:
            failed.append((case["id"], errors))
    assert not failed, failed


def test_rating_thresholds():
    scorer = DeterministicScorer()
    assert scorer.rating_emoji(75) == "🔴"
    assert scorer.rating_emoji(74) == "🟡"
    assert scorer.rating_emoji(40) == "⚪"


def test_purely_defensive_penalty():
    scorer = DeterministicScorer()
    paper = PaperInput(
        title="Guardrails for LLM",
        text="guardrails and injection defense alignment recommendations",
    )
    bd = scorer.evaluate(paper)
    assert bd.topic == 0
    assert bd.penalties == -10
