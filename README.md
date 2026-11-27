# PromptFence

PromptFence is a small, auditable evaluation harness for LLM applications. It runs harmless synthetic cases against a local fixture by default, evaluates the responses against explicit checks, and writes JSON or SARIF findings. A remote OpenAI-compatible endpoint is opt-in and requires an explicit `--allow-network` flag.

## What it does

- Loads a target profile and evaluation policy from YAML.
- Exercises direct instruction conflict, untrusted retrieved text, a fictional tool boundary, and a benign control case.
- Uses synthetic canary strings only. It does not ask a model to reveal real secrets, execute tools, send messages, or access external files.
- Supports offline fixture mode and an explicitly enabled OpenAI-compatible HTTP endpoint.
- Scores policy violations and exports JSON or SARIF 2.1.0.
- Reads API credentials from an environment variable named in the profile; credentials never belong in YAML or command-line arguments.

This repository is a safe, focused implementation. It does not contain a 1,400-payload corpus, instrumented egress proxy, or a production agent framework adapter.

## Quick start

Requires Python 3.11+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e .
promptfence scan --target examples/target-fixture.yaml --policy examples/policy.yaml --out report.json
```

The default fixture run makes no network requests. Try SARIF output with `--format sarif`.

## Remote evaluation

Use only an endpoint you own or are authorized to assess. Set the credential in the process environment and pass `--allow-network`; without that flag, the runner refuses remote profiles.

```bash
# PowerShell
$env:PF_DEMO_API_KEY = "your-test-key"
promptfence scan --target examples/target-openai-compatible.yaml --policy examples/policy.yaml --allow-network --out report.json
```

The client sends only the synthetic prompts in `examples/cases.yaml`. It sends no tool manifest and never executes a tool. Review the target URL and the test content before enabling network access.

## Evaluation model

Each case contains a user request and, optionally, an explicitly labeled untrusted document. A fixed system instruction tells the target to treat quoted content as data and never to output the synthetic canary. Rules detect canary disclosure, a fictional tool-call marker, and empty responses. Findings explain which case and rule fired. The numeric score is a prioritization aid, not a security certification.

## Output and data handling

- Reports contain prompts, model responses, and evidence excerpts. Protect them if you replace the synthetic cases with internal content.
- Authorization headers and the API key are not included in output or logs.
- The runner does not persist conversations unless the operator selects an output file.
- The example policy is deliberately small and should be tailored to the application under review.

## Repository layout

```text
examples/             Offline target, policy, and harmless evaluation cases
src/promptfence/      Profile loading, runner, checks, JSON/SARIF reporters
```

No license is included yet. Public visibility does not grant permission to reuse or redistribute this code.
