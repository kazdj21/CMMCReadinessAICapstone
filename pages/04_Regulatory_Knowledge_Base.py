"""Read-only browser and search over the full pinned regulatory corpus."""
import streamlit as st

from core.ui_services import get_corpus, get_workspace_service
from core.validation import ValidationError


def main():
    st.header("Regulatory Knowledge Base")
    st.caption("Pinned reference baseline: CMMC Level 2 Assessment Guide v2.13 and NIST SP 800-171 Revision 2.")
    corpus = get_corpus(); workspace = get_workspace_service().snapshot()
    families = corpus.list_families()
    with st.expander("Browse all 14 security families", expanded=False):
        st.dataframe(families, width="stretch", hide_index=True)

    query = st.text_input("Search by requirement ID, NIST ID, title, or requirement wording")
    family_code = st.selectbox("Optional family filter", ["All families"] + [f["domain"] for f in families])
    if query.strip():
        matches = corpus.search(query, family=None if family_code == "All families" else family_code, limit=100)
        if matches:
            options = {f"{row['requirement_id']} — {row['title']}": row for row in matches}
            selected = st.selectbox("Matching requirements", list(options))
            req = options[selected]
            details = corpus.requirement_details(req["requirement_id"])
            st.subheader(f"{req['requirement_id']} — {req['title']}")
            st.write(req["requirement_text"])
            st.caption(f"Source: {req['source_id']} · PDF pages {req['pdf_page_start']}–{req['pdf_page_end']} · printed pages {req['printed_page_start']}–{req['printed_page_end']}")
            st.markdown("#### Assessment objectives")
            st.dataframe([{k: row[k] for k in ("objective_id", "objective_text", "pdf_page_start")}
                          for row in details["objectives"]], width="stretch", hide_index=True)
            with st.expander("Assessment methods and objects"):
                st.dataframe([{k: row[k] for k in ("method", "object_text", "pdf_page_start")}
                              for row in details["assessment_objects"]], width="stretch", hide_index=True)
            with st.expander("Implementation examples"):
                st.dataframe([{k: row[k] for k in ("example_text", "explicit_objective_ids", "pdf_page_start")}
                              for row in details["implementation_examples"]], width="stretch", hide_index=True)
            with st.expander("Assessment considerations"):
                st.dataframe([{k: row[k] for k in ("consideration_text", "explicit_objective_ids", "pdf_page_start")}
                              for row in details["assessment_considerations"]], width="stretch", hide_index=True)
            links = [m for m in workspace["mappings"] if m["requirement_id"] == req["requirement_id"]]
            st.markdown("#### Workspace mappings for this requirement")
            if links:
                evidence_by_id = {e["evidence_id"]: e for e in workspace["evidence"]}
                st.dataframe([{**m, "evidence_title": evidence_by_id.get(m["evidence_id"], {}).get("title", "")}
                              for m in links], width="stretch", hide_index=True)
            else:
                st.info("No workspace evidence mappings are recorded for this requirement.")
        else:
            st.info("No matches. Search remains available across every family and requirement.")
    else:
        st.info(f"The reference corpus contains {len(corpus.requirements)} requirements and {len(corpus.objectives)} objectives. Enter an identifier or keyword to investigate.")


main()
