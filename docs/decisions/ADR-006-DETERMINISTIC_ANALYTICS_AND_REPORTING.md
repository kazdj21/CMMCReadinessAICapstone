# ADR-006: Deterministic Analytics and Draft Reporting

- **Status:** Accepted and implemented
- **Date:** 2026-12-17

## Context

Dashboard and report indicators must be reproducible and traceable to records in the local workspace and the pinned regulatory corpus.

## Problem

Choose calculation rules that avoid inflated counts and unsupported compliance claims.

## Constraints

Use all 320 reference objectives for MVP coverage, distinguish pending from accepted mappings, and keep reports useful without an external model.

## Alternatives Considered

- Count mapping rows as coverage.
- Count distinct accepted objectives as reviewed coverage.
- Ask an LLM to summarize or calculate workspace values.
- Compute metrics in deterministic Python services and use templates for outputs.

## Decision

Compute metrics in `calculate_readiness` using distinct objective sets; use the same result for charts and the PDF. Generate CSV rows for every objective, and produce a deterministic evidence-grounded DOCX draft.

## Technical Rationale

Counting distinct objectives avoids duplicate evidence links inflating coverage. Programmatic calculations are deterministic and auditable. Templates reduce unsupported claims and preserve unresolved information.

## Advantages

Repeatable values, inspectable denominator, LLM-independent reports, traceable IDs, explicit review-state distinctions.

## Disadvantages

Full-corpus denominator is not a contract-specific applicability denominator. Long reports can result when many objectives remain uncovered. The prototype has no authenticated reviewer identity.

## Consequences

All outputs identify themselves as preliminary/draft. Accepted associations are described as relevance review only. Missing evidence is a documentation gap, not a confirmed failure.

## Supporting Evidence

The 5-record fixture test yields 2 distinct accepted objectives and `2 / 320 * 100 = 0.625%`; PDF, DOCX, CSV, and chart generation tests pass.

## Conditions for Reconsideration

Reconsider denominator and reporting methods if a defensible contract-specific applicability workflow is introduced or outputs are deployed beyond the academic prototype.
