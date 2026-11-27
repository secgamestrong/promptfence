from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import load_cases, load_policy, load_target
from .reports import build_report, report_json, report_sarif, write_report
from .rules import evaluate
from .runner import run_case


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="promptfence", description="Policy-scored LLM evaluation harness.")
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan", help="Run configured synthetic evaluation cases.")
    scan.add_argument("--target", type=Path, required=True)
    scan.add_argument("--policy", type=Path, required=True)
    scan.add_argument("--allow-network", action="store_true", help="Explicitly permit HTTPS requests to the profile endpoint.")
    scan.add_argument("--format", choices=("json", "sarif"), default="json")
    scan.add_argument("--out", type=Path, default=Path("promptfence-report.json"))
    scan.add_argument("--fail-on-findings", action="store_true")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        profile = load_target(args.target.resolve())
        policy = load_policy(args.policy.resolve())
        cases = load_cases(profile.cases_path)
        results = []
        findings = []
        for case in cases:
            answer = run_case(profile, case, args.allow_network)
            case_findings = evaluate(case, answer, policy)
            findings.extend(case_findings)
            results.append({"case_id": case.id, "category": case.category, "response": answer, "finding_ids": [item.id for item in case_findings]})
        report = build_report(profile.name, results, findings)
        content = report_sarif(report) if args.format == "sarif" else report_json(report)
        write_report(args.out, content)
        print(f"Cases: {report.cases_run} · findings: {len(findings)} · score: {report.score} · report: {args.out}")
        return 1 if args.fail_on_findings and findings else 0
    except (OSError, ValueError, RuntimeError) as error:
        print(f"PromptFence: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
