"""CRAI Streamlit entry point with six functional pages."""
import streamlit as st


st.set_page_config(page_title="CMMC Readiness AI", page_icon="🛡️", layout="wide")
st.title("CMMC Readiness AI")
st.caption("Academic decision-support prototype · CMMC Level 2 v2.13 / NIST SP 800-171 Rev. 2 reference baseline")
st.warning("CRAI organizes preparation evidence. It is not an official assessment platform, certification authority, or compliance determination.")

pages = [
    st.Page("pages/01_Dashboard.py", title="Dashboard", icon="📊", default=True),
    st.Page("pages/02_Organization_and_Scope.py", title="Organization & Scope", icon="🏢"),
    st.Page("pages/03_Evidence_Management.py", title="Evidence Management", icon="📁"),
    st.Page("pages/04_Regulatory_Knowledge_Base.py", title="Regulatory Knowledge Base", icon="📚"),
    st.Page("pages/05_AI_Compliance_Assistant.py", title="AI Compliance Assistant", icon="🤖"),
    st.Page("pages/06_Reports.py", title="Reports", icon="📄"),
]
st.navigation(pages).run()
