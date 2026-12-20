"""Generate deterministic, evidence-grounded draft SSP narrative templates."""
from __future__ import annotations

from io import BytesIO
from typing import Any

from docx import Document


def build_ssp_docx(workspace: dict[str, Any], corpus,
                   requirement_ids: list[str] | None = None) -> bytes:
    """Return a DOCX for selected requirements using only stored records.

    This is a draft worksheet: it does not invent implementation details or
    claim that an objective is satisfied.
    """
    evidence = {row["evidence_id"]: row for row in workspace.get("evidence", [])}
    mappings: dict[str, list[dict[str, Any]]] = {}
    for mapping in workspace.get("mappings", []):
        mappings.setdefault(mapping["objective_id"], []).append(mapping)
    selected = requirement_ids or sorted(corpus.requirements)
    doc = Document()
    doc.add_heading("Draft System Security Plan Narrative Worksheet", 0)
    doc.add_paragraph("ACADEMIC PROTOTYPE — DRAFT FOR HUMAN REVIEW")
    org_name = workspace.get("organization", {}).get("name", "Organization not specified")
    doc.add_paragraph(f"Organization: {org_name}")
    doc.add_paragraph("Reference baseline: CMMC Level 2 Assessment Guide v2.13 / NIST SP 800-171 Revision 2.")
    doc.add_paragraph("A mapping or report does not establish objective satisfaction, compliance, or certification.")

    for requirement_id in selected:
        details = corpus.requirement_details(requirement_id)
        req = details["requirement"]
        doc.add_heading(f"{requirement_id} — {req['title']}", level=1)
        doc.add_paragraph(req["requirement_text"])
        doc.add_paragraph(f"Source: {req['source_id']}, PDF page {req['pdf_page_start']}.")
        for objective in details["objectives"]:
            doc.add_heading(objective["objective_id"], level=2)
            doc.add_paragraph(objective["objective_text"])
            links = mappings.get(objective["objective_id"], [])
            accepted = [m for m in links if m["review_status"] == "accepted"]
            pending = [m for m in links if m["review_status"] in {"pending", "needs_clarification"}]
            rejected = [m for m in links if m["review_status"] == "rejected"]
            if accepted:
                doc.add_paragraph("Reported information from accepted evidence associations:")
                for mapping in accepted:
                    record = evidence.get(mapping["evidence_id"], {})
                    doc.add_paragraph(f"{record.get('description', '[description unavailable]')} (evidence {mapping['evidence_id']}; reviewer accepted relevance only)", style="List Bullet")
                    if mapping.get("reviewer_notes"):
                        doc.add_paragraph(f"Reviewer note: {mapping['reviewer_notes']}")
            else:
                doc.add_paragraph("No accepted evidence association is recorded for this objective.")
            if pending:
                doc.add_paragraph("Pending or clarification evidence:")
                for mapping in pending:
                    record = evidence.get(mapping["evidence_id"], {})
                    doc.add_paragraph(f"{record.get('title', '[title unavailable]')} — {mapping['review_status']} — {mapping['evidence_id']}", style="List Bullet")
            if rejected:
                doc.add_paragraph("Rejected associations are excluded from reported implementation support.")
            doc.add_paragraph("Unresolved questions: [Reviewer to document scope, implementation details, and corroborating records.]", style="Intense Quote")
            doc.add_paragraph("Limitations: Relevance review does not establish implementation or objective satisfaction.")

    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
