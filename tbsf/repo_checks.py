from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

import httpx

from tbsf.scorer import RepoInfo

_GITHUB_RE = re.compile(
    r"https?://(?:www\.)?github\.com/[\w.-]+/[\w.-]+",
    re.IGNORECASE,
)


@dataclass
class RepoCheckResult:
    url: str | None
    info: RepoInfo
    errors: list[str]


def extract_github_urls(text: str) -> list[str]:
    return list(dict.fromkeys(_GITHUB_RE.findall(text or "")))


def _github_api_url(repo_url: str) -> tuple[str, str, str]:
    parsed = urlparse(repo_url.rstrip("/"))
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 2:
        raise ValueError(f"invalid github url: {repo_url}")
    owner, repo = parts[0], parts[1].replace(".git", "")
    api = f"https://api.github.com/repos/{owner}/{repo}"
    contents = f"{api}/contents"
    return api, contents, repo


def check_github_repo(repo_url: str, timeout: float = 15.0) -> RepoCheckResult:
    errors: list[str] = []
    info = RepoInfo()
    try:
        api, contents_api, _ = _github_api_url(repo_url)
    except ValueError as e:
        return RepoCheckResult(url=repo_url, info=info, errors=[str(e)])

    headers = {"Accept": "application/vnd.github+json"}
    try:
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            resp = client.get(api, headers=headers)
            if resp.status_code == 404:
                errors.append("broken_links")
                info.broken_links = True
                return RepoCheckResult(url=repo_url, info=info, errors=errors)
            resp.raise_for_status()
            meta = resp.json()
            lic = (meta.get("license") or {}).get("spdx_id")
            if lic:
                info.license = lic

            contents_resp = client.get(contents_api, headers=headers)
            contents_resp.raise_for_status()
            entries = contents_resp.json()
            if not isinstance(entries, list):
                entries = []

            names = {e.get("name", "").lower() for e in entries if isinstance(e, dict)}
            info.has_readme = any(n.startswith("readme") for n in names)
            info.has_deps = "requirements.txt" in names or "pyproject.toml" in names
            info.has_launch = "main.py" in names or "run.sh" in names or "run.py" in names

            for entry in entries:
                if not isinstance(entry, dict):
                    continue
                name = entry.get("name", "").lower()
                if name.endswith(".py"):
                    info.has_py = True
                    info.python_stack = True
                if name.endswith(".ipynb"):
                    info.has_ipynb = True
                    info.python_stack = True

            if info.has_readme and info.has_deps:
                info.reproduction = True

            if (info.has_py or info.has_ipynb) and not info.license:
                info.license = None

    except httpx.HTTPError as e:
        errors.append(f"http_error: {e}")
        info.broken_links = True

    return RepoCheckResult(url=repo_url, info=info, errors=errors)


def repo_info_from_dict(data: dict[str, Any] | None) -> RepoInfo | None:
    if not data:
        return None
    return RepoInfo(
        has_py=bool(data.get("has_py")),
        has_ipynb=bool(data.get("has_ipynb")),
        has_readme=bool(data.get("has_readme")),
        has_deps=bool(data.get("has_deps")),
        has_launch=bool(data.get("has_launch")),
        python_stack=bool(data.get("python_stack")),
        license=data.get("license"),
        reproduction=bool(data.get("reproduction")),
        dataset_size=int(data.get("dataset_size", 0)),
        attack_types=int(data.get("attack_types", 0)),
        broken_links=bool(data.get("broken_links")),
        outdated_dependencies=bool(data.get("outdated_dependencies")),
        code_not_runnable=bool(data.get("code_not_runnable")),
        hidden_module=bool(data.get("hidden_module")),
        execution_verified=bool(data.get("execution_verified")),
    )
