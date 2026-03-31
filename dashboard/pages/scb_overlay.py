"""SCB-overlagring — Real SCB data overlaid on simulated survival curves."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st

from dashboard.components.theme import (
    get_plotly_template,
    get_color,
)


def render():
    """Render the SCB Aggregatdata page."""
    theme = st.session_state.get("theme", "light")
    st.title("SCB Aggregatdata")
    st.info("Denna sida ar under utveckling.")
