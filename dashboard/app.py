"""Main Streamlit application entry point.

Run from project root:
  streamlit run dashboard/app.py
"""

from __future__ import annotations

import html
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT))

import streamlit as st

from config.constants import SWEDISH_LABELS
from config.ui_constants import APP_VERSION, get_data_currency_date
from dashboard.components.layout import render_trust_footer
from dashboard.components.theme import apply_theme, ensure_theme, render_theme_toggle

st.set_page_config(
    page_title="Överlevnadsanalys | Svenska Relationer",
    layout="wide",
    page_icon=None,
    initial_sidebar_state="expanded",
)

theme = ensure_theme()
apply_theme(theme)

_SP = Path("streamlit_pages")

# Single source of truth: section key in SWEDISH_LABELS -> (page file, title key).
NAV_CONFIG: list[tuple[str, list[tuple[str, str]]]] = [
    (
        "nav_section_explore",
        [
            ("pg_overview.py", "nav_overview"),
            ("pg_min_relation.py", "nav_min_relation"),
        ],
    ),
    (
        "nav_section_analysis",
        [
            ("pg_survival_curves.py", "nav_survival_curves"),
            ("pg_hazard_rates.py", "nav_hazard_rates"),
            ("pg_competing_risks.py", "nav_competing_risks"),
            ("pg_subgroup_comparison.py", "nav_subgroup"),
        ],
    ),
    (
        "nav_section_validation",
        [
            ("pg_model_validation.py", "nav_model_validation"),
            ("pg_scb_overlay.py", "nav_scb_overlay"),
            ("pg_advanced_explorer.py", "nav_advanced"),
        ],
    ),
]


def _build_navigation() -> tuple[list[st.Page], list[tuple[str, list[tuple[st.Page, str]]]]]:
    all_pages: list[st.Page] = []
    sidebar_sections: list[tuple[str, list[tuple[st.Page, str]]]] = []
    first = True

    for section_key, entries in NAV_CONFIG:
        section_links: list[tuple[st.Page, str]] = []
        for filename, title_key in entries:
            title = SWEDISH_LABELS[title_key]
            page = st.Page(str(_SP / filename), title=title, default=first)
            first = False
            all_pages.append(page)
            section_links.append((page, title))
        sidebar_sections.append((section_key, section_links))

    return all_pages, sidebar_sections


all_pages, sidebar_sections = _build_navigation()

_data_date = get_data_currency_date(_ROOT)
_ver = APP_VERSION.strip()
if _ver and not _ver.startswith("v"):
    _ver = f"v{_ver}"

with st.sidebar:
    st.markdown(
        f"""
        <div class="brand-mark">
          <div class="brand-mark-inner">
            <p class="brand-title">{SWEDISH_LABELS["brand_subtitle"]}</p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    render_theme_toggle()
    for i, (section_key, section_links) in enumerate(sidebar_sections):
        label_cls = "sidebar-nav-section-label"
        if i == 0:
            label_cls += " sidebar-nav-section-label--first"
        st.markdown(
            f'<p class="{label_cls}">{html.escape(SWEDISH_LABELS[section_key])}</p>',
            unsafe_allow_html=True,
        )
        for page, label in section_links:
            st.page_link(page, label=label)

nav = st.navigation(all_pages)

with st.sidebar:
    st.markdown(
        f"""
        <div class="sidebar-footer">
          <div>{SWEDISH_LABELS["sidebar_trust_data_date"]} <strong>{_data_date}</strong></div>
          <div>{SWEDISH_LABELS["sidebar_trust_session"]}</div>
          <div>{SWEDISH_LABELS["sidebar_trust_version"]} {_ver}</div>
          <div style="margin-top:8px;">{SWEDISH_LABELS["data_source"]}</div>
          <div>{SWEDISH_LABELS["data_coverage"]}</div>
          <div style="margin-top:10px;">
            <a href="https://survival-analysis-dashboard-se-2tafuz3ct2njmjosu7h2x.streamlit.app/" target="_blank" rel="noopener noreferrer">Liveversion (Streamlit Cloud)</a>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

nav.run()
render_trust_footer()
