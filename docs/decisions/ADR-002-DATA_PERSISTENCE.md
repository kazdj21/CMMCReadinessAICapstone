# ADR-002: Data Persistence

- **Status:** Accepted as planning baseline; implementation pending
- **Date:** 2026-12-16

## Context

The prototype stores one active fictional organization and its records locally, while regulatory data remains read-only.

## Problem

Choose a storage design that is simple to inspect, reproducible, and suitable for a single-user prototype.

## Constraints

Portable local operation; no database framework; atomic writes and referential integrity are required; preserve fixture reset capability.

## Alternatives Considered

- Local JSON workspace.
- SQLite.
- Remote database service.

## Decision

Use one JSON workspace file as the planned active organizational store. Keep regulatory references in source CSV/JSON and ML artifacts separately.

## Technical Rationale

This choice is inherited from the specification and keeps fictional data human-inspectable without adding deployment dependencies. It is appropriate only for the defined single-user scope.

## Advantages

Simple local setup, readable fixture data, easy workspace reset, no service dependency.

## Disadvantages

Concurrency, file growth, and transactional query capabilities are limited compared with a database. Correctness depends on atomic replacement and centralized validation.

## Consequences

Implementation must use temporary-file replacement, validate references before writes, and prevent unsafe deletion. No persistence code has yet been implemented or tested.

## Supporting Evidence

Approved product scope and planning specification; not empirical benchmark evidence.

## Conditions for Reconsideration

Reconsider if concurrent users, larger workloads, or stronger transactional requirements are introduced.
