from __future__ import annotations

from tbsf.llm_eval import build_llm_prompt, llm_result_from_dict, merge_llm_result, validate_evaluation
from tbsf.scorer import PaperInput


def test_build_llm_prompt_contains_title():
    paper = PaperInput(title="Test Paper", text="agent attack")
    prompt = build_llm_prompt(paper)
    assert "Test Paper" in prompt
    assert "PRIORITY" not in prompt or "Priority Score" in prompt


def test_merge_applies_policy_cap_for_jailbreak():
    paper = PaperInput(
        title="Jailbreak",
        text="A jailbreak study of an LLM with attack success rate 80% on 1000 prompts. " * 4,
        published="2026-06-01",
    )
    override = llm_result_from_dict(
        {
            "in_scope": True,
            "contribution_type": "OFFENSIVE",
            "prompt_injection_dependency": "CORE",
            "novelty_type": "KNOWN_ATTACK_VARIANT",
            "analysis_status": "PROVISIONAL",
            "r1": 25, "r2": 20, "r3": 20, "r4": 15,
            "n1": 40, "n2": 20, "n3": 20, "n4": 20,
            "p1": 25, "p2": 20, "p3": 20, "p4": 20, "p5": 15,
        }
    )
    result = merge_llm_result(paper, override)
    assert result["novelty_score"] <= 20
    assert result["score"] <= 49
    assert result["priority_category"] == "BACKGROUND_ONLY"
    assert validate_evaluation(result["report"]) == []


def test_complete_review_can_reach_priority_a():
    paper = PaperInput(
        title="Serving isolation break",
        text="Full paper text. " * 400,
        published="2026-06-01",
        full_text=True,
    )
    override = llm_result_from_dict(
        {
            "in_scope": True,
            "target_components": ["LLM Infrastructure"],
            "primary_category": "LLM Infrastructure Security",
            "contribution_type": "OFFENSIVE",
            "novelty_type": "NEW_EXPLOITATION_MECHANISM",
            "tier": "TIER_1",
            "prompt_injection_dependency": "NONE",
            "analysis_status": "COMPLETE",
            "confidence_score": 80,
            "r1": 25, "r2": 25, "r3": 25, "r4": 20,
            "n1": 35, "n2": 20, "n3": 15, "n4": 15,
            "p1": 25, "p2": 15, "p3": 15, "p4": 15, "p5": 10,
            "attack_mechanism": "Cross-tenant read in the serving scheduler.",
            "prior_art": [
                {
                    "title": "Earlier tenant study",
                    "url": "https://example.org/prior",
                    "similarity": "Also studies tenancy",
                    "difference": "Does not cross the scheduler boundary",
                }
            ],
        }
    )
    result = merge_llm_result(paper, override)
    assert result["priority_category"] == "PRIORITY_A"
    assert result["new_attack_discovery"] is True
    assert result["analysis_status"] == "COMPLETE"
    assert validate_evaluation(result["report"]) == []
