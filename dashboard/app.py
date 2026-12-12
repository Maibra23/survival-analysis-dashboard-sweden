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
from config.ui_constants import APP_VERSION, METHODOLOGY_URL, get_data_currency_date
from dashboard.components.theme import apply_theme, ensure_theme, render_theme_toggle

st.set_page_config(
    page_title="Relationsöverlevnad i Sverige | Överlevnadsanalys",
    layout="wide",
    page_icon=None,
    initial_sidebar_state="auto",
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
# The router is hidden; the sidebar below is the app's only navigation.
nav = st.navigation(all_pages, position="hidden")

_ver = APP_VERSION.strip()
if _ver and not _ver.startswith("v"):
    _ver = f"v{_ver}"

with st.sidebar:
    st.markdown(
        '<div class="sa-brand"><p class="sa-brand-name">Relationsöverlevnad</p>'
        f'<p class="sa-brand-sub">{html.escape(SWEDISH_LABELS["brand_subtitle"])}</p></div>',
        unsafe_allow_html=True,
    )
    for i, (section_key, section_links) in enumerate(sidebar_sections):
        cls = "sa-nav-group is-first" if i == 0 else "sa-nav-group"
        st.markdown(
            f'<p class="{cls}">{html.escape(SWEDISH_LABELS[section_key])}</p>',
            unsafe_allow_html=True,
        )
        for page, label in section_links:
            if page.title == nav.title:
                st.markdown(
                    f'<div class="sa-nav-active" aria-current="page">{html.escape(label)}</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.page_link(page, label=label)

    st.markdown('<div style="height:20px"></div>', unsafe_allow_html=True)
    render_theme_toggle()

    st.markdown(
        f"""
        <dl class="sa-side-meta">
          <dt>Data</dt><dd>Simulerad individdata, 30 000 relationer, kalibrerad mot aggregerad SCB-statistik</dd>
          <dt>Observerad statistik</dt><dd>SCB Statistikdatabasen, hela riket</dd>
          <dt>Datafiler, tidsstämpel</dt><dd>{html.escape(get_data_currency_date(_ROOT))}</dd>
          <dt>Version</dt><dd>{html.escape(_ver)}</dd>
          <dt>Metod</dt><dd><a href="{html.escape(METHODOLOGY_URL, quote=True)}" target="_blank" rel="noopener noreferrer">Metod och begränsningar<span class="sr-only"> (öppnas i ny flik)</span></a></dd>
        </dl>
        """,
        unsafe_allow_html=True,
    )

nav.run()
