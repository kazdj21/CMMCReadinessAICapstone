"""Restricted smolagents tools that call CRAI's validated application services."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable

from smolagents import tool

from analytics.readiness import calculate_readiness
from core.regulatory import FAMILIES, RegulatoryCorpus
from core.validation import ValidationError, required_text
from ml.objective_ranker import rank_objectives
from core.workspace import WorkspaceService
from ml.classifier import FamilyRecommender

from .logging import ExecutionLogger


class ComplianceToolbox:
    """Validate agent inputs and delegate all reads/writes to shared services."""

    def __init__(self, corpus: RegulatoryCorpus, workspace: WorkspaceService,
                 recommender: FamilyRecommender | None, logger: ExecutionLogger):
        self.corpus = corpus
        self.workspace = workspace
        self.recommender = recommender
        self.logger = logger

    def _execute(self, name: str, arguments: dict[str, Any], operation: Callable[[], Any]) -> Any:
        """Time and log each service call while preserving controlled errors."""
        started = time.perf_counter()
        try:
            result = operation()
        except Exception as exc:
            self.logger.record_tool(name, arguments, "error", (time.perf_counter() - started) * 1000,
                                    error=f"{type(exc).__name__}: {exc}")
            raise
        self.logger.record_tool(name, arguments, "success", (time.perf_counter() - started) * 1000,
                                result=result)
        return result

    @staticmethod
    def _bounded_limit(limit: int, maximum: int = 100) -> int:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= maximum:
            raise ValidationError(f"limit must be between 1 and {maximum}")
        return limit

    def get_organization_context(self) -> dict[str, Any]:
        """Return registered organization data and explicit missing context."""
        def operation():
            data = self.workspace.snapshot()
            org = data.get("organization", {})
            fields = ("name", "industry", "assessment_boundary", "target_baseline", "technology_environment")
            return {"organization": org, "missing_context": [field for field in fields if not org.get(field)],
                    "asset_count": len(data["assets"]), "evidence_count": len(data["evidence"]),
                    "scope_summary": [{"asset_id": row["asset_id"], "name": row["name"],
                                       "category": row["proposed_category"], "review_status": row["review_status"]}
                                      for row in data["assets"][:30]]}
        return self._execute("get_organization_context", {}, operation)

    def get_assets(self, category: str = "", review_status: str = "", limit: int = 25) -> dict[str, Any]:
        """Return a bounded asset list, optionally filtered by category/status."""
        args = {"category": category, "review_status": review_status, "limit": limit}
        def operation():
            count = self._bounded_limit(limit)
            if category and category not in {"CUI Asset", "Security Protection Asset", "Contractor Risk Managed Asset", "Specialized Asset", "Out-of-Scope Asset"}:
                raise ValidationError("unknown asset category")
            if review_status and review_status not in {"proposed", "reviewed"}:
                raise ValidationError("invalid asset review status")
            rows = self.workspace.snapshot()["assets"]
            rows = [row for row in rows if (not category or row.get("proposed_category") == category)
                    and (not review_status or row.get("review_status") == review_status)]
            return {"count": len(rows), "assets": rows[:count]}
        return self._execute("get_assets", args, operation)

    def get_evidence(self, evidence_id: str = "", evidence_type: str = "", limit: int = 25) -> dict[str, Any]:
        """Return registered evidence by exact ID or bounded optional type filter."""
        args = {"evidence_id": evidence_id, "evidence_type": evidence_type, "limit": limit}
        def operation():
            count = self._bounded_limit(limit)
            rows = self.workspace.snapshot()["evidence"]
            if evidence_id:
                target = next((row for row in rows if row["evidence_id"] == evidence_id), None)
                if target is None:
                    raise ValidationError("unknown evidence identifier")
                rows = [target]
            if evidence_type:
                rows = [row for row in rows if row.get("evidence_type") == evidence_type]
            return {"count": len(rows), "evidence": rows[:count]}
        return self._execute("get_evidence", args, operation)

    def recommend_families(self, evidence_id: str) -> dict[str, Any]:
        """Run the locally trained classifier on a registered evidence description."""
        args = {"evidence_id": evidence_id}
        def operation():
            target = next((row for row in self.workspace.snapshot()["evidence"] if row["evidence_id"] == evidence_id), None)
            if target is None:
                raise ValidationError("unknown evidence identifier")
            if self.recommender is None:
                return {"evidence_id": evidence_id, "available": False,
                        "message": "Local family model is unavailable; investigate all families using regulatory search."}
            return {"evidence_id": evidence_id, "available": True,
                    "evidence_revision": target.get("revision", 1),
                    "ranked_families": self.recommender.recommend(target["description"]),
                    "suggested_objectives": rank_objectives(target["description"], self.corpus),
                    "warning": "Advisory family and objective suggestions only. Family scores are uncalibrated; objective ranks use lexical TF-IDF similarity. Neither establishes applicability, evidence sufficiency, or compliance."}
        return self._execute("recommend_families", args, operation)

    def search_requirements(self, query: str, family: str = "", limit: int = 10) -> dict[str, Any]:
        """Search the complete corpus; filter only when a family is explicitly named."""
        args = {"query": query, "family": family, "limit": limit}
        def operation():
            count = self._bounded_limit(limit)
            if family and family not in FAMILIES:
                raise ValidationError("unknown family")
            rows = self.corpus.search(query, family or None, count)
            return {"count": len(rows), "requirements": rows,
                    "search_scope": f"family {family}" if family else "complete 14-family corpus"}
        return self._execute("search_requirements", args, operation)

    def get_requirement_details(self, requirement_id: str) -> dict[str, Any]:
        """Return one validated requirement with objectives, methods, examples, and sources."""
        return self._execute("get_requirement_details", {"requirement_id": requirement_id},
                             lambda: self.corpus.requirement_details(required_text(requirement_id, "requirement_id")))

    def get_evidence_mappings(self, evidence_id: str = "", requirement_id: str = "",
                              objective_id: str = "", limit: int = 50) -> dict[str, Any]:
        """Return bounded existing evidence associations and review states."""
        args = {"evidence_id": evidence_id, "requirement_id": requirement_id,
                "objective_id": objective_id, "limit": limit}
        def operation():
            count = self._bounded_limit(limit)
            snapshot = self.workspace.snapshot()
            if evidence_id and not any(row["evidence_id"] == evidence_id for row in snapshot["evidence"]):
                raise ValidationError("unknown evidence identifier")
            if requirement_id and requirement_id not in self.corpus.requirements:
                raise ValidationError("unknown requirement identifier")
            if objective_id:
                objective = self.corpus.get_objective(objective_id)
                if requirement_id and objective["requirement_id"] != requirement_id:
                    raise ValidationError("objective does not belong to requirement")
            rows = snapshot["mappings"]
            rows = [row for row in rows if (not evidence_id or row["evidence_id"] == evidence_id)
                    and (not requirement_id or row["requirement_id"] == requirement_id)
                    and (not objective_id or row["objective_id"] == objective_id)]
            return {"count": len(rows), "mappings": rows[:count]}
        return self._execute("get_evidence_mappings", args, operation)

    def propose_mapping(self, evidence_id: str, requirement_id: str, objective_id: str,
                        rationale: str) -> dict[str, Any]:
        """Stage a validated association; the only possible initial state is pending."""
        args = {"evidence_id": evidence_id, "requirement_id": requirement_id,
                "objective_id": objective_id, "rationale": rationale}
        def operation():
            rationale_text = required_text(rationale, "rationale")
            if len(rationale_text) > 1000:
                raise ValidationError("rationale must be at most 1000 characters")
            # WorkspaceService rechecks evidence/objective links and duplicate pairs.
            mapping = self.workspace.add_mapping(evidence_id, requirement_id, objective_id,
                                                 proposed_by="agent", rationale=rationale_text)
            return {"mapping": mapping,
                    "notice": "Created as pending. A human reviewer must decide whether the association is relevant."}
        return self._execute("propose_mapping", args, operation)

    def get_readiness_metrics(self, family: str = "") -> dict[str, Any]:
        """Calculate readiness preparation metrics deterministically from current state."""
        args = {"family": family}
        def operation():
            if family and family not in FAMILIES:
                raise ValidationError("unknown family")
            metrics = calculate_readiness(self.workspace.snapshot(), self.corpus.tables["assessment_objectives"])
            keys = ("reference_objective_count", "registered_evidence_count", "registered_asset_count",
                    "mapping_count", "accepted_mapping_count", "pending_mapping_count",
                    "rejected_mapping_count", "needs_clarification_mapping_count",
                    "accepted_objective_count", "pending_objective_count",
                    "objectives_without_accepted_evidence_count", "mapping_rejection_rate",
                    "mapping_rejection_rate_basis", "reviewed_evidence_coverage_percent",
                    "candidate_evidence_coverage_percent")
            result = {key: metrics[key] for key in keys}
            result["unmapped_evidence_count"] = len(metrics["unmapped_evidence_ids"])
            result["evidence_age_days"] = metrics["evidence_age_days"]
            if family:
                result["family"] = family
                result["family_metrics"] = {key: value for key, value in metrics["by_family"][family].items()
                                            if key != "uncovered_objectives"}
            else:
                result["by_family"] = {key: {k: v for k, v in value.items() if k != "uncovered_objectives"}
                                       for key, value in metrics["by_family"].items()}
            result["interpretation"] = "Documentation association indicators only; not an applicability decision, compliance score, or certification result."
            return result
        return self._execute("get_readiness_metrics", args, operation)

    def get_unresolved_objectives(self, family: str = "", limit: int = 20) -> dict[str, Any]:
        """List objectives without accepted links as investigation gaps, never failures."""
        args = {"family": family, "limit": limit}
        def operation():
            count = self._bounded_limit(limit)
            if family and family not in FAMILIES:
                raise ValidationError("unknown family")
            snapshot = self.workspace.snapshot()
            metrics = calculate_readiness(snapshot, self.corpus.tables["assessment_objectives"])
            rows = metrics["uncovered_objectives"]
            if family:
                rows = [row for row in rows if row["domain"] == family]
            evidence_by_requirement = {}
            for mapping in snapshot["mappings"]:
                if mapping.get("review_status") == "accepted":
                    continue
                evidence_by_requirement.setdefault(mapping["requirement_id"], []).append({
                    "evidence_id": mapping["evidence_id"], "objective_id": mapping["objective_id"],
                    "review_status": mapping["review_status"]})
            result = []
            for objective in rows[:count]:
                requirement_id = objective["requirement_id"]
                considerations = [row for row in self.corpus.tables["assessment_considerations"]
                                  if row["requirement_id"] == requirement_id
                                  and (not row.get("explicit_objective_ids")
                                       or objective["objective_id"] in row["explicit_objective_ids"].split("|"))]
                result.append({"objective": objective,
                               "requirement_title": self.corpus.requirements[requirement_id]["title"],
                               "related_considerations": considerations[:5],
                               "unaccepted_associations_for_requirement": evidence_by_requirement.get(requirement_id, [])[:10]})
            return {"count_returned": len(result), "total_unresolved_in_filter": len(rows),
                    "items": result,
                    "notice": "Investigation/documentation gaps, not confirmed implementation failures."}
        return self._execute("get_unresolved_objectives", args, operation)


def build_tools(services: ComplianceToolbox) -> list:
    """Build the ten explicit tool schemas exposed to the ToolCallingAgent."""
    def encoded(value: Any) -> str:
        return json.dumps(value, ensure_ascii=False, default=str)

    @tool
    def get_organization_context() -> str:
        """Get the active fictional organization profile, boundary, assets, and missing context."""
        return encoded(services.get_organization_context())

    @tool
    def get_assets(category: str = "", review_status: str = "", limit: int = 25) -> str:
        """List registered assets, optionally filtered by category or proposed/reviewed state.

        Args:
            category: Optional exact asset category; empty means all categories.
            review_status: Optional proposed or reviewed state; empty means either.
            limit: Maximum number of returned assets, from 1 to 100.
        """
        return encoded(services.get_assets(category, review_status, limit))

    @tool
    def get_evidence(evidence_id: str = "", evidence_type: str = "", limit: int = 25) -> str:
        """Get registered evidence by exact evidence ID or optional evidence type.

        Args:
            evidence_id: Exact evidence ID to retrieve; empty means use the type filter.
            evidence_type: Optional evidence type filter.
            limit: Maximum number of returned records, from 1 to 100.
        """
        return encoded(services.get_evidence(evidence_id, evidence_type, limit))

    @tool
    def recommend_families(evidence_id: str) -> str:
        """Run the local advisory classifier on a registered evidence record.

        Args:
            evidence_id: Exact ID of an evidence record already registered in CRAI.
        """
        return encoded(services.recommend_families(evidence_id))

    @tool
    def search_requirements(query: str, family: str = "", limit: int = 10) -> str:
        """Search all requirements or an explicitly selected family in the full corpus.

        Args:
            query: Nonempty keyword phrase or canonical identifier to search.
            family: Optional family code; empty searches all 14 families.
            limit: Maximum number of results, from 1 to 100.
        """
        return encoded(services.search_requirements(query, family, limit))

    @tool
    def get_requirement_details(requirement_id: str) -> str:
        """Get a validated requirement, objectives, assessment objects, examples, and considerations.

        Args:
            requirement_id: Canonical identifier such as AC.L2-3.1.1.
        """
        return encoded(services.get_requirement_details(requirement_id))

    @tool
    def get_evidence_mappings(evidence_id: str = "", requirement_id: str = "",
                              objective_id: str = "", limit: int = 50) -> str:
        """List mappings filtered by evidence, requirement, or objective identifier.

        Args:
            evidence_id: Optional exact registered evidence ID.
            requirement_id: Optional canonical requirement ID.
            objective_id: Optional canonical fully qualified objective ID.
            limit: Maximum number of returned mappings, from 1 to 100.
        """
        return encoded(services.get_evidence_mappings(evidence_id, requirement_id, objective_id, limit))

    @tool
    def propose_mapping(evidence_id: str, requirement_id: str, objective_id: str, rationale: str) -> str:
        """Propose an association that is always pending human review.

        Args:
            evidence_id: Exact registered evidence ID.
            requirement_id: Canonical parent requirement ID.
            objective_id: Canonical fully qualified objective ID belonging to that requirement.
            rationale: Brief explanation of why a reviewer should investigate this link.
        """
        return encoded(services.propose_mapping(evidence_id, requirement_id, objective_id, rationale))

    @tool
    def get_readiness_metrics(family: str = "") -> str:
        """Calculate deterministic documentation coverage and review metrics.

        Args:
            family: Optional family code; empty returns system-wide metrics.
        """
        return encoded(services.get_readiness_metrics(family))

    @tool
    def get_unresolved_objectives(family: str = "", limit: int = 20) -> str:
        """List objectives without accepted links as investigation gaps, not failures.

        Args:
            family: Optional family code; empty searches the complete corpus.
            limit: Maximum objectives returned, from 1 to 100.
        """
        return encoded(services.get_unresolved_objectives(family, limit))

    return [get_organization_context, get_assets, get_evidence, recommend_families,
            search_requirements, get_requirement_details, get_evidence_mappings,
            propose_mapping, get_readiness_metrics, get_unresolved_objectives]
