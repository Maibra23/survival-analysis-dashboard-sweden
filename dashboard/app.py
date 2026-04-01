"""Main Streamlit application entry point.

NOTE: To avoid Streamlit's automatic multi-page discovery,
run from project root: streamlit run run_app.py

Alternatively, run from this file if you prefer, but note that
Streamlit may show extra navigation from auto-discovered pages.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from dashboard.components.theme import render_theme_toggle, apply_theme
from dashboard.pages import (
    overview,
    min_relation,
    survival_curves,
    hazard_rates,
    competing_risks,
    subgroup_comparison,
    model_validation,
    scb_overlay,
    advanced_explorer,
)

st.set_page_config(
    page_title="Överlevnadsanalys | Svenska Relationer",
    layout="wide",
    page_icon="📊",
)

theme = render_theme_toggle()
apply_theme(theme)

PAGES = {
    "Översikt": overview,
    "Min Relation": min_relation,
    "Överlevnadskurvor": survival_curves,
    "Riskfunktioner": hazard_rates,
    "Konkurrerande risker": competing_risks,
    "Undergruppsj​ämförelse": subgroup_comparison,
    "Modellvalidering": model_validation,
    "SCB Aggregatdata": scb_overlay,
    "Avancerad Analys": advanced_explorer,
}

# Sidebar navigation (keep Swedish)
st.sidebar.markdown("### Navigering")
selected_page = st.sidebar.radio(
    "Navigering",
    list(PAGES.keys()),
    label_visibility="collapsed",
)

with st.sidebar.expander("Datakatalog"):
    st.markdown("**Relationstyper:** romantisk_äktenskap, romantisk_samboskap, arbetsplats, vänskap")
    st.markdown("**Tidsmätning:** månader från relationsstart")
    st.markdown("**Händelse:** 1 = relation avslutad, 0 = pågår")
    st.markdown("**Källa:** Simulerad data kalibrerad mot SCB")

st.sidebar.markdown(
    "[Liveversion (Streamlit Cloud)](https://survival-analysis-dashboard-s-mmtuysxr3fsdxqsrk7bcqbe.streamlit.app/)"
)

PAGES[selected_page].render()
