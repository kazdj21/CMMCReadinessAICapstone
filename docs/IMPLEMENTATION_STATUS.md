# Implementation Status

Updated: 2026-12-20

## Implemented

- Modular Streamlit prototype with six pages.
- Read-only pinned regulatory CSV services, workspace validation, atomic JSON persistence, fictional organization fixtures, evidence and mapping review.
- TF-IDF/logistic-regression family recommender, trained from the prepared government-derived candidate corpus.
- Lexical TF-IDF objective ranker comparing evidence narratives with objective and parent requirement text.
- Deterministic readiness analytics and PDF/CSV/DOCX draft reporting.
- Optional bounded smolagents assistant with ten restricted tools; provider configuration is external and optional.
- Visual debugger, unittest suite, pytest recommender checks, documentation, and task shortcuts.

## Recommender benchmark

The earlier short-label/integrated/ablation evaluation package was removed because its task did not fit the project's evidence-and-narrative workflow. A smaller fictional benchmark was added under `model_tests/benchmark_cases.csv`. It contains 14 realistic narrative examples, including one no-mapping case, with reference family and objective labels.

The scored evaluation set is `model_tests/benchmark_cases_adjudicated.csv`. It contains 14 fictional narratives, including one no-mapping case, with human-reviewed family and objective labels. Labels describe topical relevance against the pinned text; they do not determine applicability, evidence sufficiency, implementation, or compliance. The student reviewed and approved the cases and labels, and CMMC experts also reviewed them. Reviewer credentials and the review protocol were not recorded.

Audited-set run (`python -m model_tests.benchmark`):

- 14 cases total; 13 with family and objective labels; 1 no-mapping case.
- Family recommender: top-3 hit rate **0.923**, precision@3 **0.359**, recall@3 **0.897** across labeled cases.
- Objective ranker: precision@5 **0.400**, recall@5 **0.624** across labeled cases.
- Both recommenders returned suggestions for the no-mapping case; neither currently has a validated abstention mechanism.
- Pytest model/benchmark suite: **18 passed**. These checks cover output contracts, reference integrity, determinism, and edge handling; they do not establish model quality.

These are descriptive results on a small, human-reviewed fictional set. Do not generalize them to contractor evidence, report them as validated accuracy, or interpret them as compliance outcomes. The benchmark does not evaluate live OpenRouter behavior or the integrated assistant.

## Current verification

- Combined test run on 2026-12-20: `python -m pytest -q tests model_tests` passed **43 tests**. The model and benchmark subset passed **18 tests**.
- The tests cover application behavior, output contracts, reference integrity, determinism, and edge handling; they do not establish recommendation quality or generalization.
- A prior headless Streamlit startup check returned HTTP 200 without provider credentials.
- `requirements.txt` and `requirements-dev.txt` support environment setup and the focused pytest checks.

## Limitations and future evaluation

- The benchmark is small and curated. A larger, more varied set, documented review protocol, and a separate held-out set would provide stronger evidence.
- The current evaluation does not include a baseline comparator. The objective ranker is lexical TF-IDF, not a trained objective classifier.
- A five-case live OpenRouter integration evaluation is retained in `docs/LLM_EVALUATION.md` and `model_tests/live_agent_results.json`. It is one run per fictional case and does not establish general agent reliability.
- The project does not record the expert reviewers' credentials or review protocol, and the review is not a formal assessor determination.
- The app is not an official assessment tool, compliance decision system, production platform, or CUI-handling environment.

## Reproduction shortcuts

Activate `.venv`, then use `poe start`, `poe test`, `poe test-models`, `poe benchmark-models`, `poe trace`, `poe prepare-data`, or `poe train`. To run the optional assistant, configure `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `AGENT_MAX_STEPS`, and `AGENT_TIMEOUT_SECONDS` in a local `.env`. No provider setup is needed for deterministic app behavior and the local recommenders.
