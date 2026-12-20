"""Read-only deterministic access to the pinned reference CSV corpus.

This module intentionally uses exact identifiers and simple text matching;
model recommendations must never limit which reference rows can be searched.
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from .validation import ValidationError


FAMILIES = {
    "AC": "Access Control", "AT": "Awareness and Training",
    "AU": "Audit and Accountability", "CM": "Configuration Management",
    "IA": "Identification and Authentication", "IR": "Incident Response",
    "MA": "Maintenance", "MP": "Media Protection", "PS": "Personnel Security",
    "PE": "Physical Protection", "RA": "Risk Assessment", "CA": "Security Assessment",
    "SC": "System and Communications Protection", "SI": "System and Information Integrity",
}


class RegulatoryCorpus:
    FILES = ("requirements", "assessment_objectives", "assessment_objects",
             "implementation_examples", "assessment_considerations")

    def __init__(self, directory: str | Path):
        """Load the reference tables once and reject broken relationships early."""
        self.directory = Path(directory)
        self.tables = {name: self._read(name) for name in self.FILES}
        self.requirements = {r["requirement_id"]: r for r in self.tables["requirements"]}
        self.objectives = {r["objective_id"]: r for r in self.tables["assessment_objectives"]}
        self._validate_integrity()

    def _read(self, name: str) -> list[dict[str, str]]:
        path = self.directory / f"{name}.csv"
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))

    def _validate_integrity(self) -> None:
        """Check core keys and parent links before exposing corpus lookups."""
        if len(self.requirements) != len(self.tables["requirements"]):
            raise ValidationError("duplicate requirement identifiers in corpus")
        if len(self.objectives) != len(self.tables["assessment_objectives"]):
            raise ValidationError("duplicate objective identifiers in corpus")
        for objective in self.objectives.values():
            parent = self.requirements.get(objective["requirement_id"])
            if parent is None or not objective["objective_id"].startswith(parent["requirement_id"] + "["):
                raise ValidationError(f"invalid parent relationship for {objective['objective_id']}")
            if objective["domain"] != parent["domain"]:
                raise ValidationError(f"family mismatch for {objective['objective_id']}")
        for table in self.tables.values():
            for row in table:
                if row.get("requirement_id") not in self.requirements:
                    raise ValidationError(f"orphan requirement reference: {row.get('requirement_id')}")

    def list_families(self) -> list[dict[str, str]]:
        """Return the full pinned set of 14 security families."""
        return [{"domain": code, "name": name} for code, name in FAMILIES.items()]

    def get_requirement(self, identifier: str) -> dict[str, Any]:
        row = self.requirements.get(identifier)
        if row is None:
            raise ValidationError(f"unknown requirement identifier: {identifier}")
        return self.requirement_details(identifier)

    def get_objective(self, identifier: str) -> dict[str, str]:
        row = self.objectives.get(identifier)
        if row is None:
            raise ValidationError(f"unknown objective identifier: {identifier}")
        return row

    def requirement_details(self, identifier: str) -> dict[str, Any]:
        """Collect all reference rows for one validated requirement ID."""
        req = self.requirements.get(identifier)
        if req is None:
            raise ValidationError(f"unknown requirement identifier: {identifier}")
        return {"requirement": req,
                "objectives": [r for r in self.tables["assessment_objectives"] if r["requirement_id"] == identifier],
                "assessment_objects": [r for r in self.tables["assessment_objects"] if r["requirement_id"] == identifier],
                "implementation_examples": [r for r in self.tables["implementation_examples"] if r["requirement_id"] == identifier],
                "assessment_considerations": [r for r in self.tables["assessment_considerations"] if r["requirement_id"] == identifier]}

    def search(self, query: str, family: str | None = None, limit: int = 25) -> list[dict[str, str]]:
        """Find requirements containing every query term in indexed fields.

        Search is case-insensitive and deterministic. A family filter is
        optional; no classifier output is implicitly applied here.
        """
        if not isinstance(query, str) or not query.strip():
            raise ValidationError("query must be nonempty text")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValidationError("limit must be between 1 and 100")
        if family is not None and family not in FAMILIES:
            raise ValidationError(f"unknown family: {family}")
        # AND matching keeps results explainable and avoids ranking guesses.
        terms = query.casefold().split()
        matches = []
        for row in self.tables["requirements"]:
            if family and row["domain"] != family:
                continue
            text = " ".join([row["requirement_id"], row["nist_id"], row["title"], row["requirement_text"], row["domain"]]).casefold()
            if all(term in text for term in terms):
                matches.append(row)
        return matches[:limit]
