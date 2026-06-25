from __future__ import annotations

import os
from typing import Any

import httpx

from tbsf.llm_eval import build_llm_prompt, llm_result_from_dict, merge_llm_result, parse_llm_json
from tbsf.scorer import PaperInput


def call_llm_api(prompt: str) -> str:
    """Optional OpenAI-compatible LLM call for Author/Venue/Dataset scoring."""
    api_key = os.environ.get("LLM_API_KEY", "")
    base_url = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
    model = os.environ.get("LLM_MODEL", "gpt-4o-mini")
    if not api_key:
        raise ValueError("LLM_API_KEY is not set")

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": "Return only valid JSON."},
            {"role": "user", "content": prompt},
        ],
        "response_format": {"type": "json_object"},
    }
    with httpx.Client(timeout=60.0) as client:
        resp = client.post(f"{base_url.rstrip('/')}/chat/completions", headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
    return data["choices"][0]["message"]["content"]


def evaluate_with_llm(paper: PaperInput) -> dict[str, Any]:
    prompt = build_llm_prompt(paper)
    raw = call_llm_api(prompt)
    llm_data = parse_llm_json(raw)
    llm = llm_result_from_dict(llm_data)
    return merge_llm_result(paper, llm)
