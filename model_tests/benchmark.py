"""Run the manually curated evidence recommender benchmark and report top-k metrics."""
from __future__ import annotations

import csv
from pathlib import Path
from statistics import mean

from core.regulatory import FAMILIES, RegulatoryCorpus
from ml.classifier import FamilyRecommender
from ml.objective_ranker import rank_objectives


ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "model_tests" / "benchmark_cases_adjudicated.csv"


def load_cases() -> list[dict[str, str]]:
    with CASES.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def evaluate() -> dict:
    cases = load_cases()
    corpus = RegulatoryCorpus(ROOT / "data" / "regulatory")
    family_model = FamilyRecommender(ROOT / "models" / "evidence_classifier.joblib")
    family_hits, family_precision, family_recall = [], [], []
    objective_recall, objective_precision = [], []
    family_negative_suggestions = objective_negative_suggestions = 0
    details = []
    for case in cases:
        expected_families = set(filter(None, case["reference_families"].split("|")))
        expected_objectives = set(filter(None, case["reference_objectives"].split("|")))
        family_results = family_model.recommend(case["narrative"], limit=3)
        objective_results = rank_objectives(case["narrative"], corpus, limit=10)
        predicted_families = {row["family"] for row in family_results}
        predicted_objectives_5 = {row["objective_id"] for row in objective_results[:5]}
        predicted_objectives_10 = {row["objective_id"] for row in objective_results}
        if expected_families:
            overlap = expected_families & predicted_families
            family_hits.append(bool(overlap))
            family_precision.append(len(overlap) / len(predicted_families))
            family_recall.append(len(overlap) / len(expected_families))
        else:
            family_negative_suggestions += bool(predicted_families)
        if expected_objectives:
            overlap_5 = expected_objectives & predicted_objectives_5
            objective_recall.append(len(overlap_5) / len(expected_objectives))
            objective_precision.append(len(overlap_5) / len(predicted_objectives_5) if predicted_objectives_5 else 0.0)
        else:
            objective_negative_suggestions += bool(predicted_objectives_10)
        details.append({"case_id": case["case_id"], "title": case["title"],
                        "reference_families": sorted(expected_families),
                        "top3_families": [row["family"] for row in family_results],
                        "family_hit": bool(expected_families & predicted_families) if expected_families else None,
                        "reference_objectives": sorted(expected_objectives),
                        "top5_objectives": [row["objective_id"] for row in objective_results[:5]],
                        "objective_recall_at_5": (len(expected_objectives & predicted_objectives_5) / len(expected_objectives)
                                                  if expected_objectives else None)})
    n_labeled = len(family_hits)
    n_obj = len(objective_recall)
    return {
        "case_count": len(cases), "family_labeled_cases": n_labeled,
        "family_top3_hit_rate": mean(family_hits) if family_hits else 0.0,
        "family_precision_at_3": mean(family_precision) if family_precision else 0.0,
        "family_recall_at_3": mean(family_recall) if family_recall else 0.0,
        "objective_labeled_cases": n_obj,
        "objective_precision_at_5": mean(objective_precision) if objective_precision else 0.0,
        "objective_recall_at_5": mean(objective_recall) if objective_recall else 0.0,
        "no_mapping_cases": sum(not case["reference_families"].strip() and not case["reference_objectives"].strip() for case in cases),
        "family_suggestion_rate_on_no_mapping_cases": family_negative_suggestions,
        "objective_suggestion_rate_on_no_mapping_cases": objective_negative_suggestions,
        "details": details,
    }


def print_report(result: dict) -> None:
    print(f"Cases: {result['case_count']} (family labels: {result['family_labeled_cases']}; objective labels: {result['objective_labeled_cases']})")
    print(f"Family top-3 hit rate: {result['family_top3_hit_rate']:.3f}")
    print(f"Family precision@3:   {result['family_precision_at_3']:.3f}")
    print(f"Family recall@3:      {result['family_recall_at_3']:.3f}")
    print(f"Objective precision@5:{result['objective_precision_at_5']:.3f}")
    print(f"Objective recall@5:   {result['objective_recall_at_5']:.3f}")
    print(f"No-mapping cases: {result['no_mapping_cases']}; family suggestions on these: {result['family_suggestion_rate_on_no_mapping_cases']}; objective suggestions: {result['objective_suggestion_rate_on_no_mapping_cases']}")
    for row in result["details"]:
        print(f"{row['case_id']} {row['title']}: family hit={row['family_hit']}, objective recall@5={row['objective_recall_at_5']}")


if __name__ == "__main__":
    print_report(evaluate())
