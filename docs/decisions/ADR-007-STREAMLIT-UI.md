# ADR-007: Streamlit Multipage Interface

- **Status:** Accepted and implemented
- **Date:** 2026-12-17

## Context

The application needs six local pages that expose the shared Python services and work on the CPU-only Windows development environment.

## Problem

Choose a UI approach that keeps the prototype understandable and avoids duplicating service logic in a separate backend.

## Constraints

Use Streamlit, keep `app.py` as the single entry point, expose six intended pages, and keep the LLM optional.

## Alternatives Considered

- Custom frontend plus API server.
- Single unstructured Streamlit page.
- Streamlit native multipage navigation with thin page scripts.

## Decision

Use `st.navigation` / `st.Page` and six page modules that call shared core, ML, analytics, and reporting functions.

## Technical Rationale

This is consistent with the approved Python modular-monolith architecture. It keeps forms, downloads, and charts local while allowing the same underlying services to be called by tests and future agent tools.

## Advantages

Simple local launch, low framework count, direct service calls, quick form/table development.

## Disadvantages

Streamlit reruns pages on interactions; transient state must be managed deliberately. UI tests do not replace browser-level accessibility or usability testing.

## Consequences

Persisted workspace data stays outside session state. Pages use validation/service APIs. The assistant stays inactive until Phase 6.

## Supporting Evidence

Streamlit 1.68.0 installed in the project venv. AppTest found no exceptions on the entry point or individual pages. Headless server returned HTTP 200.

## Conditions for Reconsideration

Reconsider if the prototype's single-user local scope changes or if accessibility/usability evaluations show native Streamlit cannot meet requirements.
