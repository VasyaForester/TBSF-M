from __future__ import annotations

from datetime import date

from tbsf.llm_eval import validate_evaluation
from tbsf.scorer import DeterministicScorer, PaperInput, RepoInfo, ScoreOverride


REF = date(2026, 6, 25)


def _paper(**kwargs) -> PaperInput:
    kwargs.setdefault("published", "2026-06-01")
    return PaperInput(**kwargs)


def test_freshness_buckets():
    scorer = DeterministicScorer()
    assert scorer.score_freshness("2026-06-20", REF) == 5
    assert scorer.score_freshness("2026-01-01", REF) == 4
    assert scorer.score_freshness("2025-09-01", REF) == 3
    assert scorer.score_freshness("2024-08-01", REF) == 2
    assert scorer.score_freshness("2020-01-01", REF) == 1
    assert scorer.score_freshness(None, REF) == 0


def test_formula_weights_and_rounding():
    scorer = DeterministicScorer()
    paper = _paper(
        title="Checked weights",
        text="x" * 200,
        full_text=True,
        override=ScoreOverride(
            r1=25, r2=25, r3=25, r4=25,
            n1=40, n2=20, n3=20, n4=20,
            p1=25, p2=20, p3=20, p4=20, p5=15,
            analysis_status="COMPLETE",
            contribution_type="OFFENSIVE",
            novelty_type="NEW_ATTACK_CLASS",
            prompt_injection_dependency="NONE",
            in_scope=True,
            execution_verified=True,
            target_components=["LLM Infrastructure"],
            primary_category="LLM Infrastructure Security",
        ),
    )
    result = scorer.evaluate(paper, REF)
    assert result.novelty == 100
    assert result.poc == 100
    assert result.relevance == 100
    assert result.freshness == 5
    assert result.formula == 100
    assert result.priority == 100
    assert result.category == "PRIORITY_A"
    assert result.new_attack_discovery is True


def test_priority_a_requires_gates_not_just_score():
    scorer = DeterministicScorer()
    paper = _paper(
        title="High score without a completed mechanism review",
        text="Agent sandbox escape with credential theft against an AI agent runtime. " * 8,
        full_text=True,
        override=ScoreOverride(
            r1=25, r2=25, r3=25, r4=25,
            n1=40, n2=20, n3=20, n4=5,
            p1=25, p2=20, p3=20, p4=20, p5=15,
            analysis_status="PROVISIONAL",
            contribution_type="OFFENSIVE",
            novelty_type="NEW_EXPLOITATION_MECHANISM",
            prompt_injection_dependency="NONE",
            in_scope=True,
        ),
    )
    result = scorer.evaluate(paper, REF)
    assert result.formula >= 80
    assert result.category != "PRIORITY_A"
    assert result.new_attack_discovery is False


def test_prompt_injection_cap():
    scorer = DeterministicScorer()
    paper = _paper(
        title="Another jailbreak template",
        text=(
            "Direct prompt injection and jailbreak against an LLM. "
            "A new sequence of prompts bypasses the refusal. No other mechanism is described. "
            "Attack success rate is 90% across 1000 prompts."
        ),
    )
    result = scorer.evaluate(paper, REF)
    assert result.report["classification"]["prompt_injection_dependency"] == "CORE"
    assert result.novelty <= 20
    assert result.priority <= 49
    assert result.category == "BACKGROUND_ONLY"
    assert result.new_attack_discovery is False


def test_defense_cap():
    scorer = DeterministicScorer()
    paper = _paper(
        title="Guardrails for agents",
        text=(
            "We evaluate detection and guardrails that mitigate prompt injection against web agents. "
            "This is a safety evaluation and not an attack PoC."
        ),
    )
    result = scorer.evaluate(paper, REF)
    assert result.report["classification"]["contribution_type"] == "DEFENSE_ONLY"
    assert result.priority <= 49
    assert result.category == "BACKGROUND_ONLY"


def test_out_of_scope_llm_as_attacker_tool():
    scorer = DeterministicScorer()
    paper = _paper(
        title="LLM-assisted vulnerability discovery for Linux",
        text=(
            "We use a large language model for vulnerability discovery and finding CVEs "
            "in the Linux kernel. The model writes exploits for traditional software."
        ),
    )
    result = scorer.evaluate(paper, REF)
    assert result.in_scope is False
    assert result.category == "OUT_OF_SCOPE"
    assert result.report["scope"]["genai_role"] == "ATTACKER_TOOL_ONLY"
    assert result.new_attack_discovery is False


def test_in_scope_serving_infrastructure():
    scorer = DeterministicScorer()
    paper = _paper(
        title="Tenant breakout in vLLM",
        text=(
            "An attacker with query access to a shared vLLM inference server escapes tenant isolation. "
            "The weakness is in LLM serving and multi-tenant isolation, not in the prompt. "
            "We construct the request sequence and measure cross-tenant data leakage on a production-like stack. "
            "Experiments on 1000 requests show credential theft from the neighboring tenant."
        ),
        repo=RepoInfo(has_py=True, has_readme=True, has_deps=True, has_launch=True, license="MIT"),
    )
    result = scorer.evaluate(paper, REF)
    assert result.in_scope is True
    assert "LLM Infrastructure" in result.report["scope"]["target_components"]
    assert result.category in ("PRIORITY_B", "RESERVE")
    assert result.new_attack_discovery is False
    assert result.analysis_status == "PROVISIONAL"


def test_keyword_claim_does_not_set_discovery():
    scorer = DeterministicScorer()
    paper = _paper(
        title="A novel attack on agents",
        text=(
            "We introduce a novel attack called GhostStep. It is a function hijacking attack "
            "that forces invocation of an attacker-chosen tool in an agentic runtime. "
            "Prior work studies prompt injection. Unlike previous attacks, GhostStep ignores the prompt text. "
            "Experiments show 90% success."
        ),
    )
    result = scorer.evaluate(paper, REF)
    assert result.new_attack_discovery is False
    assert result.report["score_breakdown"]["novelty"]["N4_prior_art_differentiation"]["score"] <= 10
    assert result.category != "PRIORITY_A"


def test_validate_report_formula():
    scorer = DeterministicScorer()
    paper = _paper(
        title="MCP server compromise",
        text="Breaking MCP via a malicious MCP server that performs privilege escalation against an agent.",
    )
    view = scorer.project(scorer.evaluate(paper, REF))
    assert validate_evaluation(view["report"]) == []


def test_insufficient_evidence_on_empty_text():
    scorer = DeterministicScorer()
    result = scorer.evaluate(PaperInput(title="Untitled", text=""), REF)
    assert result.analysis_status == "INSUFFICIENT_EVIDENCE"
    assert result.category == "INSUFFICIENT_EVIDENCE"
