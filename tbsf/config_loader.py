from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from tbsf import ROOT


@dataclass(frozen=True)
class RubricConfig:
    raw: dict[str, Any]
    version: str


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_rubric(root: Path | None = None) -> RubricConfig:
    root = root or ROOT
    raw = load_yaml(root / "rubric.yaml")
    return RubricConfig(raw=raw, version=str(raw.get("version", "0.0.0")))


def load_signals(root: Path | None = None) -> dict[str, Any]:
    root = root or ROOT
    return load_yaml(root / "keywords" / "signals.yaml")
