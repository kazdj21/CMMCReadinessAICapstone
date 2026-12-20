"""Train and save CRAI's advisory family recommender from prepared data.

This command fits the model only. It does not calculate evaluation metrics.
Run from the project root with ``python -m ml.train`` or ``poe train``.
"""
from __future__ import annotations

import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

ROOT = Path(__file__).resolve().parents[1]
TRAINING_FILE = ROOT / "data" / "ml" / "candidate_training.csv"
MODEL_DIRECTORY = ROOT / "models"
MODEL_FILE = MODEL_DIRECTORY / "evidence_classifier.joblib"
METADATA_FILE = MODEL_DIRECTORY / "model_metadata.json"
RANDOM_SEED = 42


def main() -> None:
    """Fit the TF-IDF/logistic-regression pipeline and save its provenance."""
    if not TRAINING_FILE.is_file():
        raise FileNotFoundError(
            f"Prepared training data is missing: {TRAINING_FILE}. "
            "Run `poe prepare-data` first."
        )

    # Keep preprocessing and classification together so inference reuses the
    # same training vocabulary and IDF weights.
    training = pd.read_csv(TRAINING_FILE, keep_default_na=False)
    required_columns = {"text", "label"}
    if not required_columns.issubset(training.columns):
        raise ValueError("Training CSV must contain text and label columns.")
    if training.empty or training["text"].str.strip().eq("").any():
        raise ValueError("Training data must contain nonempty text records.")

    model = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
        LogisticRegression(
            max_iter=1000,
            class_weight="balanced",
            random_state=RANDOM_SEED,
        ),
    )
    model.fit(training["text"].tolist(), training["label"].tolist())

    MODEL_DIRECTORY.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_FILE)
    metadata = {
        "model_type": "TF-IDF + class-weighted LogisticRegression",
        "model_version": "1.0.0",
        "random_seed": RANDOM_SEED,
        "training_records": int(len(training)),
        "family_labels": sorted(training["label"].unique().tolist()),
        "tfidf": {"ngram_range": [1, 2], "sublinear_tf": True},
        "logistic_regression": {"max_iter": 1000, "class_weight": "balanced"},
        "python": sys.version,
        "platform": platform.platform(),
        "pandas": pd.__version__,
        "scikit_learn": sklearn.__version__,
        "training_sha256": hashlib.sha256(TRAINING_FILE.read_bytes()).hexdigest(),
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "evaluation_status": "training-only command; separate reviewer-case benchmark is under model_tests",
    }
    METADATA_FILE.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"Saved trained recommender: {MODEL_FILE}")
    print(f"Training rows: {len(training)}; families: {len(metadata['family_labels'])}")
    print("No evaluation metrics were calculated.")


if __name__ == "__main__":
    main()
