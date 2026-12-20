"""Validation rules shared by workspace services and future agent tools.

Keeping these checks in one module prevents the UI and agent layer from
quietly accepting different versions of the same workspace record.
"""
from __future__ import annotations

from datetime import date
from typing import Any
from uuid import UUID


ASSET_CATEGORIES = {
    "CUI Asset", "Security Protection Asset", "Contractor Risk Managed Asset",
    "Specialized Asset", "Out-of-Scope Asset",
}
ASSET_REVIEW_STATES = {"proposed", "reviewed"}
EVIDENCE_TYPES = {
    "Policy", "Procedure", "Configuration", "Administrative record",
    "Log or monitoring record", "Training record", "Assessment record",
    "Reported statement", "Other",
}
MAPPING_STATES = {"pending", "accepted", "rejected", "needs_clarification"}


class ValidationError(ValueError):
    """Raised when a record does not satisfy the workspace contract."""


def required_text(value: Any, field: str) -> str:
    """Require useful text and normalize surrounding whitespace."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} must be a nonempty string")
    return value.strip()


def validate_uuid(value: Any, field: str) -> str:
    """Parse an identifier and return its normalized UUID representation."""
    try:
        return str(UUID(str(value)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValidationError(f"{field} must be a valid UUID") from exc


def validate_employee_count(value: Any) -> int | None:
    """Allow an omitted count, otherwise require a positive whole number."""
    if value in (None, ""):
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValidationError("employee_count must be a positive integer or omitted")
    return value


def validate_date(value: Any, field: str = "collection_date") -> str:
    """Accept ISO calendar dates only, avoiding locale-dependent parsing."""
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be an ISO date (YYYY-MM-DD)")
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError as exc:
        raise ValidationError(f"{field} must be an ISO date (YYYY-MM-DD)") from exc


def validate_asset(record: dict[str, Any]) -> dict[str, Any]:
    """Return a normalized asset copy or raise before anything is persisted."""
    item = dict(record)
    item["asset_id"] = validate_uuid(item.get("asset_id"), "asset_id")
    for field in ("name", "type", "description", "scope_justification"):
        item[field] = required_text(item.get(field), field)
    if item.get("proposed_category") not in ASSET_CATEGORIES:
        raise ValidationError("proposed_category is not an allowed scoping category")
    if item.get("review_status") not in ASSET_REVIEW_STATES:
        raise ValidationError("review_status must be proposed or reviewed")
    return item


def validate_evidence(record: dict[str, Any], asset_ids: set[str]) -> dict[str, Any]:
    """Validate evidence fields and ensure every linked asset exists."""
    item = dict(record)
    item["evidence_id"] = validate_uuid(item.get("evidence_id"), "evidence_id")
    item["title"] = required_text(item.get("title"), "title")
    item["description"] = required_text(item.get("description"), "description")
    item["evidence_type"] = required_text(item.get("evidence_type"), "evidence_type")
    if item["evidence_type"] not in EVIDENCE_TYPES:
        raise ValidationError("evidence_type is not allowed")
    ids = item.get("asset_ids", [])
    if not isinstance(ids, list) or any(not isinstance(x, str) for x in ids):
        raise ValidationError("asset_ids must be a list of asset identifiers")
    # Preserve the user's order while removing repeated asset links.
    item["asset_ids"] = list(dict.fromkeys(ids))
    missing = set(item["asset_ids"]) - asset_ids
    if missing:
        raise ValidationError(f"unknown asset identifiers: {sorted(missing)}")
    item["collection_date"] = validate_date(item.get("collection_date"))
    for field in ("source_reference", "notes"):
        value = item.get(field, "")
        if not isinstance(value, str):
            raise ValidationError(f"{field} must be text")
        item[field] = value.strip()
    return item
