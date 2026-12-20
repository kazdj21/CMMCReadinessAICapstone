# CMMC Readiness AI

CRAI is a local academic prototype for organizing fictional CMMC Level 2 readiness evidence. It provides advisory security-family recommendations, regulatory lookup, human-reviewed evidence mappings, deterministic documentation coverage, and draft reports. It does not determine compliance or certification.

## Quick start on Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
poe start
```

Other task shortcuts:

```powershell
poe test          # deterministic unit tests
poe test-models   # local recommender interface and edge-case checks (install requirements-dev.txt)
poe trace         # build/open the visual workflow trace
poe prepare-data  # prepare the government-derived ML training table
poe train         # train and save the advisory family recommender; no metrics
```

If Poe is not on PATH, use `.venv\Scripts\poe.exe start` or the corresponding task name. There is no separate frontend build step; Streamlit runs the Python app directly.

To install the separate pytest development dependency, activate the project virtual environment, then run `python -m pip install -r requirements-dev.txt`. Run model checks with `.venv\Scripts\python.exe -m pytest -q model_tests` on Windows or `python -m pytest -q model_tests` after activating the environment. The recommender tests check output contracts and edge cases; they do not measure recommendation quality or prove generalization.

## Project boundaries

- Use fictional academic workspaces only. Do not enter CUI, Security Protection Data, employer SSPs, or sensitive operational records.
- The reference corpus is pinned to the project's Revision 2 based CMMC Level 2 baseline.
- A family recommendation is advisory. A human-reviewed evidence association does not establish objective satisfaction.
- The optional external assistant requires explicit OpenRouter configuration; deterministic application features work without it.
- Earlier evaluation artifacts were removed after the short-label task did not fit the evidence-and-narrative workflow. A 14-case fictional recommender benchmark now exists in `model_tests/`; its reviewer cases and labels received review from the student and CMMC experts. The benchmark is exploratory and does not establish generalization. `poe train` remains training-only.

See `docs/ARCHITECTURE.md`, `docs/DATA_DICTIONARY.md`, `docs/RESPONSIBLE_AI.md`, and `docs/IMPLEMENTATION_STATUS.md` for system details and current limitations.

## Optional AI assistant

The assistant is disabled unless both `OPENROUTER_API_KEY` and `OPENROUTER_MODEL` are explicitly set. Copy `.env.example` to `.env`, add a selected key and model, then run `poe start`. The assistant may send recent chat context and tool-returned records to OpenRouter. Use fictional information only.

The assistant has ten restricted tools for reading the workspace, invoking the local recommender, searching the pinned regulatory corpus, calculating readiness metrics, listing unresolved objectives, and staging pending evidence mappings. It cannot approve mappings, decide applicability, edit assets or reference data, or declare compliance. Provider calls are not required for the rest of the app.

A five-case live evaluation using fictional temporary workspaces is documented in `docs/LLM_EVALUATION.md`. With a configured provider, run `poe evaluate-agent-live` to reproduce it; this makes live OpenRouter calls and writes the responses to `model_tests/live_agent_results.json`.
