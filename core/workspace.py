"""Validated organization, asset, evidence, and mapping operations.

Pages and agent tools should call this service instead of editing workspace
JSON directly, so validation, review history, and stale-state rules stay shared.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from .regulatory import RegulatoryCorpus
from .storage import EMPTY_WORKSPACE, WorkspaceStore
from .validation import (ASSET_CATEGORIES, MAPPING_STATES, ValidationError,
                         required_text, validate_asset, validate_employee_count,
                         validate_evidence, validate_uuid)


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class WorkspaceService:
    def __init__(self, store: WorkspaceStore, corpus: RegulatoryCorpus):
        self.store = store
        self.corpus = corpus

    def snapshot(self) -> dict[str, Any]:
        return self.store.load()

    def _mutate(self, operation):
        """Apply one operation to a fresh snapshot and persist only on success."""
        data = self.store.load()
        result = operation(data)
        self.store.save(data)
        return result

    def reset(self, fixture: dict[str, Any] | None = None) -> None:
        """Replace workspace with a validated fixture or a clean empty schema."""
        source = fixture if fixture is not None else EMPTY_WORKSPACE
        candidate = {**source, "schema_version": 1}
        candidate.setdefault("recommendations", [])
        candidate.setdefault("review_history", [])
        self._validate_workspace(candidate)
        self.store.save(candidate)

    def _validate_workspace(self, data: dict[str, Any]) -> None:
        """Check cross-record references before a fixture/reset is saved."""
        assets = [validate_asset(a) for a in data["assets"]]
        asset_ids = {a["asset_id"] for a in assets}
        if len(asset_ids) != len(assets):
            raise ValidationError("duplicate asset identifiers")
        evidence = [validate_evidence(e, asset_ids) for e in data["evidence"]]
        evidence_ids = {e["evidence_id"] for e in evidence}
        if len(evidence_ids) != len(evidence):
            raise ValidationError("duplicate evidence identifiers")
        seen = set()
        for mapping in data["mappings"]:
            eid = validate_uuid(mapping.get("evidence_id"), "evidence_id")
            rid = required_text(mapping.get("requirement_id"), "requirement_id")
            oid = required_text(mapping.get("objective_id"), "objective_id")
            if eid not in evidence_ids:
                raise ValidationError("mapping references unknown evidence")
            objective = self.corpus.get_objective(oid)
            if rid not in self.corpus.requirements or objective["requirement_id"] != rid:
                raise ValidationError("mapping requirement/objective relationship is invalid")
            if mapping.get("review_status") not in MAPPING_STATES:
                raise ValidationError("invalid mapping review status")
            pair = (eid, oid)
            if pair in seen:
                raise ValidationError("duplicate evidence/objective mapping")
            seen.add(pair)

    def set_organization(self, organization: dict[str, Any]) -> dict[str, Any]:
        """Validate and replace the active organization's profile fields."""
        item = dict(organization)
        item["organization_id"] = validate_uuid(item.get("organization_id"), "organization_id")
        item["name"] = required_text(item.get("name"), "name")
        for field in ("industry", "description", "assessment_boundary", "target_baseline", "technology_environment"):
            item[field] = str(item.get(field, "")).strip()
        item["employee_count"] = validate_employee_count(item.get("employee_count"))
        item["updated_at"] = now_utc()
        return self._mutate(lambda data: data.__setitem__("organization", item) or item)

    def add_asset(self, record: dict[str, Any]) -> dict[str, Any]:
        """Add an asset with an ID when the caller has not supplied one."""
        item = validate_asset({**record, "asset_id": record.get("asset_id") or str(uuid4())})
        item["created_at"] = now_utc()
        def op(data):
            if any(a["asset_id"] == item["asset_id"] for a in data["assets"]):
                raise ValidationError("duplicate asset identifier")
            data["assets"].append(item)
            return item
        return self._mutate(op)

    def edit_asset(self, asset_id: str, changes: dict[str, Any]) -> dict[str, Any]:
        """Update an existing asset while preserving its identity."""
        def op(data):
            item = next((a for a in data["assets"] if a["asset_id"] == asset_id), None)
            if item is None:
                raise ValidationError("unknown asset identifier")
            updated = validate_asset({**item, **changes, "asset_id": asset_id})
            updated["created_at"] = item.get("created_at", now_utc())
            updated["updated_at"] = now_utc()
            data["assets"][data["assets"].index(item)] = updated
            return updated
        return self._mutate(op)

    def delete_asset(self, asset_id: str) -> None:
        """Refuse deletion if evidence still refers to the asset."""
        def op(data):
            if any(asset_id in e.get("asset_ids", []) for e in data["evidence"]):
                raise ValidationError("cannot delete an asset referenced by evidence")
            before = len(data["assets"])
            data["assets"] = [a for a in data["assets"] if a["asset_id"] != asset_id]
            if before == len(data["assets"]):
                raise ValidationError("unknown asset identifier")
        self._mutate(op)

    def add_evidence(self, record: dict[str, Any]) -> dict[str, Any]:
        """Create a validated evidence record linked only to known assets."""
        def op(data):
            item = validate_evidence({**record, "evidence_id": record.get("evidence_id") or str(uuid4())},
                                     {a["asset_id"] for a in data["assets"]})
            if any(e["evidence_id"] == item["evidence_id"] for e in data["evidence"]):
                raise ValidationError("duplicate evidence identifier")
            item.update(created_at=now_utc(), revision=1)
            data["evidence"].append(item)
            return item
        return self._mutate(op)

    def edit_evidence(self, evidence_id: str, changes: dict[str, Any]) -> dict[str, Any]:
        """Edit evidence and invalidate reviews derived from changed content."""
        # These fields can change the meaning or scope of the evidence record.
        substantive = {"title", "description", "evidence_type", "asset_ids", "collection_date", "source_reference"}
        def op(data):
            item = next((e for e in data["evidence"] if e["evidence_id"] == evidence_id), None)
            if item is None:
                raise ValidationError("unknown evidence identifier")
            updated = validate_evidence({**item, **changes, "evidence_id": evidence_id}, {a["asset_id"] for a in data["assets"]})
            changed = any(updated.get(k) != item.get(k) for k in substantive)
            updated["created_at"] = item.get("created_at", now_utc())
            updated["revision"] = item.get("revision", 1) + (1 if changed else 0)
            if changed:
                # Predictions describe an earlier revision, so discard them.
                data["recommendations"] = [r for r in data["recommendations"] if r.get("evidence_id") != evidence_id]
                for mapping in data["mappings"]:
                    if mapping["evidence_id"] == evidence_id and mapping["review_status"] in {"accepted", "rejected"}:
                        # Keep the prior decision for traceability, then require review again.
                        data["review_history"].append({**mapping, "previous_status": mapping["review_status"], "recorded_at": now_utc(), "reason": "evidence_content_edited"})
                        mapping["review_status"] = "pending"
            data["evidence"][data["evidence"].index(item)] = updated
            return updated
        return self._mutate(op)

    def delete_evidence(self, evidence_id: str) -> None:
        """Delete evidence and its active mappings, retaining review history."""
        def op(data):
            if not any(e["evidence_id"] == evidence_id for e in data["evidence"]):
                raise ValidationError("unknown evidence identifier")
            linked = [m for m in data["mappings"] if m["evidence_id"] == evidence_id]
            for mapping in linked:
                data["review_history"].append({**mapping, "previous_status": mapping["review_status"], "recorded_at": now_utc(), "reason": "evidence_deleted"})
            data["mappings"] = [m for m in data["mappings"] if m["evidence_id"] != evidence_id]
            data["recommendations"] = [r for r in data["recommendations"] if r.get("evidence_id") != evidence_id]
            data["evidence"] = [e for e in data["evidence"] if e["evidence_id"] != evidence_id]
        self._mutate(op)

    def add_mapping(self, evidence_id: str, requirement_id: str, objective_id: str,
                    proposed_by: str = "user", rationale: str = "") -> dict[str, Any]:
        """Create a candidate association; callers cannot set its initial status."""
        def op(data):
            if not any(e["evidence_id"] == evidence_id for e in data["evidence"]):
                raise ValidationError("unknown evidence identifier")
            objective = self.corpus.get_objective(objective_id)
            if requirement_id not in self.corpus.requirements or objective["requirement_id"] != requirement_id:
                raise ValidationError("objective does not belong to specified requirement")
            if any(m["evidence_id"] == evidence_id and m["objective_id"] == objective_id for m in data["mappings"]):
                raise ValidationError("duplicate evidence/objective mapping")
            # Pending is enforced in service code, not left to UI or model choice.
            item = {"mapping_id": str(uuid4()), "evidence_id": evidence_id,
                    "requirement_id": requirement_id, "objective_id": objective_id,
                    "proposed_by": required_text(proposed_by, "proposed_by"),
                    "review_status": "pending", "reviewer_notes": "", "rationale": str(rationale).strip(),
                    "created_at": now_utc(), "updated_at": now_utc()}
            data["mappings"].append(item)
            return item
        return self._mutate(op)

    def review_mapping(self, mapping_id: str, status: str, reviewer_notes: str = "") -> dict[str, Any]:
        """Record a review decision and preserve the prior state when changed."""
        if status not in MAPPING_STATES:
            raise ValidationError("invalid review status")
        def op(data):
            mapping = next((m for m in data["mappings"] if m["mapping_id"] == mapping_id), None)
            if mapping is None:
                raise ValidationError("unknown mapping identifier")
            if mapping["review_status"] != status:
                data["review_history"].append({**mapping, "previous_status": mapping["review_status"], "recorded_at": now_utc()})
            mapping["review_status"] = status
            mapping["reviewer_notes"] = str(reviewer_notes).strip()
            mapping["updated_at"] = now_utc()
            return mapping
        return self._mutate(op)
