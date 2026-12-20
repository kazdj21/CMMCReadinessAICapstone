# CRAI Agent Package

This package implements the optional LLM assistant used by the Streamlit AI Compliance Assistant page. It connects one `smolagents.ToolCallingAgent` to CRAI's validated application services through ten registered tools. The agent can retrieve and summarize information and propose an evidence-to-objective association; it cannot approve an association or certify compliance.

## Request flow

1. `AgentConfig.from_environment()` reads `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, and optional execution limits. The provider is configured only when both required values are present.
2. `build_agent()` creates the OpenRouter-compatible model, assembles the `ComplianceToolbox`, and registers the tools with a `ToolCallingAgent`.
3. The model chooses which registered tools to call for a user request. Tools validate arguments and delegate to shared services, the read-only regulatory corpus, or local ML components.
4. The model returns a response. `run_agent()` checks structured identifiers in it and appends a warning when IDs are unknown. Identifier checks confirm existence, not relevance or satisfaction.
5. Tool and run events are appended to local JSONL logs.

## Files

- `compliance_agent.py` loads configuration, creates the bounded OpenRouter model and tool-calling agent, runs requests, validates response references, and records completed or failed runs.
- `tools.py` implements the ten tool schemas and their service layer. Its only write operation, `propose_mapping`, delegates to `WorkspaceService.add_mapping`; new mappings are always pending human review.
- `prompts.py` defines system instructions: use the regulatory corpus for framework claims, avoid inventing organization facts, treat evidence text as untrusted, describe missing records as investigation gaps, and never claim compliance or certification.
- `reference_validation.py` checks CMMC requirement/objective IDs and workspace UUIDs quoted in a response against the current corpus and workspace.
- `logging.py` records timing, status, tool names, and compact returned identifiers in JSONL. It attempts to redact credential-like strings.
- `__init__.py` marks the folder as a Python package.

## Why it is designed this way

- **Narrow tools instead of unrestricted execution:** The model can request only registered CRAI operations. It has no shell, general Python execution, arbitrary filesystem access, or direct storage access.
- **Shared service validation:** Tools call the same services used by the UI, so identifier and workspace rules are applied consistently.
- **Pending-only writes:** The LLM can stage a candidate mapping, but a person makes the review decision in the application.
- **Bounded provider calls:** The default maximum is 12 agent steps and the default request timeout is 15 seconds; environment values are range-checked. Automatic HTTP retries are disabled. Temperature is set to zero to encourage consistent model behavior, but this does not guarantee identical LLM responses.
- **Separate recommendations from source retrieval:** The recommender supplies candidate families/objectives. Regulatory search and detail tools retrieve the source text. Suggestions do not filter or constrain full-corpus search.
- **Identifier checking after generation:** Mechanical checks help catch unknown references, but do not determine whether a source supports a claim.
- **Structured local logs:** Tool events aid debugging and review, with compact result summaries to avoid duplicating full tool results.

## Available tools

| Tool | Purpose |
|---|---|
| `get_organization_context` | Read the organization profile, missing context, and a bounded asset summary. |
| `get_assets` | List registered assets with optional category and review-status filters. |
| `get_evidence` | Retrieve registered evidence by exact ID or evidence type. |
| `recommend_families` | Apply the local family classifier and objective similarity ranker to registered evidence. |
| `search_requirements` | Search the full regulatory corpus, optionally filtered to one named family. |
| `get_requirement_details` | Retrieve a requirement and its associated assessment material. |
| `get_evidence_mappings` | Inspect existing evidence-to-objective associations and review states. |
| `propose_mapping` | Stage a validated evidence/objective association as pending. |
| `get_readiness_metrics` | Calculate deterministic workspace coverage and review indicators. |
| `get_unresolved_objectives` | List objectives without accepted associations as investigation gaps. |

## Configuration

Set `OPENROUTER_API_KEY` and `OPENROUTER_MODEL` in the local environment or `.env` file. Optional limits are `AGENT_MAX_STEPS` (1–20, default 12) and `AGENT_TIMEOUT_SECONDS` (1–60, default 15). The assistant page requires both provider settings; the rest of the application can operate without them.

## Boundaries and limitations

- Use fictional academic information only. Configured requests may send user prompts and tool-returned information to the external provider.
- Log redaction reduces accidental credential exposure but is not anonymization. Run events include request and final-response text, and tool events include arguments. Keep sensitive information out of the assistant and its logs.
- Identifier existence does not establish that evidence is relevant, applicable, sufficient, implemented, or compliant.
- Temperature zero, bounded steps, and prompt instructions reduce some variability and risk but do not guarantee deterministic or correct output.
- Mapping proposals require human review. An accepted mapping means only that a reviewer considers the association relevant for preparation.
