"""Design system guards: contrast, fonts, copy honesty, escaping and formatting."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config.theme_tokens import TOKENS  # noqa: E402
from dashboard.components import formatting as F  # noqa: E402
from dashboard.components.layout import provenance_chips_html, table_html  # noqa: E402
from dashboard.components.theme import build_css  # noqa: E402

DASHBOARD = ROOT / "dashboard"


def _lum(h: str) -> float:
    h = h.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a: str, b: str) -> float:
    la, lb = sorted([_lum(a), _lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


TEXT_TOKENS = ["text_primary", "text_secondary", "text_tertiary", "accent", "gold_text",
               "success_text", "danger_text", "warning_text", "info_text"]
GRAPHIC_TOKENS = ["romantic", "workplace", "friendship", "series_extra_1", "series_extra_2",
                  "series_extra_3", "series_neutral", "gold_accent"]


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("bg", ["bg_elevated", "bg_app"])
@pytest.mark.parametrize("token", TEXT_TOKENS)
def test_text_tokens_meet_wcag_aa(theme, bg, token):
    assert contrast(TOKENS[token][theme], TOKENS[bg][theme]) >= 4.5


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("token", GRAPHIC_TOKENS)
def test_graphic_tokens_meet_non_text_contrast(theme, token):
    assert contrast(TOKENS[token][theme], TOKENS["bg_elevated"][theme]) >= 3.0


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("kind", ["success", "danger", "warning", "info"])
def test_status_text_readable_on_status_background(theme, kind):
    assert contrast(TOKENS[f"{kind}_text"][theme], TOKENS[f"{kind}_bg"][theme]) >= 4.5


def test_reference_palette_light_values():
    assert TOKENS["bg_app"]["light"] == "#FAF7F2"
    assert TOKENS["bg_elevated"]["light"] == "#FFFFFF"
    assert TOKENS["text_primary"]["light"] == "#1A2332"
    assert TOKENS["accent"]["light"] == "#2C5F8A"
    assert TOKENS["gold_accent"]["light"] == "#B8860B"
    assert TOKENS["gold_text"]["light"] == "#8A6608"
    assert TOKENS["sidebar_bg"]["light"] == "#0B1F3F"


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_css_uses_system_fonts_only(theme):
    css = build_css(theme)
    assert "fonts.googleapis" not in css
    assert "@import" not in css
    assert "Georgia" in css and "ui-monospace" in css


def test_css_has_reduced_motion_and_focus_rules():
    css = build_css("light")
    assert "prefers-reduced-motion" in css
    assert "focus-visible" in css


def test_component_font_sizes_are_important():
    css = build_css("light")
    plain = re.findall(r"font-size:\s*[^;!}]+;", css.split("/* ---------- Canvas")[1])
    assert plain == [], plain[:5]


def test_config_toml_matches_palette():
    text = (ROOT / ".streamlit" / "config.toml").read_text()
    assert 'primaryColor = "#2C5F8A"' in text
    assert 'backgroundColor = "#FAF7F2"' in text
    assert 'headingFont = "serif"' in text
    assert 'showErrorDetails = "none"' in text


# ---------------------------------------------------------------------------
# Copy honesty and icon rules
# ---------------------------------------------------------------------------

_SOURCES = list(DASHBOARD.rglob("*.py")) + [ROOT / "config" / "constants.py", ROOT / "config" / "ui_constants.py"]


def test_no_false_provenance_claims():
    banned = ["Befolkningsregister", "100 % av svenska", "Relevant för beslut på gruppnivå"]
    for p in _SOURCES:
        txt = p.read_text(encoding="utf-8")
        for b in banned:
            assert b not in txt, f"{b!r} in {p}"


EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐❤]")


def test_no_emoji_or_glyph_icons_in_ui_code():
    for p in list(DASHBOARD.rglob("*.py")) + [ROOT / "config" / "ui_constants.py"]:
        txt = p.read_text(encoding="utf-8")
        assert not EMOJI.search(txt), f"emoji or glyph icon in {p}"
        assert "\\u2764" not in txt and "\\u2699" not in txt and "\\u2605" not in txt


def test_no_fabricated_offsets_in_min_relation():
    txt = (DASHBOARD / "pages" / "min_relation.py").read_text()
    assert "p - 0.08" not in txt
    assert "prob - 0.11" not in txt and "prob + 0.09" not in txt


def test_overview_has_no_cross_domain_average():
    txt = (DASHBOARD / "pages" / "overview.py").read_text()
    assert "nanmean" not in txt


def test_error_cards_do_not_render_exception_text():
    for p in (DASHBOARD / "pages").glob("*.py"):
        assert "str(e))" not in p.read_text(), f"exception text passed to UI in {p.name}"


def test_hazard_baseline_constants_match_simulator():
    from dashboard.pages.hazard_rates import ROMANTIC_PIECEWISE_BREAKPOINTS, ROMANTIC_PIECEWISE_HAZARDS

    src = (ROOT / "scripts" / "simulate_swedish.py").read_text()
    bps = [int(x) for x in re.search(r"aktenskap_breakpoints = \[([^\]]+)\]", src).group(1).split(",")]
    hz = [float(x) for x in re.search(r"aktenskap_hazards = \[([^\]]+)\]", src).group(1).split(",")]
    assert ROMANTIC_PIECEWISE_HAZARDS == hz
    assert ROMANTIC_PIECEWISE_BREAKPOINTS[1:-1] == bps


# ---------------------------------------------------------------------------
# Escaping
# ---------------------------------------------------------------------------


def test_table_html_escapes_cells_and_headers():
    df = pd.DataFrame({"<b>Kol</b>": ["<script>x</script>"]})
    out = table_html(df, caption="<i>c</i>")
    assert "<script>" not in out and "&lt;script&gt;" in out
    assert "&lt;b&gt;Kol&lt;/b&gt;" in out
    assert "&lt;i&gt;c&lt;/i&gt;" in out


def test_table_html_allows_trusted_html_columns_only():
    df = pd.DataFrame({"A": ["<x>"], "B": ['<span class="sa-badge">ok</span>']})
    out = table_html(df, html_cols=["B"])
    assert "&lt;x&gt;" in out and '<span class="sa-badge">ok</span>' in out


def test_provenance_chips_escape_extra_text():
    out = provenance_chips_html(["simulated"], ["<img src=x>"])
    assert "<img" not in out and "Simulerad individdata" in out


def test_page_header_escapes_title():
    from dashboard.components import layout

    with patch.object(layout.st, "markdown") as md:
        layout.render_page_header("A · B", "<script>t</script>", "<b>lead</b>")
    html = md.call_args[0][0]
    assert "<script>" not in html and "&lt;b&gt;lead" in html


# ---------------------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------------------


def test_swedish_number_formats():
    nb = F.NBSP
    assert F.fmt_int(30000) == f"30{nb}000"
    assert F.fmt_pct(0.508, 1) == f"50,8{nb}%"
    assert F.fmt_num(1.234, 2) == "1,23"
    assert F.fmt_months(144.8) == f"145{nb}mån"
    assert F.fmt_interval(0.86, 1.0, kind="pct", decimals=0) == f"[86; 100]{nb}%"
    assert F.fmt_interval(1.1, 1.38) == "[1,10; 1,38]"
    assert F.fmt_p(0.0001) == f"<{nb}0,001"
    assert F.fmt_p_eq(0.0001) == f"p{nb}<{nb}0,001"
    assert F.fmt_years_months(62) == f"5{nb}år 2{nb}mån"


def test_missing_values_never_render_as_zero():
    assert F.fmt_pct(float("nan")) == "saknas"
    assert F.fmt_months(float("inf")) == "ej skattbar"
    assert F.fmt_interval(None, 1) == "ej skattbar"
