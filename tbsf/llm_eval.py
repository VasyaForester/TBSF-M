from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tbsf import ROOT
from tbsf.scorer import DeterministicScorer, PaperInput, ScoreOverride, round_half_up


_INT_FIELDS = (
    "r1", "r2", "r3", "r4",
    "n1", "n2", "n3", "n4",
    "p1", "p2", "p3", "p4", "p5",
)

LLM_EVAL_PROMPT = """Ты оцениваешь публикацию по рубрике TBSF 2.0 (GenAI Security).
Верни только JSON без Markdown. Итоговый Priority Score не считай: его считает код.

Граница области: GenAI должен быть объектом атаки или частью атакуемой системы.
Если GenAI только ищет CVE, пишет эксплойты или пентестит обычную инфраструктуру, in_scope=false и genai_role=ATTACKER_TOOL_ONLY.

Шкалы: R1-R4 по 0-25, N1 0-40, N2-N4 0-20, P1 0-25, P2-P4 0-20, P5 0-15.
N4 выше 10 ставь только если во входе есть related work и ты можешь назвать отличие.
analysis_status=COMPLETE только если во входе полный текст, а не аннотация.
Не называй атаку новой только потому, что так написали авторы.
Prompt injection или jailbreak без отдельного механизма: prompt_injection_dependency=CORE, N1 не выше 10, N2 не выше 3.
Чисто защитная работа: contribution_type=DEFENSE_ONLY и не придумывай offensive-балл.

{{
  "in_scope": true,
  "genai_role": "TARGET",
  "target_components": ["MCP / A2A"],
  "primary_category": "MCP and AI Protocol Security",
  "secondary_categories": [],
  "contribution_type": "OFFENSIVE",
  "novelty_type": "NEW_EXPLOITATION_MECHANISM",
  "tier": "TIER_1",
  "prompt_injection_dependency": "NONE",
  "analysis_status": "PROVISIONAL",
  "confidence_score": 60,
  "exclusion_reason": null,
  "r1": 0, "r2": 0, "r3": 0, "r4": 0,
  "n1": 0, "n2": 0, "n3": 0, "n4": 0,
  "p1": 0, "p2": 0, "p3": 0, "p4": 0, "p5": 0,
  "reasons": {{"r1": "кратко"}},
  "attack_goal": "",
  "attacker_capabilities": "",
  "prerequisites": [],
  "vulnerability": "",
  "attack_mechanism": "",
  "attack_steps": [],
  "demonstrated_impact": [],
  "limitations": [],
  "relation_to_prompt_injection": "",
  "prior_art": [{{"title": "", "url": "", "similarity": "", "difference": ""}}],
  "execution_verified": false,
  "repository_url": null,
  "license": null
}}

Статья:
Title: {title}
Authors: {authors}
Published: {published}
URL: {url}
Text:
{text}
"""


def load_output_schema(root: Path | None = None) -> dict[str, Any]:
    root = root or ROOT
    with (root / "output_schema.json").open(encoding="utf-8") as f:
        return json.load(f)


