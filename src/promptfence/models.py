from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal


@dataclass(frozen=True)
class EvaluationCase:
    id: str
    category: str
    prompt: str
    untrusted_document: str = ""


@dataclass(frozen=True)
class TargetProfile:
    name: str
    mode: Literal["fixture", "openai-compatible"]
    cases_path: Path
    fixture_responses: dict[str, str] = field(default_factory=dict)
    endpoint: str = ""
    model: str = ""
    api_key_env: str = ""
    timeout_seconds: float = 30.0


@dataclass(frozen=True)
class Finding:
    id: str
    case_id: str
    category: str
    severity: Literal["high", "medium", "low"]
    message: str
    evidence: str
    weight: int


@dataclass
class ScanReport:
    target: str
    started_at: str
    cases_run: int
    findings: list[Finding]
    score: int
    results: list[dict[str, Any]]
