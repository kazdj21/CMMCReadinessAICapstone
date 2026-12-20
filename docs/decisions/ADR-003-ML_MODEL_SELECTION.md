# ADR-003: Advisory Family Classifier

- **Status:** Accepted for prototype; model is trained but project performance is not established
- **Date:** 2026-12-16 (updated 2026-12-17)

## Context

The prototype needs an optional way to prioritize security-family investigation from brief evidence descriptions. The available training corpus contains government-authored implementation examples and selected assessment-object descriptions, not contractor assessment evidence.

## Problem and Constraints

The system should remain lightweight, explainable, CPU-friendly, and advisory. It must preserve full-corpus search and cannot predict compliance. Embeddings, transformers, and a large neural network are outside the selected scope.

## Alternatives Considered

Frequency ranking, token Jaccard similarity, TF-IDF logistic regression, and random forest were considered as candidate approaches. The deployed prototype uses logistic regression. A deep neural model was not selected because the available corpus is small and the task does not justify that complexity.

## Decision

Use a scikit-learn pipeline with `TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)` and balanced `LogisticRegression(max_iter=1000, random_state=42)`. It returns a ranked family suggestion, not a calibrated relevance or compliance probability.

## Technical Rationale

The approach is compact, CPU-appropriate, and supports inspection of learned text features. The decision follows the approved project plan and earlier feasibility exploration. The generated synthetic classifier evaluation was removed at the student's request; no performance claim from that fixture is retained or asserted here.

## Advantages and Disadvantages

The pipeline is understandable and bundles text transformation with inference. It may generalize poorly to real operational evidence, has limited source diversity, and always ranks classes even for irrelevant inputs. No validated abstention or calibration mechanism is implemented.

## Consequences

Recommendations remain optional, full regulatory search remains open, and human review remains required for mappings. `poe train` trains the pipeline but does not score it. Before making empirical performance claims, CRAI needs a realistic, fictional evaluation aligned with evidence and implementation narratives.

## Supporting Evidence

The training table and preparation provenance are retained under `data/ml/`. The local artifact and training metadata are under `models/`. No evaluation fixture, predictions, or performance metrics are retained in the project evaluation package.

## Conditions for Reconsideration

Reconsider if workflow-aligned fictional cases show the recommendations do not help investigation, or if appropriately governed and representative data become available.
