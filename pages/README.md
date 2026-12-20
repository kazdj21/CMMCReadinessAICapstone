# CRAI Streamlit Pages

This directory contains the six user-facing pages in the Streamlit application. Streamlit discovers the numbered scripts as multipage navigation entries. The page scripts handle forms, display, and user actions; shared business rules live in `core/`, `analytics/`, `ml/`, `agents/`, and `reporting/`.

## Pages

### `01_Dashboard.py` — Readiness preparation dashboard

Calculates and displays workspace counts, accepted and candidate evidence-association coverage, mapping review-state counts, evidence-type counts, and objectives without accepted associations. It uses `analytics.readiness.calculate_readiness()` and the chart functions in `analytics.visualization`.

The denominator is the complete reference-objective set. Coverage is a documentation-association indicator, not a CMMC compliance score. Objectives without accepted associations are shown as investigation/documentation gaps, not confirmed failures.

### `02_Organization_and_Scope.py` — Organization and scope

Edits the organization profile, adds/edits/deletes assets, and loads one of the fictional demonstration workspaces from `core.fixtures`. It delegates changes to `WorkspaceService`, which applies validation and persistence rules.

Loading a fictional workspace replaces the active local workspace and clears selected transient page state. The page requires an explicit checkbox acknowledgement before doing so.

### `03_Evidence_Management.py` — Evidence and mapping review

Registers, edits, filters, and deletes evidence records. It can request family rankings from the local `FamilyRecommender` and objective suggestions from `ml.objective_ranker`. It supports creating evidence-to-objective proposals and reviewing their status.

Recommendations are advisory. An accepted mapping means a reviewer considers the association relevant for preparation; it does not prove implementation or objective satisfaction. Substantive edits to evidence return reviewed mappings to pending review through the shared service.

### `04_Regulatory_Knowledge_Base.py` — Regulatory knowledge base

Provides read-only browsing and deterministic keyword search across all 14 families in the pinned regulatory corpus. It displays requirements, assessment objectives, assessment objects/methods, implementation examples, considerations, source/page details, and workspace mappings related to a selected requirement.

The search is available independently of ML recommendations; a family filter is applied only when the user explicitly selects one.

### `05_AI_Compliance_Assistant.py` — AI compliance assistant

Provides optional OpenRouter-backed chat using one bounded tool-calling agent from `agents/`. The agent can retrieve workspace and regulatory information, call the local recommender, calculate deterministic metrics, and stage a mapping proposal for human review.

The page requires both `OPENROUTER_API_KEY` and `OPENROUTER_MODEL`. The rest of the application works without those settings. Configured requests can send conversation context and tool-returned workspace data to the external provider. Use fictional information only; do not enter CUI, Security Protection Data, employer SSPs, credentials, or real sensitive operational/assessment records.

### `06_Reports.py` — Draft reports

Generates a preliminary readiness PDF, a complete evidence-mapping CSV, and selected draft SSP narratives in DOCX. It calls shared report builders under `reporting/` using the current saved workspace and regulatory corpus.

Generated reports are drafts. They do not establish compliance, certification, or that a cited evidence record is sufficient.

## Shared behavior

- Pages use cached factories in `core.ui_services` to share the validated regulatory corpus and workspace service.
- Workspace edits go through `core.workspace.WorkspaceService`, not direct JSON writes from page code.
- Page-local selections, chat context, recommendations, and generated download bytes are held in Streamlit session state where needed.
- The pages are interface components, not separate backend services; the application is a local single-user modular monolith.

## Running the application

From the project root:

```powershell
poe start
```

This runs `streamlit run app.py`, where Streamlit discovers the numbered scripts in this directory.
