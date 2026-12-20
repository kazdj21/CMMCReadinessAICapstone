"""Workspace-wide deterministic readiness preparation dashboard."""
import pandas as pd
import streamlit as st

from analytics.readiness import calculate_readiness
from analytics.visualization import save_family_coverage_chart, save_mapping_state_chart
from core.ui_services import ROOT, get_corpus, get_workspace_service


def main():
    st.header("Readiness preparation dashboard")
    st.caption("Coverage describes reviewed evidence associations against all reference objectives; it is not a compliance score.")
    corpus = get_corpus(); workspace = get_workspace_service().snapshot()
    metrics = calculate_readiness(workspace, corpus.tables["assessment_objectives"])

    columns = st.columns(4)
    columns[0].metric("Requirements", len(corpus.requirements))
    columns[1].metric("Reference objectives", metrics["reference_objective_count"])
    columns[2].metric("Registered evidence", metrics["registered_evidence_count"])
    columns[3].metric("Registered assets", metrics["registered_asset_count"])
    columns = st.columns(4)
    columns[0].metric("Reviewed evidence coverage", f"{metrics['reviewed_evidence_coverage_percent']:.3f}%")
    columns[1].metric("Candidate evidence coverage", f"{metrics['candidate_evidence_coverage_percent']:.3f}%")
    columns[2].metric("Pending / clarification", f"{metrics['pending_mapping_count']} / {metrics['needs_clarification_mapping_count']}")
    columns[3].metric("Uncovered objectives", metrics["objectives_without_accepted_evidence_count"])

    left, right = st.columns(2)
    with left:
        st.subheader("Reviewed coverage by family")
        if not metrics["registered_evidence_count"]:
            st.info("Register fictional evidence and review objective mappings to populate this chart.")
        with st.spinner("Preparing chart…"):
            path = save_family_coverage_chart(metrics, ROOT / "outputs" / "dashboard_family_coverage.png")
        st.image(str(path), width="stretch")
    with right:
        st.subheader("Mapping review states")
        st.bar_chart(pd.Series(metrics["mapping_status_counts"], name="Mappings"))
        st.caption("Rejected-only associations do not count as active evidence coverage.")

    st.subheader("Evidence inventory by type")
    if metrics["evidence_type_counts"]:
        st.bar_chart(pd.Series(metrics["evidence_type_counts"], name="Evidence records"))
    else:
        st.info("No evidence records yet.")

    st.subheader("Objectives without accepted associations")
    gaps = [{"Family": code, "Objective count": len(item["uncovered_objectives"]),
             "Objective IDs": ", ".join(row["objective_id"] for row in item["uncovered_objectives"][:8])}
            for code, item in metrics["by_family"].items()]
    st.dataframe(pd.DataFrame(gaps), width="stretch", hide_index=True)
    st.caption("Uncovered objectives are documentation/investigation gaps, not confirmed implementation failures.")


main()
