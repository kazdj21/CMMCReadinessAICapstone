# CRAI Generated Outputs

This directory collects generated debugging artifacts, local execution logs, development data, charts, and demonstration reports. These files are outputs of application runs or earlier project phases; they are not the source code, the current benchmark labels, or the trained model artifact.

## Contents

### Debugger traces

- `debugger/trace.html` — generated CRAI Visual Debugger trace.
- `trace.html` — a trace HTML file at the output root, retained from a prior run.

Run `poe trace` from the project root to generate and open the end-to-end debugger trace. Trace content reflects the scenario and run that produced it; it is not a general system specification.

### Evaluation development data

- `evaluation/development_cases.json` — development cases used by evaluation tooling. The current recommender benchmark and its reviewed labels are maintained under `model_tests/`; do not treat this file as the canonical benchmark without checking the evaluation code that consumes it.

### Logs

- `logs/agent_executions.jsonl` — local agent execution events.
- `logs/live_agent_evaluation.jsonl` — live-agent evaluation run events.
- `logs/live_agent_smoke.jsonl` — live-agent smoke-run events.

Logs are useful for troubleshooting and reviewing tool activity. They may contain user requests, final responses, tool arguments, identifiers, or other scenario text. Credential redaction is not anonymization; do not put sensitive or real assessment material in the app or its logs.

### Charts and reports

- `dashboard_family_coverage.png` — generated family-coverage chart.
- `reports/phase4_demo_matrix.csv` — demonstration output matrix.
- `reports/phase4_demo_readiness.pdf` — demonstration readiness report.
- `reports/phase4_demo_ssp_draft.docx` — demonstration draft SSP document.

The `phase4_demo_*` files are named as phase-four demonstration artifacts. Review their contents and context before reusing them; they are not automatically current Project 7 submission artifacts.

## Interpretation and handling

- Generated output can become stale as the code, workspace, model, or reference corpus changes.
- Keep canonical source data and labels in their source locations: for example, current model benchmarks in `model_tests/`, regulatory tables in `data/regulatory/`, and trained model artifacts in `models/`.
- Before sharing an output, inspect it for fictional scenario assumptions, stale results, and information that should not be disclosed.
- Re-run the relevant app, report, or evaluation workflow to produce fresh artifacts when needed.
