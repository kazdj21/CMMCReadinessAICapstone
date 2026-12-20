# CRAI Architecture

CRAI is a local, single-user modular monolith. Streamlit pages call shared Python services directly. The active workspace is JSON; the regulatory CSV corpus is read-only; the trained TF-IDF/logistic-regression pipeline is a trusted local artifact.

```mermaid
flowchart TD
  Person[Human user] --> UI[Streamlit: six pages]
  UI --> Services[Core services: validation, workspace, regulatory]
  Services --> JSON[(Active local JSON workspace)]
  Services --> CSV[(Pinned read-only regulatory CSV corpus)]
  UI --> ML[Local TF-IDF and logistic regression recommender]
  UI --> Stats[Deterministic readiness analytics]
  Stats --> PDF[PDF / CSV / DOCX reporting]
  UI --> Agent[One smolagents ToolCallingAgent]
  Agent --> Tools[Ten restricted service tools]
  Tools --> Services
  Tools --> ML
  Tools --> Stats
  Agent -. explicit configured requests only .-> Router[OpenRouter API boundary]
  Agent --> Log[Sanitized local JSONL execution log]
  Agent --> Pending[Pending mapping proposal]
  Pending --> UI
  UI --> Review[Human review action]
  Review --> JSON
```

## Component responsibilities

- `core/validation.py`, `core/workspace.py`, and `core/storage.py` normalize and validate organization, asset, evidence, and mapping operations, then persist a complete workspace atomically.
- `core/regulatory.py` loads and checks source relationships once, supports exact ID lookup and deterministic keyword search across all 14 families, and does not use ML to narrow the corpus.
- `ml/classifier.py` loads the locally generated trusted model and returns up to three advisory family ranks. Its scores are uncalibrated and are not compliance probabilities.
- `analytics/readiness.py` calculates deterministic coverage and review metrics from the current workspace and full 320-objective reference denominator.
- `agents/tools.py` exposes ten narrow tools that delegate to these same services. Its only write operation calls `WorkspaceService.add_mapping`, whose service contract always creates a pending record.
- `agents/compliance_agent.py` constructs one `ToolCallingAgent` with `OpenAIServerModel` configured for OpenRouter, explicit model/key settings, no automatic retry, a request timeout, and a maximum tool-step count.
- `agents/logging.py` appends tool and run events to ignored local JSONL output. It redacts key/token fields and records compact result identifiers rather than duplicating full tool responses.
- `pages/05_AI_Compliance_Assistant.py` checks for provider configuration only when that page is opened and calls the provider only after a user submits a prompt.

## Data flow and integration

```mermaid
sequenceDiagram
  participant U as User
  participant A as Assistant
  participant T as Restricted tools
  participant C as CRAI services
  participant M as Local ML
  participant R as Read-only regulatory corpus
  participant H as Human reviewer
  U->>A: Fictional evidence question
  A->>T: get_evidence / recommend_families
  T->>C: Validate evidence ID and retrieve record
  T->>M: Rank security-family candidates
  M-->>T: Up to three advisory suggestions
  A->>T: search_requirements / requirement details
  T->>R: Full-corpus deterministic retrieval
  R-->>T: Valid requirement and objective records
  A->>T: propose_mapping
  T->>C: Validate all identifiers and relationships
  C-->>A: Pending proposal only
  U->>H: Review in Evidence Management page
  H->>C: Accept, reject, or request clarification
  C-->>U: Updated deterministic analytics
```

## Permissions and failure containment

The agent receives no Python interpreter, shell, arbitrary file access, direct database access, reference-data write path, mapping review tool, scope-edit tool, or certification tool. Every proposed mapping is revalidated by the workspace service. Invalid IDs and duplicate evidence/objective pairs fail before persistence. Provider errors are logged and shown as controlled UI messages; the deterministic pages continue to operate.

The OpenRouter boundary is external: a configured request can transmit recent conversation context and relevant records returned by tools. Local execution does not make externally transmitted information appropriate for CUI or Security Protection Data. Use fictional material only.

## Prior-project integration

- P1 contributes data preparation, source validation, regulatory retrieval, and shared persisted services.
- P2 contributes deterministic descriptive coverage and gap metrics used by both dashboard/report code and the assistant's metrics tools.
- P3 contributes the deployed Scikit-learn family recommender, invoked directly by the assistant tool.
- P6 contributes one bounded tool-calling orchestrator, structured logs, external provider configuration, and human-review safeguards.

The components interact through actual service calls: the agent invokes ML, retrieval, and analytics; its proposal writes into the shared workspace; human review then changes deterministic dashboard/report metrics.
