"""Avancerad utforskare — Free-form covariate filtering and custom visualizations."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st

from dashboard.components.theme import (
    get_plotly_template,
    get_color,
)


def render():
    """Render the Avancerad Analys page."""
    theme = st.session_state.get("theme", "light")
    st.title("Avancerad Analys")
    st.info("Denna sida ar under utveckling.")
