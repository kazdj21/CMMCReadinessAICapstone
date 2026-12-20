"""Deterministic evidence documentation coverage and review summaries."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from typing import Any, Iterable


ACTIVE_STATES = {"accepted", "pending", "needs_clarification"}


def calculate_readiness(workspace: dict[str, Any], objectives: Iterable[dict[str, Any]],
                        as_of: date | None = None) -> dict[str, Any]:
    """Calculate reproducible preparation metrics over the complete objective set.

    The denominator is the supplied full reference corpus. These indicators
    measure documentation associations, not contract applicability or compliance.
    """
    objective_rows = list(objectives)
    objective_ids = {row["objective_id"] for row in objective_rows}
    mappings = workspace.get("mappings", [])
    evidence = workspace.get("evidence", [])
    assets = workspace.get("assets", [])
    statuses = Counter(row.get("review_status") for row in mappings)

    # Distinct objective sets prevent multiple evidence links inflating coverage.
    accepted_by_obj: dict[str, list[dict[str, Any]]] = defaultdict(list)
    pending_objectives: set[str] = set()
    associated_evidence: set[str] = set()
    for mapping in mappings:
        objective_id = mapping.get("objective_id")
        if objective_id not in objective_ids:
            continue
        if mapping.get("review_status") == "accepted":
            accepted_by_obj[objective_id].append(mapping)
            associated_evidence.add(mapping.get("evidence_id"))
        elif mapping.get("review_status") in {"pending", "needs_clarification"}:
            pending_objectives.add(objective_id)
            associated_evidence.add(mapping.get("evidence_id"))

    accepted_ids = set(accepted_by_obj)
    denominator = len(objective_rows)
    gaps = [row for row in objective_rows if row["objective_id"] not in accepted_ids]
    reviewed_coverage = (100 * len(accepted_ids) / denominator) if denominator else 0.0
    candidate_coverage = (100 * len(pending_objectives) / denominator) if denominator else 0.0
    decided = statuses["accepted"] + statuses["rejected"]
    rejection_rate = statuses["rejected"] / decided if decided else None

    by_family = {}
    for domain in sorted({row.get("domain", "") for row in objective_rows}):
        family_objectives = [row for row in objective_rows if row.get("domain") == domain]
        family_ids = {row["objective_id"] for row in family_objectives}
        covered = family_ids & accepted_ids
        by_family[domain] = {"objective_count": len(family_ids),
                             "accepted_objective_count": len(covered),
                             "reviewed_coverage_percent": 100 * len(covered) / len(family_ids) if family_ids else 0.0,
                             "uncovered_objectives": [row for row in family_objectives if row["objective_id"] not in accepted_ids]}

    evidence_ids = {row.get("evidence_id") for row in evidence}
    # Rejected-only links do not make evidence actively associated.
    unmapped_evidence = sorted(evidence_ids - associated_evidence)
    today = as_of or date.today()
    age_days = []
    for record in evidence:
        try:
            age = (today - date.fromisoformat(record["collection_date"])).days
            if age >= 0:
                age_days.append(age)
        except (KeyError, TypeError, ValueError):
            continue

    return {
        "reference_objective_count": denominator,
        "registered_evidence_count": len(evidence),
        "registered_asset_count": len(assets),
        "mapping_count": len(mappings),
        "accepted_mapping_count": statuses["accepted"],
        "pending_mapping_count": statuses["pending"],
        "rejected_mapping_count": statuses["rejected"],
        "needs_clarification_mapping_count": statuses["needs_clarification"],
        "accepted_objective_count": len(accepted_ids),
        "pending_objective_count": len(pending_objectives),
        "objectives_without_accepted_evidence_count": len(gaps),
        "reviewed_evidence_coverage_percent": reviewed_coverage,
        "candidate_evidence_coverage_percent": candidate_coverage,
        "mapping_rejection_rate": rejection_rate,
        "mapping_rejection_rate_basis": "Current mapping states: rejected / (accepted + rejected); historical review transitions are excluded.",
        "unmapped_evidence_ids": unmapped_evidence,
        "evidence_type_counts": dict(sorted(Counter(row.get("evidence_type", "Unknown") for row in evidence).items())),
        "asset_category_counts": dict(sorted(Counter(row.get("proposed_category", "Unknown") for row in assets).items())),
        "mapping_status_counts": {state: statuses[state] for state in ("accepted", "pending", "rejected", "needs_clarification")},
        "evidence_age_days": {"n": len(age_days), "mean": sum(age_days) / len(age_days) if age_days else None,
                              "oldest_days": max(age_days) if age_days else None},
        "by_family": by_family,
        "uncovered_objectives": gaps,
    }
