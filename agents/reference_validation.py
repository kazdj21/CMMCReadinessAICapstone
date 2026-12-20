"""Mechanically check structured identifiers quoted in an agent response."""
from __future__ import annotations

import re
from typing import Any

from core.regulatory import RegulatoryCorpus
from core.validation import ValidationError
from core.workspace import WorkspaceService


REQUIREMENT_PATTERN = re.compile(r"\b(?:AC|AT|AU|CM|IA|IR|MA|MP|PS|PE|RA|CA|SC|SI)\.L2-\d+\.\d+\.\d+\b")
OBJECTIVE_PATTERN = re.compile(r"\b(?:AC|AT|AU|CM|IA|IR|MA|MP|PS|PE|RA|CA|SC|SI)\.L2-\d+\.\d+\.\d+\[[a-z]\]")
UUID_PATTERN = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")


def validate_response_references(text: str, corpus: RegulatoryCorpus,
                                 workspace: WorkspaceService) -> dict[str, Any]:
    """Check ID existence/relationships; deliberately do not judge relevance."""
    objective_ids = sorted(set(OBJECTIVE_PATTERN.findall(text)))
    # Exclude objectives from the requirement-only list to report each once.
    requirement_ids = sorted(set(REQUIREMENT_PATTERN.findall(text)) -
                             {identifier.rsplit("[", 1)[0] for identifier in objective_ids})
    identifiers = {"requirements": [], "objectives": [], "workspace_records": [], "unknown": []}
    for identifier in requirement_ids:
        try:
            corpus.get_requirement(identifier)
            identifiers["requirements"].append(identifier)
        except ValidationError:
            identifiers["unknown"].append(identifier)
    for identifier in objective_ids:
        try:
            corpus.get_objective(identifier)
            identifiers["objectives"].append(identifier)
        except ValidationError:
            identifiers["unknown"].append(identifier)

    snapshot = workspace.snapshot()
    valid_workspace_ids = {row.get(key) for category, key in
                           (("assets", "asset_id"), ("evidence", "evidence_id"), ("mappings", "mapping_id"))
                           for row in snapshot.get(category, [])}
    for identifier in sorted(set(UUID_PATTERN.findall(text))):
        if identifier in valid_workspace_ids:
            identifiers["workspace_records"].append(identifier)
        else:
            identifiers["unknown"].append(identifier)
    identifiers["unknown"] = sorted(set(identifiers["unknown"]))
    identifiers["validity_scope"] = "Identifier existence/relationship only; does not establish semantic relevance or objective satisfaction."
    return identifiers
