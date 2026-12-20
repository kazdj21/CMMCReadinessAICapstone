"""Programmatic behavior checks for CRAI's local family and objective rankers.

These tests validate interfaces, output integrity, ordering, and edge handling.
They are not a benchmark of recommendation quality or generalization.
"""
from __future__ import annotations

import math
from pathlib import Path

import pytest

from core.regulatory import FAMILIES, RegulatoryCorpus
from core.validation import ValidationError
from ml.classifier import FamilyRecommender
from ml.objective_ranker import rank_objectives

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def corpus() -> RegulatoryCorpus:
    return RegulatoryCorpus(ROOT / "data" / "regulatory")


@pytest.fixture(scope="module")
def family_model() -> FamilyRecommender:
    return FamilyRecommender(ROOT / "models" / "evidence_classifier.joblib")


def test_family_model_artifact_has_training_provenance(family_model: FamilyRecommender) -> None:
    assert family_model.metadata["training_records"] > 0
    assert family_model.metadata["family_labels"]


def test_family_recommendation_shape_labels_scores_and_order(family_model: FamilyRecommender) -> None:
    results = family_model.recommend(
        "The access review record lists authorized users and approved account permissions."
    )
    assert len(results) == 3
    assert len({row["family"] for row in results}) == 3
    assert all(row["family"] in FAMILIES for row in results)
    assert all(math.isfinite(row["score"]) and 0 <= row["score"] <= 1 for row in results)
    assert [row["score"] for row in results] == sorted(
        (row["score"] for row in results), reverse=True
    )
    assert all(row["score_label"] == "uncalibrated classification score" for row in results)


def test_family_ranking_is_deterministic(family_model: FamilyRecommender) -> None:
    text = "A system administrator reviews privileged accounts every quarter."
    assert family_model.recommend(text) == family_model.recommend(text)


@pytest.mark.parametrize("text,limit", [(" ", 3), ("valid text", 0), ("valid text", 4), ("valid text", True)])
def test_family_model_rejects_invalid_text_or_limit(
    family_model: FamilyRecommender, text: str, limit: int
) -> None:
    with pytest.raises(ValidationError):
        family_model.recommend(text, limit=limit)


def test_objective_ranker_returns_valid_ordered_corpus_references(corpus: RegulatoryCorpus) -> None:
    results = rank_objectives("Remote access uses multifactor authentication for users.", corpus, limit=5)
    assert 1 <= len(results) <= 5
    assert all(row["objective_id"] in corpus.objectives for row in results)
    assert all(row["requirement_id"] == corpus.objectives[row["objective_id"]]["requirement_id"] for row in results)
    assert all(row["family"] in FAMILIES for row in results)
    assert all(math.isfinite(row["similarity"]) and 0 < row["similarity"] <= 1 for row in results)
    assert [row["similarity"] for row in results] == sorted(
        (row["similarity"] for row in results), reverse=True
    )


def test_objective_ranker_is_deterministic(corpus: RegulatoryCorpus) -> None:
    text = "A security awareness training roster records employee completion dates."
    assert rank_objectives(text, corpus) == rank_objectives(text, corpus)


def test_objective_ranker_returns_no_false_candidates_without_vocabulary_overlap(
    corpus: RegulatoryCorpus,
) -> None:
    assert rank_objectives("qzxv blorf nupk", corpus) == []


@pytest.mark.parametrize("text,limit", [(" ", 10), ("valid text", 0), ("valid text", 321), ("valid text", True)])
def test_objective_ranker_rejects_invalid_text_or_limit(
    corpus: RegulatoryCorpus, text: str, limit: int
) -> None:
    with pytest.raises(ValidationError):
        rank_objectives(text, corpus, limit=limit)
