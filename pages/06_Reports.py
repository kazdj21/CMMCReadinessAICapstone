"""Explicit user-triggered draft report generation and downloads."""
from datetime import date
import hashlib
import json
import hashlib
import json

import streamlit as st

from analytics.readiness import calculate_readiness
from core.ui_services import get_corpus, get_workspace_service
from reporting.evidence_matrix import build_evidence_matrix
from reporting.readiness_report import build_readiness_pdf
from reporting.ssp_generator import build_ssp_docx


def main():
    st.header("Reports")
    st.caption("Generated documents are preliminary drafts using the current saved workspace. No report establishes compliance or certification.")
    corpus = get_corpus(); workspace = get_workspace_service().snapshot()
    metrics = calculate_readiness(workspace, corpus.tables["assessment_objectives"])
    # Keep previously generated download bytes from an older workspace from appearing current.
    snapshot_hash = hashlib.sha256(json.dumps(workspace, sort_keys=True).encode("utf-8")).hexdigest()
    if st.session_state.get("report_snapshot_hash") not in (None, snapshot_hash):
        for key in ("report_pdf", "report_csv", "report_docx"):
            st.session_state.pop(key, None)
    st.session_state["report_snapshot_hash"] = snapshot_hash
    # Keep previously generated download bytes from an older workspace from appearing current.
    snapshot_hash = hashlib.sha256(json.dumps(workspace, sort_keys=True).encode("utf-8")).hexdigest()
    if st.session_state.get("report_snapshot_hash") not in (None, snapshot_hash):
        for key in ("report_pdf", "report_csv", "report_docx"):
            st.session_state.pop(key, None)
    st.session_state["report_snapshot_hash"] = snapshot_hash

    st.subheader("Preliminary Readiness Report — PDF")
    if st.button("Generate readiness PDF"):
        st.session_state["report_pdf"] = build_readiness_pdf(workspace, metrics)
        st.session_state["report_pdf_name"] = workspace.get("organization", {}).get("name", "CRAI").replace(" ", "_")
    if st.session_state.get("report_pdf"):
        st.download_button("Download draft PDF", st.session_state["report_pdf"],
            file_name=f"{st.session_state.get('report_pdf_name','CRAI')}_readiness_draft.pdf", mime="application/pdf")

    st.subheader("Evidence Mapping Matrix — CSV")
    if st.button("Generate complete objective matrix"):
        st.session_state["report_csv"] = build_evidence_matrix(workspace, corpus)
    if st.session_state.get("report_csv"):
        st.download_button("Download CSV matrix", st.session_state["report_csv"],
            file_name="crai_evidence_mapping_matrix.csv", mime="text/csv")

    st.subheader("Draft SSP Narratives — DOCX")
    family = st.selectbox("Select security family", ["All"] + sorted({r["domain"] for r in corpus.tables["requirements"]}))
    requirement_rows = [r for r in corpus.tables["requirements"] if family == "All" or r["domain"] == family]
    selected_ids = st.multiselect("Select requirements", [r["requirement_id"] for r in requirement_rows],
                                  default=[r["requirement_id"] for r in requirement_rows[:1]])
    if st.button("Generate selected draft narratives"):
        if not selected_ids:
            st.error("Select at least one requirement.")
        else:
            st.session_state["report_docx"] = build_ssp_docx(workspace, corpus, selected_ids)
    if st.session_state.get("report_docx"):
        st.download_button("Download draft SSP DOCX", st.session_state["report_docx"],
            file_name="crai_draft_ssp_narratives.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")


main()
