"""Organization profile, asset inventory, and fictional workspace controls."""
import streamlit as st
from uuid import uuid4

from core.fixtures import FIXTURES, load_fixture
from core.ui_services import get_workspace_service, reset_transient_state
from core.validation import ValidationError, ASSET_CATEGORIES


def main():
    st.header("Organization & Scope")
    service = get_workspace_service(); workspace = service.snapshot()
    org = workspace.get("organization", {})

    st.subheader("Organization profile")
    with st.form("organization_profile"):
        name = st.text_input("Organization name", org.get("name", ""))
        industry = st.text_input("Industry", org.get("industry", ""))
        description = st.text_area("Organization description", org.get("description", ""))
        boundary = st.text_area("Assessment boundary (organization-reported)", org.get("assessment_boundary", ""))
        baseline = st.text_input("Reference baseline", org.get("target_baseline", "CMMC Level 2 v2.13 / NIST SP 800-171 Revision 2"))
        employee = st.number_input("Employee count (optional)", min_value=0, step=1, value=int(org.get("employee_count") or 0))
        technology = st.text_area("Technology environment", org.get("technology_environment", ""))
        submitted = st.form_submit_button("Save organization profile")
    if submitted:
        try:
            service.set_organization({"organization_id": org.get("organization_id") or str(uuid4()),
                "name": name, "industry": industry, "description": description,
                "assessment_boundary": boundary, "target_baseline": baseline,
                "employee_count": employee or None, "technology_environment": technology})
            st.success("Organization profile saved."); st.rerun()
        except ValidationError as exc:
            st.error(str(exc))

    st.divider(); st.subheader("Asset inventory")
    with st.form("asset_add"):
        asset_name = st.text_input("Asset name")
        asset_type = st.text_input("Asset type")
        asset_description = st.text_area("Asset description")
        category = st.selectbox("Proposed category", sorted(ASSET_CATEGORIES))
        justification = st.text_area("Scope justification")
        review_state = st.selectbox("Categorization review state", ["proposed", "reviewed"])
        add_asset = st.form_submit_button("Add asset")
    if add_asset:
        try:
            service.add_asset({"name": asset_name, "type": asset_type, "description": asset_description,
                               "proposed_category": category, "scope_justification": justification,
                               "review_status": review_state})
            st.success("Asset added."); st.rerun()
        except ValidationError as exc:
            st.error(str(exc))

    workspace = service.snapshot()
    if workspace["assets"]:
        st.dataframe([{k: asset.get(k) for k in ("name", "type", "proposed_category", "review_status", "scope_justification")}
                       for asset in workspace["assets"]], width="stretch", hide_index=True)
        asset_ids = {a["asset_id"]: a["name"] for a in workspace["assets"]}
        chosen = st.selectbox("Asset to edit", list(asset_ids), format_func=lambda key: asset_ids[key], key="asset_edit_id")
        asset = next(a for a in workspace["assets"] if a["asset_id"] == chosen)
        with st.form("asset_edit"):
            edit_name = st.text_input("Edit name", asset["name"])
            edit_type = st.text_input("Edit type", asset["type"])
            edit_description = st.text_area("Edit description", asset["description"])
            edit_category = st.selectbox("Edit proposed category", sorted(ASSET_CATEGORIES), index=sorted(ASSET_CATEGORIES).index(asset["proposed_category"]))
            edit_justification = st.text_area("Edit scope justification", asset["scope_justification"])
            edit_status = st.selectbox("Edit categorization state", ["proposed", "reviewed"], index=["proposed", "reviewed"].index(asset["review_status"]))
            save_asset = st.form_submit_button("Save asset changes")
        if save_asset:
            try:
                service.edit_asset(chosen, {"name": edit_name, "type": edit_type, "description": edit_description,
                    "proposed_category": edit_category, "scope_justification": edit_justification, "review_status": edit_status})
                st.success("Asset updated."); st.rerun()
            except ValidationError as exc: st.error(str(exc))
        confirm_delete = st.checkbox("I understand deleting a linked asset is blocked.")
        if st.button("Delete selected asset", disabled=not confirm_delete):
            try:
                service.delete_asset(chosen); st.success("Asset deleted."); st.rerun()
            except ValidationError as exc: st.error(str(exc))
    else:
        st.info("No assets registered yet.")

    st.divider(); st.subheader("Fictional workspaces")
    fixture_name = st.selectbox("Choose fixture", list(FIXTURES), format_func=lambda name: load_fixture(name)["organization"]["name"])
    replace = st.checkbox("I understand this replaces the active local workspace.")
    if st.button("Load selected fictional workspace", disabled=not replace):
        try:
            service.reset(load_fixture(fixture_name)); reset_transient_state()
            st.success("Fictional workspace loaded; transient chat and selections cleared."); st.rerun()
        except ValidationError as exc:
            st.error(str(exc))


main()
