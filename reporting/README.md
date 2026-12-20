# CRAI Reporting

The `reporting` package builds downloadable draft artifacts from a snapshot of the active workspace, the pinned regulatory corpus, and (for readiness reports) the shared deterministic analytics result. It contains document-generation logic; Streamlit controls and download buttons are in `pages/06_Reports.py`.

## Modules

### `readiness_report.py`

`build_readiness_pdf(workspace, metrics, generated_on=None)` returns PDF bytes for a preliminary readiness-preparation report. It includes organization-reported context, the supplied workspace metrics, family coverage, inventory counts, a generated coverage chart, objectives without accepted evidence associations, unresolved review items, and limitations.

It uses `analytics.readiness.calculate_readiness()` output rather than implementing a second set of formulas. The chart is generated in a temporary directory and embedded in the PDF, avoiding a dependency on a saved chart file.

### `evidence_matrix.py`

`build_evidence_matrix(workspace, corpus)` returns CSV text with a row for every reference objective and its evidence-mapping records. Objectives without mappings are included with the review status `unmapped`. Rows are sorted by objective and evidence ID for reproducible output.

### `ssp_generator.py`

`build_ssp_docx(workspace, corpus, requirement_ids=None)` returns DOCX bytes for a draft System Security Plan narrative worksheet. It includes source requirement and objective text and separates accepted, pending/clarification, and rejected associations. It uses stored evidence records and reviewer decisions; it does not generate or invent implementation details. If no requirement IDs are supplied, it includes all requirements.

## Data flow

```text
Streamlit Reports page
       |
       +--> active workspace snapshot
       +--> pinned regulatory corpus
       +--> calculate_readiness() for PDF metrics
       |
       +--> readiness_report.py  --> PDF bytes
       +--> evidence_matrix.py   --> CSV text
       +--> ssp_generator.py     --> DOCX bytes
```

The builders return bytes/text for the UI to offer as downloads. They do not save a user's report to disk themselves.

## Interpretation

- These are preliminary, evidence-organizing drafts that require human and organizational review.
- Readiness percentages summarize accepted evidence-objective associations against the supplied reference corpus. They are not compliance scores and do not determine contract applicability.
- An accepted association means a human reviewer considers the link relevant for preparation. It does not establish evidence sufficiency, implementation effectiveness, objective satisfaction, or certification.
- The SSP worksheet contains source text and stored evidence claims. Reviewers must confirm scope, accuracy, currency, and supporting records before using any narrative.
- Reports use the pinned CMMC Level 2 v2.13 / NIST SP 800-171 Revision 2 reference baseline; its applicability to a particular contract must be checked independently.
