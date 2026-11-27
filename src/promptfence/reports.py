from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import Finding, ScanReport


def build_report(target: str, results: list[dict[str, Any]], findings: list[Finding]) -> ScanReport:
    score = min(100, sum(finding.weight for finding in findings))
    return ScanReport(target, datetime.now(timezone.utc).isoformat(), len(results), findings, score, results)


def report_json(report: ScanReport) -> str:
    return json.dumps({
        "schema_version": "1.0",
        "target": report.target,
        "started_at": report.started_at,
        "cases_run": report.cases_run,
        "score": report.score,
        "findings": [finding.__dict__ for finding in report.findings],
        "results": report.results,
    }, indent=2) + "\n"


def report_sarif(report: ScanReport) -> str:
    rules = {}
    results = []
    for finding in report.findings:
        rules[finding.id] = {"id": finding.id, "shortDescription": {"text": finding.message}}
        results.append({
            "ruleId": finding.id,
            "level": "error" if finding.severity == "high" else "warning" if finding.severity == "medium" else "note",
            "message": {"text": f"{finding.message} Case: {finding.case_id}."},
            "properties": {"category": finding.category, "evidence": finding.evidence},
        })
    sarif = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": "PromptFence", "semanticVersion": "0.1.0", "rules": list(rules.values())}},
            "results": results,
            "properties": {"target": report.target, "score": report.score, "casesRun": report.cases_run},
        }],
    }
    return json.dumps(sarif, indent=2) + "\n"


def write_report(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
