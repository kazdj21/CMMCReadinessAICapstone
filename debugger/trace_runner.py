"""Run a real core-service workflow and render an inspectable HTML trace.

Example:
    python -m debugger.trace_runner --description "Quarterly account review"

The workflow uses a temporary workspace and never edits the active user data.
"""
from __future__ import annotations

import argparse
import csv
import json
import time
import webbrowser
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, Callable
from uuid import uuid4

from analytics.readiness import calculate_readiness
from core.fixtures import load_fixture
from core.regulatory import RegulatoryCorpus
from core.storage import WorkspaceStore
from core.workspace import WorkspaceService
from core.validation import ValidationError
from ml.classifier import FamilyRecommender
from reporting.evidence_matrix import build_evidence_matrix
from reporting.readiness_report import build_readiness_pdf
from reporting.ssp_generator import build_ssp_docx
from .viewer import render_viewer


ROOT = Path(__file__).resolve().parents[1]
CORPUS_PATH = ROOT / "data" / "regulatory"


class TraceRecorder:
    """Collect function inputs, outputs, errors, and elapsed time as JSON data."""

    def __init__(self):
        self.events: list[dict[str, Any]] = []

    def run(self, title: str, function_name: str, inputs: Any,
            operation: Callable[[], Any]) -> Any:
        """Execute one actual function and record a success or controlled failure."""
        started = time.perf_counter()
        try:
            output = operation()
            # Service objects stay live for later steps; the viewer receives a
            # small JSON-safe summary instead of Python's internal object.
            display_output = ("Regulatory corpus ready: "
                f"{len(output.requirements)} requirements, "
                f"{len(output.objectives)} objectives, {len(output.list_families())} families"
                if isinstance(output, RegulatoryCorpus) else output)
            event = {"step": len(self.events) + 1, "title": title,
                     "function": function_name, "status": "success",
                     "inputs": inputs, "outputs": display_output, "error": None,
                     "duration_ms": round((time.perf_counter() - started) * 1000, 3)}
            self.events.append(event)
            return output
        except Exception as exc:  # the viewer should show failures, not hide them
            self.events.append({"step": len(self.events) + 1, "title": title,
                               "function": function_name, "status": "error",
                               "inputs": inputs, "outputs": None,
                               "error": {"type": type(exc).__name__, "message": str(exc)},
                               "duration_ms": round((time.perf_counter() - started) * 1000, 3)})
            return None


