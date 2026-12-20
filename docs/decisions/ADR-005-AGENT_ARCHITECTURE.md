# ADR-005: One Bounded Tool-Calling Agent

- **Status:** Accepted for the academic prototype
- **Date:** 2026-12-17

## Context

The assistant coordinates the local family recommender, pinned regulatory corpus, shared workspace, and deterministic readiness analytics. It must not make compliance or certification decisions. Project 6's tool-calling approach is integrated with the P1/P2/P3 services.

## Problem

How can a language model investigate user questions using CRAI data while keeping state changes, data access, and provider calls bounded?

## Constraints

One agent only; smolagents; optional externally configured OpenRouter; no arbitrary Python, shell, unrestricted filesystem/database access, regulatory writes, scope changes, or mapping approval. Deterministic application functions must remain usable without a provider.

## Alternatives Considered

- Generic chatbot without tools: cannot use live workspace or deterministic analytics.
- Multiple agents: adds coordination and auditing complexity without a demonstrated need.
- Custom LLM loop: duplicates orchestration and schema handling.
- One `ToolCallingAgent` with explicit service tools: selected.

## Decision

Use `smolagents==1.26.0` and one `ToolCallingAgent`, with ten explicit `@tool` functions. Use `OpenAIServerModel` through OpenRouter only when key and model are configured. Bound runs to 12 steps and a 15-second request timeout by default, with SDK retries disabled.

The agent may read organization, asset, evidence, mappings, references, and calculated metrics; invoke the trusted local recommender; and stage a pending mapping. The mapping tool has no review-state parameter and calls `WorkspaceService.add_mapping`, which validates references and forces `pending`.

## Technical Rationale

The model selects among narrow deterministic services instead of implementing parallel business rules. The same `RegulatoryCorpus`, `FamilyRecommender`, `calculate_readiness`, and `WorkspaceService` are used by the UI and agent. Only the assistant page constructs or invokes the external model, after the user submits a prompt.

## Advantages

- Reuses current persisted state and application services.
- Typed schemas and service validation constrain operations.
- External requests are opt-in.
- Deterministic features work without an LLM.

## Disadvantages and Tradeoffs

- User prompts and selected tool results may cross the external provider boundary.
- Prompts cannot eliminate injection or hallucination risks.
- Live provider behavior and semantic agent quality are not established in retained project artifacts.
- The step cap can truncate complex requests.
- Agent dependencies remain installed even when assistant use is optional.

## Supporting Evidence

The installed smolagents API was inspected and an agent was constructed offline. The tool list contains ten CRAI tools plus the framework's `final_answer` helper; no interpreter or terminal tool is registered. Deterministic unit tests cover schema, validation, and pending-only state behavior. These checks do not measure live LLM quality.

## Consequences

The UI discloses the external boundary, requires explicit provider configuration, and logs runs locally. Semantic relevance of tool results still needs human review. No integrated live-agent or ablation result is retained.

## Conditions for Reconsideration

Reconsider after a workflow-aligned, fictional evidence-and-narrative evaluation shows the agent frequently makes irrelevant proposals, cannot handle provider failures safely, or adds no value over deterministic workflows. Reconsider provider use if its privacy terms, behavior, cost, or availability are unacceptable.
