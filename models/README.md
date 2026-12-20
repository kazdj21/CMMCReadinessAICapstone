# CRAI Model Artifacts

This directory holds the trained local family recommender and metadata about the training run. The model is an advisory component: its ranked family scores are uncalibrated and do not establish evidence relevance, objective satisfaction, or compliance.

## Files

- `evidence_classifier.joblib` — serialized scikit-learn pipeline containing a TF-IDF vectorizer and class-weighted Logistic Regression estimator. The vectorizer's fitted vocabulary and inverse document-frequency weights are included, so inference uses the representation learned during training.
- `model_metadata.json` — model version, training-row count, family labels, vectorizer and classifier settings, runtime versions, training-data SHA-256, and training timestamp.

The artifact is loaded by `ml.classifier.FamilyRecommender`, which ranks up to three family labels for an evidence description. It does not predict a specific objective or whether a requirement is met. Objective suggestions are generated separately by the text-similarity code in `ml/objective_ranker.py`.

## Rebuild

From the project root, prepare the training table and train the model:

```powershell
poe prepare-data
poe train
```

`poe train` reads `data/ml/candidate_training.csv` and replaces the saved model and metadata in this directory. Training does not run the benchmark or calculate quality metrics. The reviewer-case benchmark is maintained separately under `model_tests/`.

## Provenance and limits

The training table is derived from government-authored implementation examples and eligible assessment-object descriptions in the pinned reference material. These are not real contractor evidence. A single family label in the training table reflects the source association used for this recommender; real evidence can relate to multiple families.

The classifier always returns a ranking from its learned classes. Scores are uncalibrated model scores, not probabilities of relevance or compliance. Treat the results as candidates for investigation, keep full-corpus search available, and have a person review any proposed evidence mapping.

`joblib` artifacts use Python object serialization. Load only the model artifact generated and stored by this trusted project; do not load an artifact from an untrusted source.
