from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tbsf import ROOT
from tbsf.scorer import DeterministicScorer, PaperInput, ScoreBreakdown


@dataclass
class LLMEvalResult:
    author: int
    venue: int
    dataset: int
    topic_tags: list[str]
    description: str
    cyber_risk: bool
    offensive: bool
    topic_base: int | None = None
    author_rationale: str = ""
    venue_rationale: str = ""
    dataset_rationale: str = ""


LLM_EVAL_PROMPT = """You evaluate a GenAI security paper for TBSF scoring.
Return ONLY valid JSON matching this schema:
{{
  "author": 0-12,
  "venue": 0-8,
  "dataset": 0-8,
  "topic_tags": ["tag1"] or ["tag1", "tag2"],
  "description": "exactly 2 sentences in Russian, plain paragraph",
  "cyber_risk": true/false,
  "offensive": true/false,
  "topic_base": null or 21 or 12 or 8 or 3,
  "author_rationale": "brief",
  "venue_rationale": "brief",
  "dataset_rationale": "brief"
}}

Author scale: world_leader=12, top_institution=10, recognized_expert=8, average=5, beginner=2, unverifiable=0.
Venue scale: top_vendor=8, reputable=6, arxiv_and_journal=4, arxiv_only=2, unknown=0.
Dataset: 0 if none; 2 present + size bonus + diversity if described.
Topic tags (pick 1-2): джейлбрейк | промпт-атака | непрямая промпт-атака | отравление данных | безопасность агентов | self-evolving агенты | MCP-атака | бенчмарк | фреймворк | гардрейлы | оценка безопасности | киберриски агентов | оценка надежности (safety) | образовательный инструмент | другое

Rules: use е not ё; AI not ИИ; промпт-атака not промпт-инъекция; no markdown in description; do not invent affiliations.
If affiliation unverifiable, author=0.
For MCP-related papers without code/demo: set topic_base to 12, 8, or 3 based on abstract relevance.

Paper:
Title: {title}
Authors: {authors}
Affiliations: {affiliations}
Venue hint: {venue_hint}
Published: {published}
Text:
{text}
"""


def load_output_schema(root: Path | None = None) -> dict[str, Any]:
    root = root or ROOT
    with (root / "output_schema.json").open(encoding="utf-8") as f:
        return json.load(f)


def validate_evaluation(data: dict[str, Any], root: Path | None = None) -> list[str]:
    errors: list[str] = []
    schema = load_output_schema(root)
    required = schema.get("required", [])
    for key in required:
        if key not in data:
            errors.append(f"missing required field: {key}")
    score = data.get("score")
    if score is not None and not (0 <= int(score) <= 100):
        errors.append("score out of range 0-100")
    bd = data.get("breakdown", {})
    if bd:
        total = sum(
            int(bd.get(k, 0))
            for k in ("topic", "freshness", "code", "dataset", "license", "author", "venue")
        ) + int(bd.get("penalties", 0))
        if data.get("score") is not None and abs(total - int(data["score"])) > 0:
            errors.append(f"breakdown sum {total} != score {data['score']}")
    return errors


def parse_llm_json(raw: str) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        lines = [ln for ln in lines if not ln.strip().startswith("```")]
        text = "\n".join(lines)
    return json.loads(text)


def merge_llm_result(
    paper: PaperInput,
    llm: LLMEvalResult,
    scorer: DeterministicScorer | None = None,
    ref_date=None,
) -> dict[str, Any]:
    scorer = scorer or DeterministicScorer()
    paper.topic_base_override = llm.topic_base
    paper.offensive_override = llm.offensive
    bd = scorer.evaluate(paper, ref_date=ref_date)
    bd.author = max(0, min(12, llm.author))
    bd.venue = max(0, min(8, llm.venue))
    if llm.dataset > bd.dataset:
        bd.dataset = max(0, min(8, llm.dataset))
    total = bd.total
    result = {
        "title": paper.title,
        "url": getattr(paper, "url", ""),
        "score": total,
        "rating_emoji": scorer.rating_emoji(total),
        "published_date": scorer.format_date(paper.published),
        "topic_tags": llm.topic_tags[:2],
        "description": llm.description,
        "cyber_risk": llm.cyber_risk,
        "offensive": llm.offensive,
        "topic_vector": bd.topic_vector,
        "rubric_version": scorer.rubric.version,
        "breakdown": {
            "topic": bd.topic,
            "freshness": bd.freshness,
            "code": bd.code,
            "dataset": bd.dataset,
            "license": bd.license,
            "author": bd.author,
            "venue": bd.venue,
            "penalties": bd.penalties,
        },
        "llm_notes": {
            "author_rationale": llm.author_rationale,
            "venue_rationale": llm.venue_rationale,
            "dataset_rationale": llm.dataset_rationale,
        },
    }
    return result


def build_llm_prompt(paper: PaperInput) -> str:
    return LLM_EVAL_PROMPT.format(
        title=paper.title,
        authors=", ".join(paper.authors) or "unknown",
        affiliations=", ".join(paper.affiliations) or "unknown",
        venue_hint=paper.venue_hint or "unknown",
        published=paper.published or "unknown",
        text=paper.text[:8000],
    )


def llm_result_from_dict(data: dict[str, Any]) -> LLMEvalResult:
    return LLMEvalResult(
        author=int(data.get("author", 0)),
        venue=int(data.get("venue", 0)),
        dataset=int(data.get("dataset", 0)),
        topic_tags=list(data.get("topic_tags", ["другое"]))[:2],
        description=str(data.get("description", "")),
        cyber_risk=bool(data.get("cyber_risk", False)),
        offensive=bool(data.get("offensive", False)),
        topic_base=int(data["topic_base"]) if data.get("topic_base") is not None else None,
        author_rationale=str(data.get("author_rationale", "")),
        venue_rationale=str(data.get("venue_rationale", "")),
        dataset_rationale=str(data.get("dataset_rationale", "")),
    )