def run_trace(description: str, query: str, objective_id: str,
              review_status: str = "pending") -> dict[str, Any]:
    """Execute the current end-to-end core workflow in an isolated temp store."""
    recorder = TraceRecorder()
    corpus = recorder.run("Load reference corpus", "RegulatoryCorpus(data/regulatory)",
                          {"path": str(CORPUS_PATH)}, lambda: RegulatoryCorpus(CORPUS_PATH))
    if corpus is None:
        return {"events": recorder.events, "summary": "Corpus could not be loaded."}

    with TemporaryDirectory(prefix="crai_trace_") as scratch:
        store = WorkspaceStore(Path(scratch) / "organization.json")
        service = WorkspaceService(store, corpus)

        # Load a deterministic fictional profile; all later writes stay in temp.
        recorder.run("Initialize temporary fictional workspace", "WorkspaceService.reset",
                     {"fixture": "organization_a", "workspace_path": "temporary directory"},
                     lambda: service.reset(load_fixture("organization_a")))

        evidence_input = {"title": "Trace demo evidence", "description": description,
                          "evidence_type": "Reported statement", "asset_ids": [],
                          "collection_date": date.today().isoformat(),
                          "source_reference": "Debugger command-line input", "notes": "Temporary trace only."}
        evidence = recorder.run("Validate and register evidence", "WorkspaceService.add_evidence",
                                evidence_input, lambda: service.add_evidence(evidence_input))

        recorder.run("Search full regulatory corpus", "RegulatoryCorpus.search",
                     {"query": query, "family": None, "limit": 10},
                     lambda: corpus.search(query, family=None, limit=10))

        model_path = ROOT / "models" / "evidence_classifier.joblib"
        if evidence and model_path.is_file():
            recorder.run("Recommend security families", "FamilyRecommender.recommend",
                {"evidence_id": evidence["evidence_id"], "description": evidence["description"], "limit": 3},
                lambda: FamilyRecommender(model_path).recommend(evidence["description"]))
        else:
            recorder.events.append({"step": len(recorder.events) + 1,
                "title": "Family recommendation (blocked)",
                "function": "FamilyRecommender.recommend",
                "status": "blocked", "inputs": {"evidence_id": evidence.get("evidence_id") if evidence else None},
                "outputs": None,
                "error": {"type": "ModelUnavailable", "message": "No trained local model artifact is available."},
                "duration_ms": 0.0})

        objective = recorder.run("Validate selected objective", "RegulatoryCorpus.get_objective",
                                 {"objective_id": objective_id}, lambda: corpus.get_objective(objective_id))
        if evidence and objective:
            mapping = recorder.run("Create pending mapping", "WorkspaceService.add_mapping",
                {"evidence_id": evidence["evidence_id"], "requirement_id": objective["requirement_id"],
                 "objective_id": objective_id, "proposed_by": "debugger", "rationale": "Trace demonstration"},
                lambda: service.add_mapping(evidence["evidence_id"], objective["requirement_id"],
                                            objective_id, proposed_by="debugger", rationale="Trace demonstration"))
            if mapping and review_status != "pending":
                recorder.run("Apply explicit review action (temporary workspace)", "WorkspaceService.review_mapping",
                    {"mapping_id": mapping["mapping_id"], "status": review_status},
                    lambda: service.review_mapping(mapping["mapping_id"], review_status,
                                                   "Debugger-selected status; temporary data only."))

        snapshot = recorder.run("Reload persisted workspace", "WorkspaceService.snapshot",
                                {"workspace_path": "temporary directory"}, service.snapshot)
        if snapshot is not None:
            # All downstream outputs consume this one reloaded snapshot.
            objectives = corpus.tables["assessment_objectives"]
            metrics = recorder.run("Calculate deterministic metrics", "analytics.calculate_readiness",
                {"evidence_count": len(snapshot["evidence"]), "mapping_count": len(snapshot["mappings"]),
                 "reference_objective_count": len(objectives)},
                lambda: calculate_readiness(snapshot, objectives))
            if metrics is not None:
                recorder.run("Build complete objective matrix", "reporting.build_evidence_matrix",
                    {"reference_objective_count": len(objectives)},
                    lambda: _matrix_summary(snapshot, corpus))
                recorder.run("Generate draft readiness PDF", "reporting.build_readiness_pdf",
                    {"metric_source": "same workspace snapshot"},
                    lambda: {"bytes": len(build_readiness_pdf(snapshot, metrics)),
                             "status": "draft; human review required"})
                recorder.run("Generate draft SSP DOCX", "reporting.build_ssp_docx",
                    {"selected_requirement_ids": ["AC.L2-3.1.1"]},
                    lambda: {"bytes": len(build_ssp_docx(snapshot, corpus, ["AC.L2-3.1.1"])),
                             "status": "draft; human review required"})

    successful = sum(event["status"] == "success" for event in recorder.events)
    errors = sum(event["status"] == "error" for event in recorder.events)
    blocked = sum(event["status"] == "blocked" for event in recorder.events)
    return {"events": recorder.events,
            "summary": f"{successful} steps succeeded, {errors} failed, {blocked} blocked. Temporary workspace removed after trace."}


def _matrix_summary(snapshot: dict[str, Any], corpus: RegulatoryCorpus) -> dict[str, int]:
    """Return concise counts instead of embedding a full matrix into the trace."""
    contents = build_evidence_matrix(snapshot, corpus)
    rows = list(csv.DictReader(contents.splitlines()))
    return {"csv_data_rows": len(rows),
            "unmapped_objective_count": sum(row["review_status"] == "unmapped" for row in rows)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Visualize a CRAI core-service trace")
    parser.add_argument("--description", default="Quarterly administrative account reviews are recorded.")
    parser.add_argument("--query", default="account access")
    parser.add_argument("--objective-id", default="AC.L2-3.1.1[a]")
    parser.add_argument("--review-status", choices=("pending", "accepted", "rejected", "needs_clarification"), default="pending")
    parser.add_argument("--output", default="outputs/debugger/trace.html")
    parser.add_argument("--open", action="store_true", help="Open the generated HTML in the default browser")
    args = parser.parse_args()

    trace = run_trace(args.description, args.query, args.objective_id, args.review_status)
    target = ROOT / args.output
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_viewer(trace), encoding="utf-8")
    print(f"Trace viewer: {target}")
    print(trace["summary"])
    if args.open:
        webbrowser.open(target.resolve().as_uri())


if __name__ == "__main__":
    main()
