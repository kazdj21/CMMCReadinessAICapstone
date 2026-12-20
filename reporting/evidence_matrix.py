"""CSV evidence-to-objective matrix, including objectives with no mapping."""
from __future__ import annotations

import csv
import io
from typing import Any


def build_evidence_matrix(workspace: dict[str, Any], corpus) -> str:
    """Return deterministic CSV text with one row per objective/mapping pair."""
    evidence = {row["evidence_id"]: row for row in workspace.get("evidence", [])}
    mappings_by_objective: dict[str, list[dict[str, Any]]] = {}
    for mapping in workspace.get("mappings", []):
        mappings_by_objective.setdefault(mapping["objective_id"], []).append(mapping)

    stream = io.StringIO(newline="")
    columns = ("requirement_id", "objective_id", "domain", "evidence_id",
               "evidence_title", "review_status", "reviewer_notes")
    writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    # Sort by the canonical objective ID and then evidence ID for reproducibility.
    for objective in sorted(corpus.tables["assessment_objectives"], key=lambda row: row["objective_id"]):
        mappings = sorted(mappings_by_objective.get(objective["objective_id"], []),
                          key=lambda row: row.get("evidence_id", ""))
        if not mappings:
            writer.writerow({"requirement_id": objective["requirement_id"],
                             "objective_id": objective["objective_id"], "domain": objective["domain"],
                             "evidence_id": "", "evidence_title": "", "review_status": "unmapped",
                             "reviewer_notes": ""})
            continue
        for mapping in mappings:
            record = evidence.get(mapping["evidence_id"], {})
            writer.writerow({"requirement_id": objective["requirement_id"],
                             "objective_id": objective["objective_id"], "domain": objective["domain"],
                             "evidence_id": mapping["evidence_id"], "evidence_title": record.get("title", ""),
                             "review_status": mapping["review_status"],
                             "reviewer_notes": mapping.get("reviewer_notes", "")})
    return stream.getvalue()
