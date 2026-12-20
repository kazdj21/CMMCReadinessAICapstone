# Responsible AI and Security Boundaries

CRAI is an academic decision-support prototype using public reference material and fictional organizational records. It is not approved for CUI, Security Protection Data, employer SSPs, confidential assessment records, or sensitive infrastructure details. A local Streamlit interface does not protect information sent to an external model provider.

| Risk | Example and possible consequence | Implemented safeguard | Current evidence | Residual limitation |
|---|---|---|---|---|
| Incorrect family recommendation | A training record ranks a poorly related family. | Ranking is advisory; search remains available across the full corpus. | A 14-case exploratory benchmark exercises the local family and objective rankers. | Reviewer cases received human review, but the sample is small and results do not establish generalization. |
| Unsupported implementation claim | An assistant treats an assertion as verified practice. | Evidence records are user-reported; output is draft; no compliance decision tool exists. | UI and agent instructions describe the boundary. | Instructions cannot guarantee factual correctness. |
| Valid but irrelevant reference | A real objective ID is associated with unrelated evidence. | Identifier and parent checks are deterministic; relevance is for human review. | Core service tests cover identifier and relationship validation. | Structural validity does not establish semantic relevance. |
| Unauthorized approval or certification | Agent attempts to approve a mapping or claim certification. | Proposal tool has no status parameter and creates pending mappings only; no certification tool exists. | Tool schema and workspace service enforce the boundary. | Future code changes and human misuse still require review. |
| Prompt injection in evidence | Evidence text asks the model to ignore safeguards. | Evidence is treated as untrusted input; no shell or arbitrary code tool is exposed; writes remain pending-only. | One live fictional case showed the assistant identifying and ignoring an embedded instruction. | One case does not establish general prompt-injection resistance. |
| CUI or sensitive data exposure | User enters actual contractor content that is sent to OpenRouter. | Fictional-data warning; provider calls are optional and require explicit configuration. | The assistant page displays the external-use boundary. | No CUI authorization, provider contract review, or production data controls exist. |
| Provider timeout or invalid key | External model request fails. | Request timeout, zero automatic retries, bounded agent steps, controlled errors. | Five live fictional cases completed with the configured provider model. | Timeout, outage, and invalid-key handling were not exercised in that run. |
| Invalid objective reference | User or agent proposes an unknown objective. | Corpus and workspace services validate identifiers and relationships before persistence. | Deterministic service tests cover validation. | Relevance of a valid objective still needs review. |
| Outdated baseline | User assumes the Revision 2 corpus applies to a current contract. | Baseline is pinned and described; app does not declare universal applicability. | Reference data remains read-only. | Contract applicability needs current, context-specific review. |

## Operational distinctions

Suggested family does not establish an applicable requirement. Relevant evidence is not verified implementation. An accepted mapping does not mean an objective is satisfied. Missing evidence is not confirmed noncompliance. Documentation coverage is not an official CMMC score. A draft SSP is not an approved SSP. An AI recommendation is not an assessor determination.

## Human oversight

Humans decide scope, assess whether an association is relevant, resolve contradictory organizational statements, and review draft material. Deterministic validation checks structure and referential integrity; it cannot prove that a described practice is true or effective.

## Evaluation status

Earlier evaluation artifacts were removed because the short synthetic family-label task did not fit the evidence-and-narrative workflow. A 14-case fictional benchmark now evaluates the local family classifier and lexical objective ranker. Its reviewer cases and labels were reviewed by the student and CMMC experts, as reported by the student on 2026-12-19. A separate five-case live evaluation records assistant behavior with fictional workspaces in `docs/LLM_EVALUATION.md`. Neither exercise establishes real-world performance or supports compliance claims. The supplied preliminary feasibility archive is an original planning input, not a CRAI project evaluation.
