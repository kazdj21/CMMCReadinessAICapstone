from __future__ import annotations

import unittest
from pathlib import Path

from core.validation import ValidationError
from ml.classifier import FamilyRecommender


ROOT = Path(__file__).resolve().parents[1]


class ClassifierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recommender = FamilyRecommender(ROOT / "models" / "evidence_classifier.joblib")

    def test_returns_advisory_top_three(self):
        results = self.recommender.recommend("The access review ticket lists approved user accounts.")
        self.assertEqual(3, len(results))
        self.assertEqual("uncalibrated classification score", results[0]["score_label"])
        self.assertTrue(all("family_name" in row for row in results))

    def test_rejects_empty_text_and_invalid_limit(self):
        with self.assertRaises(ValidationError):
            self.recommender.recommend(" ")
        with self.assertRaises(ValidationError):
            self.recommender.recommend("test", limit=5)


if __name__ == "__main__":
    unittest.main()
