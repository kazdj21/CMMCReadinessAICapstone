"""Integrity and behavior checks for the human-reviewed recommender benchmark."""
from core.regulatory import FAMILIES, RegulatoryCorpus
from model_tests.benchmark import evaluate, load_cases, ROOT


def test_benchmark_labels_reference_valid_families_and_objectives() -> None:
    corpus = RegulatoryCorpus(ROOT / "data" / "regulatory")
    cases = load_cases()
    assert len(cases) >= 10
    for case in cases:
        families = set(filter(None, case["reference_families"].split("|")))
        objectives = set(filter(None, case["reference_objectives"].split("|")))
        assert families <= set(FAMILIES)
        assert objectives <= set(corpus.objectives)
        assert all(corpus.objectives[oid]["domain"] in families for oid in objectives)


def test_models_run_over_every_benchmark_case() -> None:
    report = evaluate()
    assert report["case_count"] == len(load_cases())
    assert report["family_labeled_cases"] > 0
    assert report["objective_labeled_cases"] > 0
    assert report["no_mapping_cases"] > 0
