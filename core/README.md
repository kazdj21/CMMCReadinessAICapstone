# CRAI Core Services

The `core` package contains shared validation, workspace, persistence, regulatory-reference, and Streamlit service code. UI pages and agent tools call these services so they use the same data rules and state transitions.

## Modules

### `validation.py`

Defines allowed values and reusable validation functions for organization, asset, evidence, and mapping data. It checks required text, UUIDs, ISO calendar dates, employee counts, asset categories, evidence types, review states, and linked asset identifiers. Invalid records raise `ValidationError` before persistence.

### `workspace.py`

`WorkspaceService` implements operations on the active organization workspace:

- Create, edit, and delete assets and evidence.
- Create evidence-to-objective mapping proposals.
- Review mappings and preserve changes in review history.
- Reset or validate a complete workspace and its cross-record references.

Mutations operate on a freshly loaded workspace and save only if the operation succeeds. New mappings are always created as `pending`; callers cannot choose an initial review status. Editing substantive evidence fields increments its revision, clears stale recommendations, and returns previously accepted or rejected mappings to pending review while preserving the prior decisions in history.

### `storage.py`

`WorkspaceStore` loads and saves the schema-version-1 JSON workspace. It validates the top-level shape and reports malformed or unsupported data instead of silently replacing it. Saves write and flush a temporary file beside the destination, then replace the destination atomically to reduce partial-write risk.

The current workspace is stored at `data/workspace/organization.json`. This is a local, single-user design: atomic replacement protects against partial writes, but the store does not implement file locking or concurrent-writer conflict handling.

### `regulatory.py`

`RegulatoryCorpus` loads the pinned, read-only CSV reference tables:

- `requirements.csv`
- `assessment_objectives.csv`
- `assessment_objects.csv`
- `implementation_examples.csv`
- `assessment_considerations.csv`

At load time it checks duplicate IDs, objective-to-requirement relationships, family consistency, and orphan requirement references. It provides exact requirement/objective lookup, complete requirement details, the 14-family list, and deterministic keyword search. Search is case-insensitive and requires every query term to match. An optional family filter is used only when explicitly supplied; ML suggestions do not constrain the corpus search.

### `ui_services.py`

Provides Streamlit-cached factories for the shared `RegulatoryCorpus` and `WorkspaceService`, plus a helper to clear transient page state after switching workspaces. This avoids reloading the same reference tables on each page interaction and keeps the app on one active workspace service.

### `fixtures.py`

Contains three stable-ID, wholly fictional demonstration workspaces with asset inventories, evidence records, and varied seeded mapping-review states. The states are marked as illustrative demo reviews so they can populate the dashboard without implying real assessment work. `load_fixture()` returns a deep copy so a caller cannot mutate the fixture template; `write_fixtures()` can create readable JSON snapshots for reproducible demos or tests. Fixture content is not evidence of real implementation, maturity, or compliance.

## Data flow

```text
Streamlit page or restricted agent tool
                 |
                 v
          WorkspaceService -------> RegulatoryCorpus
                 |
       shared validation rules
                 |
                 v
           WorkspaceStore
                 |
                 v
      data/workspace/organization.json
```

The regulatory corpus is read-only. Workspace changes go through `WorkspaceService`, which applies validation and cross-record rules before `WorkspaceStore` persists them. The agent uses these same services through its restricted tools rather than writing workspace JSON directly.

## Design boundaries

- A valid identifier confirms that a record exists and its structural relationships are valid; it does not prove semantic relevance or objective satisfaction.
- An accepted mapping records a human-reviewed evidence association for preparation; it does not establish applicability, evidence sufficiency, effective implementation, or compliance.
- The local JSON store and cached single-workspace factory suit the prototype, not concurrent multi-user production use.
- The regulatory CSV corpus is treated as reference input and is not modified by workspace operations.
