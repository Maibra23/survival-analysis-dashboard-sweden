"""Headless smoke tests: every route renders without exceptions (light and dark).

Uses streamlit.testing.v1.AppTest. Model fitting runs for real, so the first
call per page is slow; caches are shared within the test session.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest

APP = str(ROOT / "dashboard" / "app.py")
PAGES = [
    "streamlit_pages/pg_overview.py",
    "streamlit_pages/pg_min_relation.py",
    "streamlit_pages/pg_survival_curves.py",
    "streamlit_pages/pg_hazard_rates.py",
    "streamlit_pages/pg_competing_risks.py",
    "streamlit_pages/pg_subgroup_comparison.py",
    "streamlit_pages/pg_model_validation.py",
    "streamlit_pages/pg_scb_overlay.py",
    "streamlit_pages/pg_advanced_explorer.py",
]


def _run(page: str, theme: str = "light") -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    at.session_state["theme"] = theme
    at.run()
    if page != PAGES[0]:
        at.switch_page(page)
        at.run()
    return at


def _markdown_text(at: AppTest) -> str:
    return "\n".join(m.value for m in at.markdown)


@pytest.mark.parametrize("page", PAGES)
def test_page_renders_without_exception(page):
    at = _run(page)
    assert not at.exception, [e.value for e in at.exception]
    html = _markdown_text(at)
    assert 'class="sa-page-header"' in html
    assert 'class="sa-footer"' in html, "provenance footer missing"
    assert "Inte en validerad prognos" in html


@pytest.mark.parametrize("page", [PAGES[0], PAGES[2], PAGES[6]])
def test_page_renders_in_dark_mode(page):
    at = _run(page, theme="dark")
    assert not at.exception


def test_sidebar_marks_active_page():
    at = _run(PAGES[2])
    side = "\n".join(m.value for m in at.sidebar.markdown)
    assert 'aria-current="page">Överlevnadskurvor<' in side
    for group in ("Utforska", "Analys", "Validering"):
        assert group in side


def test_min_relation_full_flow():
    at = _run(PAGES[1])
    assert "Läs innan du tolkar resultatet" in _markdown_text(at)
    at.button(key="card_romantisk").click().run()
    assert at.session_state["mr_step"] == 2
    at.button(key="mr_calc").click().run()
    assert not at.exception
    assert at.session_state["mr_step"] == 3
    html = _markdown_text(at)
    assert 'class="sa-result"' in html
    assert "95 % KI" in html


def test_min_relation_horizon_change_keeps_results():
    at = _run(PAGES[1])
    at.button(key="card_arbetsplats").click().run()
    at.button(key="mr_calc").click().run()
    at.button(key="mr_edit").click().run()
    assert at.session_state["mr_step"] == 2
    at.button(key="mr_calc").click().run()
    assert at.session_state["mr_step"] == 3 and not at.exception


def test_empty_domain_selection_shows_empty_state():
    at = _run(PAGES[2])
    at.multiselect(key="sv_domains").set_value([]).run()
    assert not at.exception
    assert "sa-empty" in _markdown_text(at)
