# CRAI Application Tests

This directory contains offline `unittest` checks for the application's core services and integrations. The tests use temporary workspace files and fictional fixtures where state needs to be changed. They do not require an OpenRouter API request.

## Test modules

- `test_core.py` — regulatory corpus counts and relationships, deterministic search, fixture loading, workspace persistence, validation, and workspace/mapping rules.
- `test_agent_tools.py` — the ten registered agent tools, tool input boundaries, pending-only mapping proposals, reference checks, logging behavior, and agent construction without contacting the provider.
- `test_analytics_reporting.py` — deterministic readiness metrics, handling of empty workspaces, evidence-matrix output, chart generation, and PDF/DOCX report generation.
- `test_debugger.py` — end-to-end trace behavior across evidence registration, recommendation, pending mapping, persistence, analytics, and report generation; also checks safe rendering of trace content in the viewer.
- `test_ml_classifier.py` — advisory top-three family output and invalid-input handling for the saved local classifier.
- `fixtures/readiness_metrics_workspace.json` — fictional workspace used for fixed analytics expectations.

## Run

From the project root, run:

```powershell
poe test
```

This invokes `python -m unittest discover -s tests -v`. It runs the deterministic offline application tests and does not call the live LLM provider.

## Scope

These tests check implemented behavior and important service boundaries. They do not establish model generalization or the quality of evidence-to-objective recommendations. The separate curated recommender benchmark and its comparison utilities are under `model_tests/`; live provider evaluations are also separate and require provider configuration.
