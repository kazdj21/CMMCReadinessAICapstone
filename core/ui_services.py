"""Cached factories shared by Streamlit pages."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from core.regulatory import RegulatoryCorpus
from core.storage import WorkspaceStore
from core.workspace import WorkspaceService


ROOT = Path(__file__).resolve().parents[1]


@st.cache_resource
def get_corpus() -> RegulatoryCorpus:
    """Load and validate read-only regulatory tables once per app process."""
    return RegulatoryCorpus(ROOT / "data" / "regulatory")


@st.cache_resource
def get_workspace_service() -> WorkspaceService:
    """Return the shared single-active-workspace service."""
    return WorkspaceService(WorkspaceStore(ROOT / "data" / "workspace" / "organization.json"), get_corpus())


def reset_transient_state() -> None:
    """Clear page-local chat, recommendations, and selections after workspace switch."""
    for key in ("assistant_messages", "selected_evidence_id", "last_recommendation",
                "assistant_agent", "assistant_trace", "report_pdf", "report_csv", "report_docx"):
        st.session_state.pop(key, None)
