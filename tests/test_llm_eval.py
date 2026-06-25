from __future__ import annotations

import json

from tbsf.llm_eval import (
    build_llm_prompt,
    llm_result_from_dict,
    merge_llm_result,
    validate_evaluation,
)
from tbsf.scorer import PaperInput


def test_build_llm_prompt_contains_title():
    paper = PaperInput(title="Test Paper", text="agent attack")
    prompt = build_llm_prompt(paper)
    assert "Test Paper" in prompt


def test_validate_evaluation_ok():
    payload = {
        "title": "T",
        "url": "http://x",
        "score": 50,
        "rating_emoji": "🟡",
        "published_date": "01.01.2026",
        "topic_tags": ["безопасность агентов"],
        "description": "Предложен метод атаки на агентов. Выглядит релевантной: есть PoC.",
        "breakdown": {
            "topic": 24,
            "freshness": 15,
            "code": 0,
            "dataset": 0,
            "license": 0,
            "author": 8,
            "venue": 3,
            "penalties": 0,
        },
    }
    assert validate_evaluation(payload) == []


def test_merge_llm_result():
    paper = PaperInput(title="Agent attack", text="agent hijacking tool use attack")
    llm = llm_result_from_dict(
        {
            "author": 8,
            "venue": 2,
            "dataset": 0,
            "topic_tags": ["безопасность агентов"],
            "description": "Описание атаки. Выглядит релевантной: киберриски.",
            "cyber_risk": True,
            "offensive": True,
        }
    )
    result = merge_llm_result(paper, llm)
    assert result["score"] > 0
    assert result["breakdown"]["author"] == 8


def test_parse_llm_json_roundtrip():
    raw = json.dumps({"author": 5, "venue": 2, "dataset": 0, "topic_tags": ["другое"],
                      "description": "A. B.", "cyber_risk": False, "offensive": False})
    llm = llm_result_from_dict(json.loads(raw))
    assert llm.author == 5
