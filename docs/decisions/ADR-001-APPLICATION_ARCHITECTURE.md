# ADR-001: Application Architecture

- **Status:** Accepted as planning baseline; implementation pending
- **Date:** 2026-12-16

## Context

CRAI is scoped as a local, single-user academic prototype with six functional pages and shared data/ML/analytics/agent services.

## Problem

Choose a structure that integrates components while remaining understandable and feasible on a Windows CPU-only development machine.

## Constraints

Use Python and Streamlit; avoid distributed infrastructure and prohibited frameworks; keep the external LLM optional.

## Alternatives Considered

- A single large Streamlit script.
- A modular monolith with page modules and shared services.
- A distributed API and frontend architecture.

## Decision

Use a Streamlit modular monolith, with one entry point and direct calls into Python service modules.

## Technical Rationale

This is inherited from the project specification. A single-process design fits the local academic scope and reduces deployment overhead. Shared service boundaries allow the UI, agent tools, and reports to use consistent validation and calculations.

## Advantages

Low operational complexity; straightforward local launch; inspectable module boundaries; no network dependency for deterministic functionality.

## Disadvantages

The prototype is single-user and not designed for concurrent multi-tenant production use. Boundaries depend on disciplined module design.

## Consequences

The application should centralize persistence and validation and avoid page-specific mutation rules. No architecture implementation has yet been verified.

## Supporting Evidence

The approved master specification and current environment audit. No experimental evidence is claimed.

## Conditions for Reconsideration

Reconsider if concurrency, multi-user access, operational deployment, or security requirements exceed the local prototype scope.
