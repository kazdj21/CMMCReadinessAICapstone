# CRAI Documentation

This directory contains technical documentation for the application, including its architecture, data model, implementation status, evaluation, safeguards, and design decisions.

## Main documents

- [`ARCHITECTURE.md`](ARCHITECTURE.md) — system components, data flow, prior-project integration, and boundaries.
- [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md) — workspace and reference-data fields.
- [`IMPLEMENTATION_STATUS.md`](IMPLEMENTATION_STATUS.md) — current implementation inventory and status.
- [`RESPONSIBLE_AI.md`](RESPONSIBLE_AI.md) — intended use, human review, privacy, and deployment limits.
- [`LLM_EVALUATION.md`](LLM_EVALUATION.md) — documented evaluation of the live LLM agent, its scenarios, and limitations.

## Subdirectories

- [`decisions/`](decisions/) — architecture decision records (ADRs) that explain selected design choices and changes over time.

## Keeping documentation accurate

Use the implementation and data files as the source of truth for claims about current behavior. Distinguish implemented features from proposed work, and distinguish exploratory benchmark results from evidence of real-world performance. CRAI's mappings and coverage metrics support preparation; they do not determine CMMC applicability, compliance, or certification.
