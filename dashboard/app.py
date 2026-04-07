"""Main Streamlit application entry point.

Run from project root:
  streamlit run dashboard/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT))

import streamlit as st

from dashboard.components.layout import render_brand_header, render_trust_footer
from dashboard.components.theme import apply_theme, render_theme_toggle

st.set_page_config(
    page_title="Överlevnadsanalys | Svenska Relationer",
    layout="wide",
    page_icon="📊",
    initial_sidebar_state="expanded",
)

theme = render_theme_toggle()
apply_theme(theme)
render_brand_header()

_SP = _ROOT / "dashboard" / "streamlit_pages"

pages = {
    "Utforska": [
        st.Page(
            str(_SP / "pg_overview.py"),
            title="Översikt",
            icon=":material/dashboard:",
            default=True,
        ),
        st.Page(
            str(_SP / "pg_min_relation.py"),
            title="Min Relation",
            icon=":material/favorite:",
        ),
    ],
    "Analys": [
        st.Page(
            str(_SP / "pg_survival_curves.py"),
            title="Överlevnadskurvor",
            icon=":material/show_chart:",
        ),
        st.Page(
            str(_SP / "pg_hazard_rates.py"),
            title="Riskfunktioner",
            icon=":material/timeline:",
        ),
        st.Page(
            str(_SP / "pg_competing_risks.py"),
            title="Konkurrerande risker",
            icon=":material/layers:",
        ),
        st.Page(
            str(_SP / "pg_subgroup_comparison.py"),
            title="Undergruppsjämförelse",
            icon=":material/groups:",
        ),
    ],
    "Validering": [
        st.Page(
            str(_SP / "pg_model_validation.py"),
            title="Modellvalidering",
            icon=":material/verified:",
        ),
        st.Page(
            str(_SP / "pg_scb_overlay.py"),
            title="SCB Aggregatdata",
            icon=":material/database:",
        ),
        st.Page(
            str(_SP / "pg_advanced_explorer.py"),
            title="Avancerad Analys",
            icon=":material/tune:",
        ),
    ],
}

with st.sidebar:
    with st.expander("Datakatalog", expanded=False):
        st.markdown(
            "**Relationstyper:** romantisk_äktenskap, romantisk_samboskap, arbetsplats, vänskap"
        )
        st.markdown("**Tidsmätning:** månader från relationsstart")
        st.markdown("**Händelse:** 1 = relation avslutad, 0 = pågår")
        st.markdown("**Källa:** Simulerad data kalibrerad mot SCB")
    st.markdown(
        "[Liveversion (Streamlit Cloud)](https://survival-analysis-dashboard-se-2tafuz3ct2njmjosu7h2x.streamlit.app/)"
    )

nav = st.navigation(pages)
nav.run()
render_trust_footer()
