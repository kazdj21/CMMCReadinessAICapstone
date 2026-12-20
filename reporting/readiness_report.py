"""Generate a deterministic draft PDF from one workspace and metrics snapshot."""
from __future__ import annotations

from datetime import date
from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from analytics.visualization import save_family_coverage_chart


def build_readiness_pdf(workspace: dict[str, Any], metrics: dict[str, Any],
                        generated_on: date | None = None) -> bytes:
    """Return a draft PDF with statistics supplied by the shared analytics result."""
    day = generated_on or date.today()
    org = workspace.get("organization", {})
    styles = getSampleStyleSheet()
    story = [Paragraph("Preliminary Readiness Preparation Report", styles["Title"]),
             Paragraph("ACADEMIC PROTOTYPE — DRAFT FOR HUMAN REVIEW", styles["Heading2"]),
             Spacer(1, 8),
             Paragraph(f"Generated: {day.isoformat()}", styles["Normal"]),
             Paragraph(f"Organization: {org.get('name', 'Not specified')}", styles["Normal"]),
             Paragraph(f"Industry: {org.get('industry', 'Not specified')}", styles["Normal"]),
             Paragraph(f"Reference baseline: CMMC Level 2 Assessment Guide v2.13 (September 2024); NIST SP 800-171 Revision 2.", styles["Normal"]),
             Paragraph(f"Assessment boundary (organization-reported): {org.get('assessment_boundary', 'Not specified')}", styles["Normal"]),
             Paragraph(f"Technology environment (organization-reported): {org.get('technology_environment', 'Not specified')}", styles["Normal"]),
             Spacer(1, 10)]
    values = [
        ["Indicator", "Value"],
        ["Reference assessment objectives", str(metrics["reference_objective_count"])],
        ["Registered assets / evidence", f"{metrics['registered_asset_count']} / {metrics['registered_evidence_count']}"],
        ["Reviewed evidence coverage", f"{metrics['reviewed_evidence_coverage_percent']:.3f}%"],
        ["Candidate evidence coverage", f"{metrics['candidate_evidence_coverage_percent']:.3f}%"],
        ["Objectives without accepted associations", str(metrics["objectives_without_accepted_evidence_count"])],
        ["Pending / needs clarification", f"{metrics['pending_mapping_count']} / {metrics['needs_clarification_mapping_count']}"],
        ["Unmapped evidence records", str(len(metrics["unmapped_evidence_ids"]))],
        ["Current-state rejection rate", "N/A" if metrics["mapping_rejection_rate"] is None else f"{100*metrics['mapping_rejection_rate']:.1f}%"],
    ]
    table = Table(values, colWidths=[300, 170], repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17324D")),
                               ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                               ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B7C3D0")),
                               ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F8")]),
                               ("PADDING", (0, 0), (-1, -1), 6)]))
    story.extend([table, Spacer(1, 12), Paragraph("Coverage by security family", styles["Heading2"])])
    family_rows = [["Family", "Objectives", "Accepted", "Coverage"]]
    for code, family in metrics["by_family"].items():
        family_rows.append([code, str(family["objective_count"]), str(family["accepted_objective_count"]),
                            f"{family['reviewed_coverage_percent']:.1f}%"])
    family_table = Table(family_rows, colWidths=[90, 100, 100, 100], repeatRows=1)
    family_table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCE8F0")),
                                      ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#B7C3D0")),
                                      ("PADDING", (0, 0), (-1, -1), 4)]))
    story.extend([family_table, Spacer(1, 10), Paragraph("Inventory summary", styles["Heading2"])])
    inventory_rows = [["Evidence type", "Count"]] + [[kind, str(count)] for kind, count in metrics["evidence_type_counts"].items()]
    inventory_rows += [["Asset category — " + kind, str(count)] for kind, count in metrics["asset_category_counts"].items()]
    if len(inventory_rows) > 1:
        story.append(Table(inventory_rows, colWidths=[300, 170], repeatRows=1,
                           style=TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#B7C3D0")), ("PADDING", (0, 0), (-1, -1), 4)])))
    # Render the chart in a short-lived memory buffer, avoiding output-file coupling.
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory(prefix="crai_chart_") as temp:
        chart = save_family_coverage_chart(metrics, Path(temp) / "coverage.png")
        story.append(Image(str(chart), width=480, height=310))
        story.append(Paragraph("Uncovered objectives are documentation/investigation gaps in the full reference corpus; they are not confirmed implementation failures.", styles["BodyText"]))
        story.append(Spacer(1, 8))
        story.append(Paragraph("Objectives without accepted evidence associations", styles["Heading2"]))
        for objective in metrics["uncovered_objectives"]:
            story.append(Paragraph(f"{objective['objective_id']} — {objective['objective_text']}", styles["BodyText"]))
        unresolved = [mapping for mapping in workspace.get("mappings", [])
                      if mapping.get("review_status") == "needs_clarification" or mapping.get("reviewer_notes")]
        story.append(Paragraph("Unresolved review items", styles["Heading2"]))
        if unresolved:
            for mapping in unresolved:
                story.append(Paragraph(f"{mapping['objective_id']} / {mapping['evidence_id']} — {mapping.get('review_status')}: {mapping.get('reviewer_notes', '')}", styles["BodyText"]))
        else:
            story.append(Paragraph("No unresolved review notes are recorded in this workspace snapshot.", styles["BodyText"]))
        story.append(Spacer(1, 8))
        story.append(Paragraph("Limitations", styles["Heading2"]))
        story.append(Paragraph("These descriptive indicators use the complete pinned objective corpus and do not determine contract applicability or constitute an official CMMC score. Accepted mapping means a human reviewer considers an association relevant; it does not establish objective satisfaction. The reference baseline is historical and applicability must be reviewed independently.", styles["BodyText"]))
        story.append(Paragraph("Draft report. Requires professional and organizational review. This prototype is not an assessment or certification authority.", styles["Italic"]))
        buffer = BytesIO()
        SimpleDocTemplate(buffer, pagesize=letter, title="Preliminary Readiness Preparation Report").build(story)
    return buffer.getvalue()
