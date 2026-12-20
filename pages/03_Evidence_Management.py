"""Evidence entry, advisory family recommendations, objective mapping review."""
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

from core.ui_services import ROOT, get_corpus, get_workspace_service
from core.validation import ValidationError, EVIDENCE_TYPES
from ml.classifier import FamilyRecommender
from ml.objective_ranker import rank_objectives


def main():
    st.header("Evidence Management")
    st.caption("Evidence descriptions are user-reported metadata. A relevant association does not verify implementation.")
    service = get_workspace_service(); corpus = get_corpus(); workspace = service.snapshot()
    assets = workspace["assets"]
    asset_names = {a["asset_id"]: a["name"] for a in assets}

    with st.form("evidence_register"):
        title = st.text_input("Evidence title")
        description = st.text_area("Description (required)", height=120)
        evidence_type = st.selectbox("Evidence type", sorted(EVIDENCE_TYPES))
        selected_assets = st.multiselect("Associated assets", list(asset_names), format_func=lambda key: asset_names[key])
        collection_date = st.date_input("Collection date", value=date.today())
        source_reference = st.text_input("Source reference (optional)")
        notes = st.text_area("Notes")
        submitted = st.form_submit_button("Register evidence")
    if submitted:
        try:
            record = service.add_evidence({"title": title, "description": description,
                "evidence_type": evidence_type, "asset_ids": selected_assets,
                "collection_date": collection_date.isoformat(), "source_reference": source_reference, "notes": notes})
            st.success(f"Evidence registered: {record['evidence_id']}"); st.rerun()
        except ValidationError as exc:
            st.error(str(exc))

    workspace = service.snapshot(); evidence = workspace["evidence"]
    st.subheader("Registered evidence")
    query = st.text_input("Filter by title or description")
    filtered = [e for e in evidence if query.casefold() in (e["title"] + " " + e["description"]).casefold()]
    st.dataframe([{k: e.get(k) for k in ("evidence_id", "title", "evidence_type", "collection_date", "revision")}
                  for e in filtered], width="stretch", hide_index=True)
    if not evidence:
        st.info("No evidence yet. Register a fictional description to begin the workflow.")
        return

    evidence_by_id = {e["evidence_id"]: e for e in evidence}
    chosen = st.selectbox("Evidence to investigate", list(evidence_by_id), format_func=lambda key: f"{evidence_by_id[key]['title']} — {key[:8]}")
    record = evidence_by_id[chosen]
    with st.expander("Evidence details and edit"):
        st.write(record["description"])
        with st.form("evidence_edit"):
            edit_title = st.text_input("Edit title", record["title"])
            edit_description = st.text_area("Edit description", record["description"])
            edit_type = st.selectbox("Edit evidence type", sorted(EVIDENCE_TYPES), index=sorted(EVIDENCE_TYPES).index(record["evidence_type"]))
            edit_assets = st.multiselect("Edit asset links", list(asset_names), default=record["asset_ids"], format_func=lambda key: asset_names[key])
            edit_date = st.date_input("Edit collection date", value=date.fromisoformat(record["collection_date"]), key="edit_collection_date")
            edit_source = st.text_input("Edit source reference", record.get("source_reference", ""))
            edit_notes = st.text_area("Edit notes", record.get("notes", ""))
            save_evidence = st.form_submit_button("Save evidence changes")
        if save_evidence:
            try:
                updated = service.edit_evidence(chosen, {"title": edit_title, "description": edit_description,
                    "evidence_type": edit_type, "asset_ids": edit_assets, "collection_date": edit_date.isoformat(),
                    "source_reference": edit_source, "notes": edit_notes})
                st.success(f"Saved revision {updated['revision']}. Substantive changes return reviewed mappings to pending."); st.rerun()
            except ValidationError as exc: st.error(str(exc))
        confirm = st.checkbox("I understand deletion removes active mappings but preserves their history.")
        if st.button("Delete evidence", disabled=not confirm):
            try:
                service.delete_evidence(chosen); st.success("Evidence and active links deleted."); st.rerun()
            except ValidationError as exc: st.error(str(exc))

    st.subheader("AI family recommendation")
    st.caption("Advisory only. Recommendations do not restrict the full regulatory search below.")
    if st.button("Recommend up to three families"):
        try:
            recommender = FamilyRecommender(ROOT / "models" / "evidence_classifier.joblib")
            result = recommender.recommend(record["description"])
            st.session_state["last_recommendation"] = {"evidence_id": chosen, "items": result}
        except (FileNotFoundError, ValidationError) as exc:
            st.error(f"Recommendation unavailable: {exc}")
    recommendation = st.session_state.get("last_recommendation", {})
    if recommendation.get("evidence_id") == chosen:
        st.dataframe(pd.DataFrame(recommendation["items"]), width="stretch", hide_index=True)

    st.subheader("Suggested assessment objectives")
    st.caption("Automatically ranked by lexical similarity to the narrative and parent requirement. Suggestions are candidates for review, not decisions that an objective applies or is satisfied.")
    objective_suggestions = rank_objectives(record["description"], corpus)
    st.dataframe(pd.DataFrame(objective_suggestions), width="stretch", hide_index=True)
    if objective_suggestions:
        objective_options = {row["objective_id"]: row for row in objective_suggestions}
        selected_suggestion = st.selectbox("Choose a suggested objective to propose",
            list(objective_options), format_func=lambda key: f"{key} — {objective_options[key]['objective_text']}")
        suggested_rationale = st.text_area("Why might this objective relate?", key="suggested_objective_rationale")
        if st.button("Create pending mapping from suggestion", key="create_suggested_mapping"):
            try:
                row = objective_options[selected_suggestion]
                mapping = service.add_mapping(chosen, row["requirement_id"], row["objective_id"],
                                              proposed_by="user", rationale=suggested_rationale)
                st.success(f"Pending mapping created: {mapping['mapping_id']}"); st.rerun()
            except ValidationError as exc:
                st.error(str(exc))

    st.subheader("Investigate any requirement or objective")
    search_query = st.text_input("Search all requirements", key="evidence_reg_search")
    results = corpus.search(search_query, limit=30) if search_query.strip() else []
    if results:
        options = {f"{r['requirement_id']} — {r['title']}": r for r in results}
        chosen_label = st.selectbox("Requirement", list(options))
        requirement = options[chosen_label]
        details = corpus.requirement_details(requirement["requirement_id"])
        objective_labels = {f"{o['objective_id']} — {o['objective_text']}": o for o in details["objectives"]}
        selected_objective = st.selectbox("Assessment objective", list(objective_labels))
        rationale = st.text_area("Why might this evidence relate? (proposal rationale)")
        if st.button("Create pending mapping"):
            try:
                mapping = service.add_mapping(chosen, requirement["requirement_id"],
                    objective_labels[selected_objective]["objective_id"], proposed_by="user", rationale=rationale)
                st.success(f"Pending mapping created: {mapping['mapping_id']}"); st.rerun()
            except ValidationError as exc: st.error(str(exc))
    elif search_query.strip():
        st.info("No requirement matched. Search the full corpus with different terms; family suggestions do not limit this search.")

    st.subheader("Mapping review")
    mappings = [m for m in workspace["mappings"] if m["evidence_id"] == chosen]
    if mappings:
        st.dataframe([{**m, "evidence_title": record["title"]} for m in mappings], width="stretch", hide_index=True)
        mapping_ids = {m["mapping_id"]: m for m in mappings}
        mapping_id = st.selectbox("Mapping to review", list(mapping_ids), format_func=lambda key: f"{mapping_ids[key]['objective_id']} — {mapping_ids[key]['review_status']}")
        status = st.selectbox("Human review decision", ["pending", "accepted", "rejected", "needs_clarification"], key="mapping_review_status")
        reviewer_notes = st.text_area("Reviewer notes")
        if st.button("Save human review decision"):
            try:
                service.review_mapping(mapping_id, status, reviewer_notes)
                st.success("Review saved. Acceptance records relevance only, not satisfaction."); st.rerun()
            except ValidationError as exc: st.error(str(exc))
    else:
        st.info("No mappings for the selected evidence record.")


main()
