"""Load the trusted local pipeline and return advisory family rankings."""
from __future__ import annotations

import json
from pathlib import Path

import joblib

from core.regulatory import FAMILIES
from core.validation import ValidationError, required_text


class FamilyRecommender:
    """Inference wrapper for the locally generated TF-IDF classifier artifact."""

    def __init__(self, model_path: str | Path, metadata_path: str | Path | None = None):
        self.model_path = Path(model_path)
        self.metadata_path = Path(metadata_path) if metadata_path else self.model_path.with_name("model_metadata.json")
        if not self.model_path.is_file() or not self.metadata_path.is_file():
            raise FileNotFoundError("trusted CRAI model artifact or metadata is missing")
        # Only deserialize an artifact stored in the project's local model folder.
        self.model = joblib.load(self.model_path)
        self.metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))

    def recommend(self, description: str, limit: int = 3) -> list[dict[str, object]]:
        """Rank up to three families; returned scores are uncalibrated model scores."""
        text = required_text(description, "description")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 3:
            raise ValidationError("limit must be between 1 and 3")
        if not hasattr(self.model, "predict_proba"):
            raise ValidationError("model artifact does not support class ranking")
        scores = self.model.predict_proba([text])[0]
        labels = list(self.model.classes_)
        ranked = sorted(zip(labels, scores), key=lambda item: (-float(item[1]), str(item[0])))[:limit]
        return [{"family": str(code), "family_name": FAMILIES.get(str(code), "Unknown family"),
                 "score": float(score), "score_label": "uncalibrated classification score"}
                for code, score in ranked]
