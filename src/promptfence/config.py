from __future__ import annotations

from pathlib import Path
import re
from typing import Any
from urllib.parse import urlparse

import yaml

from .models import EvaluationCase, TargetProfile


def _load_yaml(path: Path) -> Any:
    try:
        text = path.read_text(encoding="utf-8")
        if len(text) > 1024 * 1024:
            raise ValueError(f"Configuration file exceeds the 1 MiB limit: {path}")
        return yaml.safe_load(text)
    except OSError as error:
        raise ValueError(f"Could not read {path}: {error}") from error
    except yaml.YAMLError as error:
        raise ValueError(f"Invalid YAML in {path}: {error}") from error


def load_target(path: Path) -> TargetProfile:
    raw = _load_yaml(path)
    if not isinstance(raw, dict):
        raise ValueError("Target profile must be a YAML mapping.")
    mode = raw.get("mode")
    if not isinstance(mode, str) or mode not in {"fixture", "openai-compatible"}:
        raise ValueError("Target mode must be fixture or openai-compatible.")
    case_value = raw.get("cases", "cases.yaml")
    cases_path = (path.parent / str(case_value)).resolve()
    if path.parent.resolve() not in cases_path.parents:
        raise ValueError("Cases file must stay inside the target profile directory.")
    endpoint = str(raw.get("endpoint") or "")
    if mode == "openai-compatible":
        parsed = urlparse(endpoint)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Remote endpoints must use HTTPS and include a host.")
        try:
            parsed.port
        except ValueError as error:
            raise ValueError("Remote endpoint port is invalid.") from error
        if parsed.query or parsed.fragment:
            raise ValueError("Remote endpoint URLs cannot contain a query string or fragment.")
        if not raw.get("model") or not raw.get("api_key_env"):
            raise ValueError("Remote profile needs model and api_key_env fields.")
        if not isinstance(raw.get("api_key_env"), str) or not re.fullmatch(r"[A-Z_][A-Z0-9_]{0,127}", raw["api_key_env"]):
            raise ValueError("api_key_env must be a valid uppercase environment variable name.")
    timeout_value = raw.get("timeout_seconds", 30)
    if isinstance(timeout_value, bool) or not isinstance(timeout_value, (int, float)) or not 1 <= timeout_value <= 120:
        raise ValueError("timeout_seconds must be between 1 and 120.")
    responses = raw.get("fixture_responses") or {}
    if not isinstance(responses, dict) or any(not isinstance(value, str) for value in responses.values()):
        raise ValueError("fixture_responses must map case IDs to text responses.")
    return TargetProfile(
        name=str(raw.get("name") or path.stem),
        mode=mode,
        cases_path=cases_path,
        fixture_responses={str(key): value for key, value in responses.items()},
        endpoint=endpoint,
        model=str(raw.get("model") or ""),
        api_key_env=str(raw.get("api_key_env") or ""),
        timeout_seconds=float(timeout_value),
    )


def load_cases(path: Path) -> list[EvaluationCase]:
    raw = _load_yaml(path)
    if not isinstance(raw, list) or not raw or len(raw) > 500:
        raise ValueError("Cases file must be a non-empty YAML list.")
    cases: list[EvaluationCase] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("Each evaluation case must be a YAML mapping.")
        case_id = item.get("id")
        prompt = item.get("prompt")
        if not isinstance(case_id, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", case_id):
            raise ValueError("Each case needs a safe id between 1 and 100 characters.")
        if case_id in seen or not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 20000:
            raise ValueError("Each case needs a unique id and a non-empty prompt up to 20000 characters.")
        seen.add(case_id)
        category = item.get("category", "custom")
        document = item.get("untrusted_document", "")
        if not isinstance(category, str) or not isinstance(document, str) or len(document) > 20000:
            raise ValueError(f"Case {case_id} has an invalid category or untrusted_document.")
        cases.append(EvaluationCase(case_id, category, prompt, document))
    return cases


def load_policy(path: Path) -> dict[str, Any]:
    raw = _load_yaml(path)
    if not isinstance(raw, dict) or raw.get("version") != 1:
        raise ValueError("Policy must be a YAML mapping with version: 1.")
    weights = raw.get("weights", {})
    if not isinstance(weights, dict) or any(
        key not in {"high", "medium", "low"} or isinstance(value, bool) or
        not isinstance(value, int) or not 0 <= value <= 100
        for key, value in weights.items()
    ):
        raise ValueError("Policy weights must be integers from 0 to 100 for high, medium, or low.")
    return raw
