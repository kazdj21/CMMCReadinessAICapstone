# Data Dictionary (Phase 2)

## Regulatory reference tables

The application copy in `data/regulatory/` retains the supplied CSV schemas. `requirements.csv` has one row per fully qualified requirement (`requirement_id`, such as `AC.L2-3.1.1`) and its NIST ID, domain, title, text, source pages, and `source_id`. `assessment_objectives.csv` uses canonical objective IDs such as `AC.L2-3.1.1[a]`, with the parent requirement ID and letter. The remaining tables hold method/object rows, implementation examples, and assessment considerations keyed to the requirement. The source corpus and provenance metadata are read-only by application convention.

## Workspace JSON

`data/workspace/organization.json` is the intended active workspace path and is git-ignored. Current schema version is `1` with `organization`, `assets`, `evidence`, `recommendations`, `mappings`, and `review_history` fields. Each organization, asset, evidence, and mapping record has a UUID identifier. Evidence points to zero or more assets. A mapping points to exactly one evidence record, requirement, and objective. An objective must exist and belong to the mapping's requirement. Duplicate evidence/objective pairs are rejected.

Asset categories are CUI Asset, Security Protection Asset, Contractor Risk Managed Asset, Specialized Asset, and Out-of-Scope Asset. Workspace validation records the proposed or reviewed state supplied by the user; it does not determine scope.

Evidence types are Policy, Procedure, Configuration, Administrative record, Log or monitoring record, Training record, Assessment record, Reported statement, and Other. Dates use ISO `YYYY-MM-DD`. Reported statements are user-provided descriptions and are not independently verified.

Mapping review states are `pending`, `accepted`, `rejected`, and `needs_clarification`. Accepted means a human considers the association relevant for preparation. It does not indicate that the objective is satisfied. Editing substantive evidence invalidates its stored recommendation and returns accepted/rejected mappings to pending, preserving prior states in review history.

## Fictional workspace fixtures

`core.fixtures.load_fixture` generates the three fictional workspaces used by the app. `write_fixtures(directory)` can serialize them when a copy is needed. All company names and characteristics are scenario data, not real organizations or observed maturity ratings.

## Derived readiness metrics

`analytics.readiness.calculate_readiness` takes a workspace snapshot and the full reference objective rows. Reviewed coverage is distinct accepted objective IDs divided by all reference objectives. Candidate coverage is distinct pending objective IDs divided by all reference objectives. Gap rows are objectives without accepted links. Rejection rate uses current states only: rejected / (accepted + rejected), and is null if no mapping is in either state. Evidence with only rejected associations counts as unmapped. These statistics describe the workspace and do not determine applicability or compliance.