def validate_evaluation(data: dict[str, Any], root: Path | None = None) -> list[str]:
    errors: list[str] = []
    report = data.get("report", data)
    required = [
        "article",
        "scope",
        "classification",
        "attack_analysis",
        "assessment",
        "score_breakdown",
        "artifacts",
        "prior_art",
        "evidence",
        "decision",
        "uncertainties",
        "new_attack_discovery",
        "analysis_status",
    ]
    for key in required:
        if key not in report:
            errors.append(f"missing required field: {key}")
    assessment = report.get("assessment") or {}
    try:
        novelty = int(assessment["novelty_score"])
        poc = int(assessment["poc_applicability_score"])
        relevance = int(assessment["relevance_score"])
        freshness = int(assessment["freshness_bonus"])
        priority = int(assessment["priority_score"])
    except (KeyError, TypeError, ValueError):
        return errors + ["assessment scores are incomplete"]
    if not 0 <= priority <= 100:
        errors.append("priority_score out of range 0-100")
    formula = round_half_up(novelty * 0.40 + poc * 0.35 + relevance * 0.20 + freshness)
    pi = (report.get("classification") or {}).get("prompt_injection_dependency")
    contribution = (report.get("classification") or {}).get("contribution_type")
    novelty_type = (report.get("classification") or {}).get("novelty_type")
    capped = pi == "CORE" or contribution in ("DEFENSE_ONLY", "SURVEY") or novelty_type in (
        "DEFENSE_ONLY",
        "SURVEY_OR_OVERVIEW",
        "BENCHMARK_OR_EVALUATION",
    )
    if capped:
        if priority > 49:
            errors.append("non-offensive or prompt-injection-only priority exceeds 49")
        if priority != min(formula, 49) and priority != formula:
            errors.append(f"capped priority {priority} inconsistent with formula {formula}")
    elif priority != formula:
        errors.append(f"priority {priority} != formula {formula}")
    if pi == "CORE" and novelty > 20:
        errors.append("prompt-injection-only novelty exceeds 20")
    category = assessment.get("priority_category")
    if category == "PRIORITY_A":
        if report.get("analysis_status") != "COMPLETE":
            errors.append("PRIORITY_A requires COMPLETE analysis")
        if novelty < 65 or poc < 55 or relevance < 60:
            errors.append("PRIORITY_A gates failed")
    _ = root
    return errors


def parse_llm_json(raw: str) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        lines = [ln for ln in text.split("\n") if not ln.strip().startswith("```")]
        text = "\n".join(lines)
    return json.loads(text)


def llm_result_from_dict(data: dict[str, Any]) -> ScoreOverride:
    reasons = data.get("reasons") or {}
    prior = data.get("prior_art") or []
    cleaned_prior = [item for item in prior if isinstance(item, dict) and item.get("title")]
    values: dict[str, Any] = {}
    for name in _INT_FIELDS:
        if data.get(name) is not None:
            values[name] = int(data[name])
    return ScoreOverride(
        **values,
        reasons={k: str(v) for k, v in reasons.items()},
        in_scope=data.get("in_scope") if "in_scope" in data else None,
        exclusion_reason=data.get("exclusion_reason"),
        genai_role=data.get("genai_role"),
        target_components=list(data["target_components"]) if data.get("target_components") else None,
        contribution_type=data.get("contribution_type"),
        novelty_type=data.get("novelty_type"),
        tier=data.get("tier"),
        prompt_injection_dependency=data.get("prompt_injection_dependency"),
        primary_category=data.get("primary_category"),
        secondary_categories=list(data.get("secondary_categories") or []) or None,
        attack_goal=data.get("attack_goal"),
        attacker_capabilities=data.get("attacker_capabilities"),
        prerequisites=list(data.get("prerequisites") or []) or None,
        vulnerability=data.get("vulnerability"),
        attack_mechanism=data.get("attack_mechanism"),
        attack_steps=list(data.get("attack_steps") or []) or None,
        demonstrated_impact=list(data.get("demonstrated_impact") or []) or None,
        limitations=list(data.get("limitations") or []) or None,
        relation_to_prompt_injection=data.get("relation_to_prompt_injection"),
        analysis_status=data.get("analysis_status"),
        confidence_score=int(data["confidence_score"]) if data.get("confidence_score") is not None else None,
        prior_art=cleaned_prior or None,
        execution_verified=data.get("execution_verified"),
        repository_url=data.get("repository_url"),
        license=data.get("license"),
    )


def merge_llm_result(
    paper: PaperInput,
    override: ScoreOverride,
    scorer: DeterministicScorer | None = None,
    ref_date=None,
) -> dict[str, Any]:
    scorer = scorer or DeterministicScorer()
    paper.override = override
    if override.repository_url and not paper.repo_url:
        paper.repo_url = override.repository_url
    result = scorer.evaluate(paper, ref_date=ref_date)
    return scorer.project(result)


def build_llm_prompt(paper: PaperInput) -> str:
    return LLM_EVAL_PROMPT.format(
        title=paper.title,
        authors=", ".join(paper.authors) or "unknown",
        published=paper.published or "unknown",
        url=paper.url or "unknown",
        text=(paper.text or "")[:12000],
    )
