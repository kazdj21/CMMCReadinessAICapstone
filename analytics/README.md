# CRAI Analytics

This package calculates deterministic summaries of the active workspace and creates charts for the application and reports. It is descriptive analytics: it does not infer implementation status, determine objective applicability, or assess CMMC compliance.

## Modules

### `readiness.py`

`calculate_readiness(workspace, objectives, as_of=None)` summarizes the current organization workspace against the supplied assessment-objective corpus.

It reports:

- Registered evidence and asset counts.
- Mapping counts by current review status: accepted, pending, rejected, and needs clarification.
- Distinct objectives with accepted associations and with pending/clarification associations.
- Accepted and candidate evidence coverage overall and by family.
- Objectives without accepted evidence associations.
- Evidence without an active association, evidence-type counts, asset-category counts, and evidence-age summaries.
- A mapping rejection rate based on current states only: rejected divided by accepted plus rejected.

Coverage uses the complete supplied objective set as its denominator. Multiple accepted mappings to the same objective count as one covered objective. Pending and needs-clarification mappings are not accepted coverage. Rejected-only mappings do not make evidence actively associated. The optional `as_of` date supports reproducible evidence-age calculations.

An accepted association means a human reviewer considers the evidence-objective link relevant for preparation. It does not establish that the objective applies, that the evidence is sufficient, that implementation is effective, or that the organization is compliant. Objectives without accepted associations are investigation/documentation gaps, not confirmed failures.

### `visualization.py`

Provides two headless Matplotlib chart functions:

- `save_family_coverage_chart(metrics, output)` saves accepted objective-association coverage by reference family, including families with zero coverage.
- `save_mapping_state_chart(metrics, output)` saves a bar chart of current mapping review-state counts.

Both functions create the output directory when needed, save the chart to the requested path, close the Matplotlib figure, and return the output path. The `Agg` backend allows chart generation in report or server contexts without a desktop display.

## Design choices

- **Deterministic calculations:** the same workspace, objective corpus, and `as_of` date produce the same summary. This keeps dashboard and report values consistent.
- **Distinct-objective coverage:** counting unique objectives prevents several evidence links to one objective from inflating the coverage percentage.
- **Separate review states:** pending work remains visible without being presented as human-reviewed coverage.
- **Full-corpus denominator:** family and overall percentages are measured against all supplied objectives, rather than only mapped or selected objectives.
- **Clear interpretation:** analytics describe the state of documentation associations. Applicability, evidence sufficiency, implementation, and compliance require separate human assessment.

## Use in CRAI

The Streamlit pages and reports call the readiness calculation using the active workspace and the regulatory corpus. The agent's metrics tools expose selected values from the same calculation, so it does not invent separate readiness formulas. Chart-generation functions are used when reports need visual summaries.
