# CRAI Data Directory

The `data` directory contains the pinned regulatory reference corpus, derived ML training inputs, source provenance, and the active local workspace. These categories have different roles: regulatory data is read-only application reference material, while the workspace is application state that changes as records are entered and reviewed.

## Directories

### `regulatory/`

CSV reference tables loaded by `core.regulatory.RegulatoryCorpus`:

- `requirements.csv` — requirement identifiers, families, titles, and text.
- `assessment_objectives.csv` — objective identifiers and their parent requirements.
- `assessment_objects.csv` — assessment objects and methods associated with requirements.
- `implementation_examples.csv` — source implementation examples used for reference and ML preparation.
- `assessment_considerations.csv` — considerations associated with requirements and objectives.
- `domain_summary.csv`, `examine_object_ambiguity.csv`, and `nist_crosscheck.csv` — supporting summary, ambiguity, and cross-check tables.

The application loads and validates the primary tables at startup. It checks identifier uniqueness and relationships between objectives and parent requirements. The corpus is used for lookup and deterministic text search; workspace operations do not modify it.

### `ml/`

Files used to prepare and document the supervised family recommender's training input:

- `candidate_training.csv` — text examples paired with a family label and source metadata. The examples are derived from government-authored implementation examples and eligible assessment-object descriptions; they are not real contractor evidence.
- `preparation_metadata.json` — row counts, label set, excluded ambiguous phrases, and source/output hashes for the preparation run.
- `quality_summary.json` — recorded checks about the prepared table.

The table is generated from the regulatory source tables by running `poe prepare-data` from the project root. Training the model is a separate step (`poe train`). The classifier ranks candidate families; it does not establish evidence relevance, objective satisfaction, or compliance.

### `provenance/`

`sources.json` records source information for the project's data inputs. It helps identify where reference material came from; it is not itself loaded as the regulatory corpus.

### `workspace/`

`organization.json` stores the active local workspace: organization profile, assets, evidence records, recommendations, mappings, and review history. `core.storage.WorkspaceStore` reads and writes this JSON file, and `core.workspace.WorkspaceService` validates changes before saving them.

This file is mutable application state for the local single-user prototype. Use fictional academic information only. Do not place CUI, Security Protection Data, employer SSPs, or real sensitive assessment records in the workspace. The optional external LLM assistant can transmit prompts and tool-returned information to its configured provider.

## Data flow

```text
regulatory CSVs ──> reference lookups and search
       └──────────> ML training preparation ──> candidate_training.csv ──> local model

workspace/organization.json <── validated edits from the UI and restricted agent tools
```

The regulatory corpus supplies reference text and source labels for training preparation. The active workspace holds fictional organization-specific records. The two are kept separate so the assistant can reference the framework without treating example material as verified contractor evidence.
