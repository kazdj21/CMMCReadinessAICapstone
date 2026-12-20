# CRAI family recommender

This folder contains a small, optional text-classification component. It recommends up to three security families from a short evidence description. A ranking does not establish that a requirement applies, that evidence is relevant, or that an objective is satisfied.

## Data flow

```mermaid
flowchart LR
  A[Government guide examples] --> C[Prepare candidate training records]
  B[Assessment object descriptions] --> C
  C --> D[Remove objective and requirement ID clues]
  D --> E[TF-IDF unigrams and bigrams]
  E --> F[Logistic regression]
  F --> G[Local joblib model]
  H[New evidence description] --> E
  G --> I[Top three family suggestions]
  I --> J[Full corpus remains searchable]
```

## Model and data

Training labels are family codes attached to government-authored implementation examples and eligible assessment-object descriptions. The target is one of 14 families, not one of 110 requirements and never a compliance outcome. Ambiguous multi-family Examine descriptions are excluded from this single-label training table rather than assigned an arbitrary exclusive label; the full regulatory corpus retains them for lookup.

The scikit-learn pipeline uses `TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)` followed by balanced `LogisticRegression(max_iter=1000, random_state=42)`. The pipeline preserves the training vocabulary and IDF weights for inference. Output scores are uncalibrated classification scores.

## Commands

From the repository root, run:

```powershell
poe prepare-data
poe train
```

`poe prepare-data` writes `data/ml/candidate_training.csv` and preparation metadata. `poe train` fits only the logistic-regression pipeline, saving it and training provenance under `models/`. It does not calculate evaluation metrics.

An earlier short-description evaluation package was removed. A 14-case fictional narrative benchmark is maintained under `model_tests/`, covering both family and objective ranking. The reviewer cases and labels received human review; this was not recorded as a formal assessor determination.

## Limitations

- Government guidance text differs from contractor evidence and SSP narratives.
- One observed family association does not prove exclusive real-world relevance.
- The current small benchmark is exploratory and its labels are not independently validated; it does not establish generalization or recommendation quality.
- The model always ranks classes; no validated abstention or calibration mechanism is implemented.
- Full regulatory search must remain available when recommendations are wrong.
