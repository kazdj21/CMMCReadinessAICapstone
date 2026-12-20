"""Small wholly fictional demonstration workspaces.

These records are illustrative scenarios only, not real organizations or
evidence of measured maturity or compliance.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import json
from uuid import uuid5, NAMESPACE_URL

from .storage import EMPTY_WORKSPACE


def _id(value: str) -> str:
    """Use stable fixture identifiers so references survive regeneration."""
    return str(uuid5(NAMESPACE_URL, "crai-fixture:" + value))


FIXTURES = {
    "organization_a": {
        "organization": {"organization_id": _id("org-a"), "name": "Pacific Shield Engineering LLC",
            "industry": "Defense construction", "description": "Fictional demonstration organization; documentation is incomplete.",
            "assessment_boundary": "Fictional corporate business systems and managed Windows endpoints; boundary requires review.",
            "target_baseline": "CMMC Level 2 v2.13 / NIST SP 800-171 Revision 2 (reference baseline)",
            "employee_count": 35, "technology_environment": "Microsoft 365 and Windows endpoints"},
        "assets": [{"asset_id": _id("asset-a1"), "name": "Managed Windows endpoint fleet", "type": "Endpoint", "description": "Fictional managed staff endpoints.", "proposed_category": "CUI Asset", "scope_justification": "Scenario assumption: users access project information.", "review_status": "proposed"}],
        "evidence": [{"evidence_id": _id("evidence-a1"), "title": "Quarterly account review procedure", "description": "The organization reports quarterly administrative account reviews and removal of unnecessary privileged permissions.", "evidence_type": "Procedure", "asset_ids": [_id("asset-a1")], "collection_date": "2026-01-15", "source_reference": "Fictional procedure record PS-PROC-04", "notes": "Scenario data; not verified."}],
        "mappings": []},
    "organization_b": {
        "organization": {"organization_id": _id("org-b"), "name": "Meridian Industrial Systems LLC", "industry": "Industrial manufacturing", "description": "Fictional scenario with inconsistent documentation.", "assessment_boundary": "Manufacturing business IT and selected operational technology; boundary unresolved.", "target_baseline": "CMMC Level 2 v2.13 / NIST SP 800-171 Revision 2 (reference baseline)", "employee_count": 75, "technology_environment": "Windows, Linux, and operational technology"},
        "assets": [{"asset_id": _id("asset-b1"), "name": "Production control workstation", "type": "Workstation", "description": "Fictional workstation with uncertain boundary status.", "proposed_category": "Specialized Asset", "scope_justification": "Requires assessment-boundary clarification.", "review_status": "proposed"}], "evidence": [], "mappings": []},
    "organization_c": {
        "organization": {"organization_id": _id("org-c"), "name": "Sentinel Technical Services LLC", "industry": "Defense subcontracting", "description": "Fictional sparse-documentation scenario with unresolved statements.", "assessment_boundary": "Cloud business applications; included data and service responsibilities need clarification.", "target_baseline": "CMMC Level 2 v2.13 / NIST SP 800-171 Revision 2 (reference baseline)", "employee_count": 12, "technology_environment": "Cloud-based business applications"},
        "assets": [], "evidence": [
            {"evidence_id": _id("evidence-c1"), "title": "Remote access MFA statement", "description": "All remote employees are required to use MFA.", "evidence_type": "Reported statement", "asset_ids": [], "collection_date": "2026-02-01", "source_reference": "Fictional interview note A", "notes": "Unverified scenario statement."},
            {"evidence_id": _id("evidence-c2"), "title": "Remote access exception statement", "description": "Several remote employees are exempt from the MFA policy.", "evidence_type": "Reported statement", "asset_ids": [], "collection_date": "2026-02-02", "source_reference": "Fictional interview note B", "notes": "Conflicts with another fictional statement."}], "mappings": []},
}


def load_fixture(name: str) -> dict:
    """Return a deep-copied workspace so callers cannot mutate the templates."""
    if name not in FIXTURES:
        raise KeyError(f"unknown fixture: {name}")
    result = deepcopy(EMPTY_WORKSPACE)
    result.update(deepcopy(FIXTURES[name]))
    return result


def write_fixtures(directory: str | Path) -> None:
    """Write human-readable fixture snapshots for reproducible demos/tests."""
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    for name in FIXTURES:
        (root / f"{name}.json").write_text(json.dumps(load_fixture(name), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
