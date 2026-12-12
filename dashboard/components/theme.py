"""Theme management for the Streamlit dashboard.

Responsibilities:

* light and dark theme state in ``st.session_state["theme"]``;
* one CSS injection per run, built from ``config.theme_tokens.TOKENS``;
* Plotly base layout shared by every chart (see ``charts.py`` for builders);
* color token lookup.

Design rules (docs/UX_UI_MODERNIZATION_PLAN.md, section 2):

* system font stacks only, no CDN;
* tokens are exposed as CSS custom properties in ``:root`` and every component
  class reads them, so a theme switch only changes the variable block;
* selectors use ``data-testid`` and ``data-baseweb`` hooks or the app's own
  ``sa-`` classes. Light mode relies on ``.streamlit/config.toml`` for native
  widgets; dark mode adds a small, explicit override layer.
"""

from __future__ import annotations

import re

import streamlit as st

from config.theme_tokens import TOKENS

FONT_SERIF = 'Georgia, "Iowan Old Style", "Times New Roman", serif'
FONT_SANS = 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
FONT_MONO = 'ui-monospace, "SF Mono", "IBM Plex Mono", Menlo, Consolas, monospace'


def normalize_theme(theme: str) -> str:
    """Return a supported theme name."""
    return theme if theme in ("light", "dark") else "light"


def hex_to_rgba(hex_color: str, alpha: float) -> str:
    """Convert a hex color (#RRGGBB) to an rgba() string for Plotly and CSS."""
    r = int(hex_color[1:3], 16)
    g = int(hex_color[3:5], 16)
    b = int(hex_color[5:7], 16)
    return f"rgba({r},{g},{b},{alpha})"


def get_color(token: str, theme: str) -> str:
    """Get a color value from the design tokens."""
    theme = normalize_theme(theme)
    return TOKENS[token][theme]


def current_theme() -> str:
    """Active theme from session state (defaults to light)."""
    return normalize_theme(st.session_state.get("theme", "light"))


def ensure_theme() -> str:
    """Initialize session theme and return the active theme name (no widgets)."""
    if "theme" not in st.session_state:
        st.session_state.theme = "light"
    theme = normalize_theme(st.session_state.theme)
    st.session_state.theme = theme
    return theme


def render_theme_toggle() -> None:
    """Render the dark mode toggle (sidebar)."""
    theme = current_theme()
    st.session_state.theme = theme
    is_dark = theme == "dark"
    toggled = st.toggle(
        "Mörkt läge",
        value=is_dark,
        key="theme_toggle",
        help="Byter mellan ljust och mörkt tema. Valet gäller den här sessionen.",
    )
    if toggled != is_dark:
        st.session_state.theme = "dark" if toggled else "light"
        st.rerun()


def _css_variables(theme: str) -> str:
    t = {k: v[theme] for k, v in TOKENS.items()}
    return f"""
    :root {{
      --sa-bg: {t["bg_app"]};
      --sa-bg-2: {t["bg_secondary"]};
      --sa-bg-3: {t["bg_tertiary"]};
      --sa-panel: {t["bg_elevated"]};
      --sa-ink: {t["text_primary"]};
      --sa-ink-2: {t["text_secondary"]};
      --sa-ink-3: {t["text_tertiary"]};
      --sa-line: {t["border"]};
      --sa-line-soft: {t["border_subtle"]};
      --sa-line-strong: {t["border_strong"]};
      --sa-blue: {t["accent"]};
      --sa-blue-hover: {t["accent_hover"]};
      --sa-blue-bg: {t["accent_bg"]};
      --sa-gold: {t["gold_accent"]};
      --sa-gold-text: {t["gold_text"]};
      --sa-ok: {t["success_text"]};
      --sa-ok-bg: {t["success_bg"]};
      --sa-warn: {t["warning_text"]};
      --sa-warn-bg: {t["warning_bg"]};
      --sa-err: {t["danger_text"]};
      --sa-err-bg: {t["danger_bg"]};
      --sa-info: {t["info_text"]};
      --sa-info-bg: {t["info_bg"]};
      --sa-prov-obs: {t["prov_observed"]};
      --sa-prov-sim: {t["prov_simulated"]};
      --sa-prov-model: {t["prov_model"]};
      --sa-romantic: {t["romantic"]};
      --sa-workplace: {t["workplace"]};
      --sa-friendship: {t["friendship"]};
      --sa-sidebar: {t["sidebar_bg"]};
      --sa-sidebar-ink: {t["sidebar_text"]};
      --sa-sidebar-muted: {t["sidebar_text_muted"]};
      --sa-sidebar-gold: {t["sidebar_gold"]};

      /* Type scale: one role per step */
      --sa-t-hero: 30px;     /* page title, one per page */
      --sa-t-h2: 22px;       /* section heading */
      --sa-t-h3: 18px;       /* card heading */
      --sa-t-body: 16px;     /* body text */
      --sa-t-ui: 15px;       /* controls, table cells */
      --sa-t-meta: 13px;     /* metadata, captions, eyebrows */
      --sa-t-stat: 30px;     /* statistical values */

      /* Spacing scale (4 px base). Within a group < between groups. */
      --sa-s1: 4px; --sa-s2: 8px; --sa-s3: 12px; --sa-s4: 16px;
      --sa-s5: 24px; --sa-s6: 32px; --sa-s7: 48px;

      --sa-r1: 6px; --sa-r2: 10px; --sa-r3: 14px;
      --sa-shadow: 0 1px 2px rgba(26,35,50,.05), 0 1px 3px rgba(26,35,50,.04);
      --sa-measure: 46rem;

      --sa-font-serif: {FONT_SERIF};
      --sa-font-sans: {FONT_SANS};
      --sa-font-mono: {FONT_MONO};
    }}
    """


_BASE_CSS = """
/* ---------- Canvas and typography ---------- */
html, body, [data-testid="stAppViewContainer"] { font-family: var(--sa-font-sans); }
[data-testid="stApp"], [data-testid="stAppViewContainer"], [data-testid="stMain"] {
  background: var(--sa-bg); color: var(--sa-ink);
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stMainBlockContainer"] {
  max-width: 1280px; padding-top: var(--sa-s6); padding-bottom: var(--sa-s7);
}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] p:not([class]),
[data-testid="stMain"] [data-testid="stMarkdownContainer"] li {
  font-size: var(--sa-t-body); line-height: 1.6; color: var(--sa-ink);
}
[data-testid="stMarkdownContainer"] p[class], [data-testid="stMarkdownContainer"] dl,
[data-testid="stMarkdownContainer"] dd, [data-testid="stMarkdownContainer"] dt { margin-bottom: 0; }
[data-testid="stMain"] [data-testid="stMarkdownContainer"] h1,
[data-testid="stMain"] [data-testid="stMarkdownContainer"] h2,
[data-testid="stMain"] [data-testid="stMarkdownContainer"] h3 {
  font-family: var(--sa-font-serif); color: var(--sa-ink); letter-spacing: 0;
}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {
  color: var(--sa-ink-3) !important; font-size: var(--sa-t-meta) !important;
}
[data-testid="stHeaderActionElements"], a.stMarkdownHeaderAnchor { display: none !important; }
.sa-num, .sa-mono { font-family: var(--sa-font-mono); font-variant-numeric: tabular-nums; }
.sa-measure { max-width: var(--sa-measure); }
.sr-only {
  position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
  overflow: hidden; clip: rect(0,0,0,0); white-space: nowrap; border: 0;
}

/* ---------- Page header ---------- */
.sa-page-header { margin: 0 0 var(--sa-s5) 0; padding-bottom: var(--sa-s4);
  border-bottom: 1px solid var(--sa-line); }
.sa-eyebrow { font-family: var(--sa-font-mono); font-size: 12px; letter-spacing: .12em;
  text-transform: uppercase; color: var(--sa-blue); font-weight: 600; margin: 0 0 var(--sa-s2) 0; }
.sa-eyebrow .sa-eyebrow-sep { color: var(--sa-ink-3); padding: 0 .35em; }
h1.sa-title { font-family: var(--sa-font-serif) !important; font-size: var(--sa-t-hero) !important;
  line-height: 1.2 !important; font-weight: 600 !important; color: var(--sa-ink) !important;
  margin: 0 0 var(--sa-s3) 0 !important; padding: 0 !important; }
.sa-lead { font-family: var(--sa-font-serif); font-size: 17px; line-height: 1.6;
  color: var(--sa-ink-2); max-width: var(--sa-measure); margin: 0 0 var(--sa-s4) 0; }
.sa-chip-row { display: flex; flex-wrap: wrap; gap: var(--sa-s2); margin: 0; }

/* Provenance chips: color is paired with a text label, never color alone */
.sa-chip { display: inline-flex; align-items: center; gap: 6px; padding: 3px 10px;
  border-radius: 999px; border: 1px solid var(--sa-line); background: var(--sa-panel);
  font-size: 12px; line-height: 1.4; color: var(--sa-ink-2); white-space: nowrap; }
.sa-chip::before { content: ""; width: 8px; height: 8px; border-radius: 2px;
  background: var(--sa-ink-3); flex: 0 0 auto; }
.sa-chip--observed::before { background: var(--sa-prov-obs); }
.sa-chip--simulated::before { background: var(--sa-prov-sim); }
.sa-chip--model::before { background: var(--sa-prov-model); border-radius: 999px; }
.sa-chip--meta::before { display: none; }
.sa-chip strong { color: var(--sa-ink); font-weight: 600; }

/* ---------- Section heading ---------- */
.sa-section { margin: var(--sa-s6) 0 var(--sa-s3) 0; }
.sa-section .sa-eyebrow { margin-bottom: var(--sa-s1); }
.sa-section h2 { font-family: var(--sa-font-serif) !important; font-size: var(--sa-t-h2) !important;
  font-weight: 600 !important; color: var(--sa-ink) !important; margin: 0 !important; padding: 0 !important;
  line-height: 1.3 !important; }
.sa-section p.sa-section-sub { font-size: var(--sa-t-ui); color: var(--sa-ink-2);
  margin: var(--sa-s1) 0 0 0; max-width: var(--sa-measure); line-height: 1.55; }

/* ---------- Cards ---------- */
.sa-card { background: var(--sa-panel); border: 1px solid var(--sa-line); border-radius: var(--sa-r2);
  padding: var(--sa-s4) var(--sa-s5); box-shadow: var(--sa-shadow); height: 100%; box-sizing: border-box; }
.sa-card h3 { font-family: var(--sa-font-serif) !important; font-size: var(--sa-t-h3) !important;
  font-weight: 600 !important; color: var(--sa-ink) !important; margin: 0 0 var(--sa-s1) 0 !important; padding: 0 !important; }
.sa-card p { color: var(--sa-ink-2); font-size: var(--sa-t-ui); line-height: 1.5; margin: 0; }
.sa-card-head { display: flex; align-items: baseline; justify-content: space-between; gap: var(--sa-s3);
  flex-wrap: wrap; margin-bottom: var(--sa-s3); }
.sa-card-tag { font-family: var(--sa-font-mono); font-size: 11px; letter-spacing: .08em;
  text-transform: uppercase; color: var(--sa-ink-3); }

/* KPI */
.sa-kpi { background: var(--sa-panel); border: 1px solid var(--sa-line); border-radius: var(--sa-r2);
  padding: var(--sa-s4) var(--sa-s4) var(--sa-s4) var(--sa-s4); box-shadow: var(--sa-shadow);
  height: 100%; box-sizing: border-box; }
.sa-kpi-label { font-size: 12px; letter-spacing: .08em; text-transform: uppercase; font-weight: 600;
  color: var(--sa-ink-3); margin-bottom: var(--sa-s2); }
.sa-kpi-value { font-family: var(--sa-font-mono); font-variant-numeric: tabular-nums;
  font-size: var(--sa-t-stat); line-height: 1.1; font-weight: 600; color: var(--sa-ink); }
.sa-kpi-unit { font-family: var(--sa-font-mono); font-size: 14px; color: var(--sa-ink-2); margin-left: 4px; font-weight: 400; }
.sa-kpi-foot { font-size: var(--sa-t-meta); color: var(--sa-ink-2); margin-top: var(--sa-s2); line-height: 1.45; }

/* Domain / statistical summary card */
.sa-stat-card { background: var(--sa-panel); border: 1px solid var(--sa-line); border-radius: var(--sa-r2);
  box-shadow: var(--sa-shadow); padding: var(--sa-s4) var(--sa-s5); height: 100%; box-sizing: border-box;
  border-top: 3px solid var(--sa-series, var(--sa-blue)); }
.sa-stat-card .sa-stat-title { display: flex; align-items: center; gap: var(--sa-s2);
  font-family: var(--sa-font-serif); font-size: var(--sa-t-h3); font-weight: 600; color: var(--sa-ink); margin: 0; }
.sa-stat-card .sa-stat-sub { font-size: var(--sa-t-meta); color: var(--sa-ink-3); margin: 2px 0 var(--sa-s4) 0; }
.sa-stat-hero { display: flex; align-items: baseline; gap: 6px; flex-wrap: wrap; }
.sa-stat-hero .v { font-family: var(--sa-font-mono); font-size: var(--sa-t-stat); font-weight: 600;
  color: var(--sa-ink); line-height: 1.1; font-variant-numeric: tabular-nums; }
.sa-stat-hero .u { font-family: var(--sa-font-mono); font-size: 14px; color: var(--sa-ink-2); }
.sa-stat-hero-label { font-size: var(--sa-t-meta); color: var(--sa-ink-2); margin-bottom: 2px; }
.sa-stat-ci { font-family: var(--sa-font-mono); font-size: var(--sa-t-meta); color: var(--sa-ink-2); margin-top: 2px; }
.sa-stat-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--sa-s3) var(--sa-s4);
  margin-top: var(--sa-s4); padding-top: var(--sa-s3); border-top: 1px solid var(--sa-line-soft); }
.sa-stat-grid dt { font-size: 12px; color: var(--sa-ink-3); margin: 0; }
.sa-stat-grid dd { font-family: var(--sa-font-mono); font-size: var(--sa-t-ui); color: var(--sa-ink);
  margin: 2px 0 0 0; font-variant-numeric: tabular-nums; }
.sa-line-key { display: inline-block; width: 26px; height: 0; border-top: 3px solid var(--sa-series, var(--sa-blue)); }
.sa-line-key--dash { border-top-style: dashed; }
.sa-line-key--dot { border-top-style: dotted; }

/* Primary result (Min Relation) */
.sa-result { background: var(--sa-panel); border: 1px solid var(--sa-line); border-top: 3px solid var(--sa-gold);
  border-radius: var(--sa-r2); padding: var(--sa-s5); box-shadow: var(--sa-shadow); }
.sa-result-label { font-size: var(--sa-t-ui); color: var(--sa-ink-2); margin: 0 0 var(--sa-s2) 0; max-width: 40rem; line-height: 1.5; }
.sa-result-value { font-family: var(--sa-font-mono); font-size: 52px; font-weight: 600; line-height: 1;
  color: var(--sa-ink); font-variant-numeric: tabular-nums; }
.sa-result-ci { font-family: var(--sa-font-mono); font-size: var(--sa-t-ui); color: var(--sa-ink-2); margin-top: var(--sa-s2); }
.sa-result-grid { display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: var(--sa-s4);
  margin-top: var(--sa-s4); padding-top: var(--sa-s4); border-top: 1px solid var(--sa-line-soft); }
.sa-result-grid dt { font-size: 12px; color: var(--sa-ink-3); }
.sa-result-grid dd { margin: 2px 0 0 0; font-size: var(--sa-t-ui); color: var(--sa-ink); font-family: var(--sa-font-mono); }

/* Selection cards (Min Relation step 1) */
.sa-select-card { background: var(--sa-panel); border: 1px solid var(--sa-line); border-radius: var(--sa-r2);
  padding: var(--sa-s4) var(--sa-s5); box-shadow: var(--sa-shadow); border-top: 3px solid var(--sa-series, var(--sa-blue));
  min-height: 168px; box-sizing: border-box; }
.sa-select-card.is-selected { outline: 2px solid var(--sa-blue); outline-offset: 2px; }
.sa-select-card h3 { font-family: var(--sa-font-serif) !important; font-size: var(--sa-t-h3) !important; margin: 0 0 var(--sa-s1) 0 !important; padding: 0 !important; color: var(--sa-ink) !important; }
.sa-select-card p { font-size: var(--sa-t-ui); color: var(--sa-ink-2); margin: 0 0 var(--sa-s3) 0; line-height: 1.5; }
.sa-select-card .sa-select-meta { font-family: var(--sa-font-mono); font-size: 12px; color: var(--sa-ink-3); }

/* Stepper (state drawn with CSS shapes, not glyphs) */
.sa-stepper { display: flex; flex-wrap: wrap; gap: var(--sa-s2) var(--sa-s5); margin: 0 0 var(--sa-s5) 0;
  padding: 0; list-style: none; }
.sa-step { display: flex; align-items: center; gap: var(--sa-s2); font-size: var(--sa-t-ui); color: var(--sa-ink-3); }
.sa-step .dot { width: 22px; height: 22px; border-radius: 999px; border: 2px solid var(--sa-line-strong);
  display: inline-flex; align-items: center; justify-content: center; font-family: var(--sa-font-mono);
  font-size: 12px; color: var(--sa-ink-3); box-sizing: border-box; background: var(--sa-panel); }
.sa-step.is-current { color: var(--sa-ink); font-weight: 600; }
.sa-step.is-current .dot { border-color: var(--sa-blue); background: var(--sa-blue); color: #fff; }
.sa-step.is-done { color: var(--sa-ink-2); }
.sa-step.is-done .dot { border-color: var(--sa-ok); background: var(--sa-ok); color: transparent; position: relative; }
.sa-step.is-done .dot::after { content: ""; position: absolute; width: 5px; height: 9px; top: 3px; left: 7px;
  transform: rotate(45deg); border-right: 2px solid #fff; border-bottom: 2px solid #fff; }

/* Notices: text label first, color second */
.sa-notice { border-radius: var(--sa-r2); padding: var(--sa-s3) var(--sa-s4); margin: var(--sa-s2) 0 var(--sa-s4) 0;
  border: 1px solid var(--sa-line); border-left: 4px solid var(--sa-ink-3); background: var(--sa-panel);
  font-size: var(--sa-t-ui); line-height: 1.55; color: var(--sa-ink); max-width: 60rem; }
.sa-notice-title { font-weight: 700; margin-right: 6px; }
.sa-notice--info { border-left-color: var(--sa-info); background: var(--sa-info-bg); }
.sa-notice--warning { border-left-color: var(--sa-warn); background: var(--sa-warn-bg); }
.sa-notice--danger { border-left-color: var(--sa-err); background: var(--sa-err-bg); }
.sa-notice--success { border-left-color: var(--sa-ok); background: var(--sa-ok-bg); }
.sa-notice--model { border-left-color: var(--sa-gold); background: var(--sa-panel); }

/* Status badge */
.sa-badge { display: inline-block; padding: 1px 8px; border-radius: 999px; font-size: 12px; font-weight: 600;
  border: 1px solid currentColor; line-height: 1.5; white-space: nowrap; }
.sa-badge--neutral { color: var(--sa-ink-2); }
.sa-badge--info { color: var(--sa-info); background: var(--sa-info-bg); }
.sa-badge--success { color: var(--sa-ok); background: var(--sa-ok-bg); }
.sa-badge--warning { color: var(--sa-warn); background: var(--sa-warn-bg); }
.sa-badge--danger { color: var(--sa-err); background: var(--sa-err-bg); }

/* Professional table */
.sa-table-wrap { overflow-x: auto; border: 1px solid var(--sa-line); border-radius: var(--sa-r2);
  background: var(--sa-panel); margin: var(--sa-s2) 0 var(--sa-s2) 0; -webkit-overflow-scrolling: touch; }
table.sa-table { width: 100%; border-collapse: collapse; font-size: var(--sa-t-ui); color: var(--sa-ink); }
table.sa-table caption { caption-side: top; text-align: left; padding: var(--sa-s3) var(--sa-s4) 0 var(--sa-s4);
  font-size: var(--sa-t-meta); color: var(--sa-ink-3); }
table.sa-table th { text-align: left; font-size: 12px; letter-spacing: .06em; text-transform: uppercase;
  font-weight: 600; color: var(--sa-ink-2); padding: var(--sa-s3) var(--sa-s4); border-bottom: 2px solid var(--sa-line-strong);
  white-space: nowrap; background: var(--sa-panel); }
table.sa-table td { padding: 10px var(--sa-s4); border-bottom: 1px solid var(--sa-line-soft); vertical-align: top; }
table.sa-table tbody tr:last-child td { border-bottom: none; }
table.sa-table tbody tr:hover td { background: var(--sa-bg-3); }
table.sa-table .num { text-align: right; font-family: var(--sa-font-mono); font-variant-numeric: tabular-nums; white-space: nowrap; }
table.sa-table th.num { text-align: right; }
table.sa-table td .sa-swatch { display: inline-block; width: 10px; height: 10px; border-radius: 2px;
  margin-right: 8px; vertical-align: baseline; }
.sa-table-note { font-size: var(--sa-t-meta); color: var(--sa-ink-3); margin: var(--sa-s1) 0 var(--sa-s4) 0; max-width: var(--sa-measure); }

/* Chart caption, provenance line */
.sa-figure-note { font-size: var(--sa-t-meta); color: var(--sa-ink-2); line-height: 1.5; margin: var(--sa-s2) 0 0 0; }
.sa-figure-note .sa-src { color: var(--sa-ink-3); }
.sa-interpretation { font-family: var(--sa-font-serif); font-size: var(--sa-t-body); line-height: 1.65;
  color: var(--sa-ink); max-width: var(--sa-measure); margin: var(--sa-s3) 0 var(--sa-s2) 0; }

/* Methodology / long-form text inside expanders */
.sa-prose { font-family: var(--sa-font-serif); font-size: var(--sa-t-body); line-height: 1.65;
  color: var(--sa-ink); max-width: var(--sa-measure); }
.sa-prose p, .sa-prose li { font-family: var(--sa-font-serif); }
.sa-prose h4 { font-family: var(--sa-font-sans); font-size: 13px; letter-spacing: .08em; text-transform: uppercase;
  color: var(--sa-ink-2); margin: var(--sa-s4) 0 var(--sa-s1) 0; }

/* Expander bodies read as long-form methodological text */
[data-testid="stExpanderDetails"] [data-testid="stMarkdownContainer"] p,
[data-testid="stExpanderDetails"] [data-testid="stMarkdownContainer"] li {
  font-family: var(--sa-font-serif); max-width: var(--sa-measure); line-height: 1.65; }
[data-testid="stExpanderDetails"] [data-testid="stMarkdownContainer"] table { font-family: var(--sa-font-sans); font-size: var(--sa-t-ui); }
[data-testid="stExpanderDetails"] [data-testid="stMarkdownContainer"] h4 { font-family: var(--sa-font-sans) !important;
  font-size: 13px !important; letter-spacing: .08em; text-transform: uppercase; color: var(--sa-ink-2) !important; margin: var(--sa-s4) 0 var(--sa-s1) 0 !important; }

/* Empty / error / loading */
.sa-empty { border: 1px dashed var(--sa-line-strong); border-radius: var(--sa-r2); padding: var(--sa-s6) var(--sa-s5);
  text-align: center; background: var(--sa-panel); margin: var(--sa-s4) 0; }
.sa-empty h3 { font-family: var(--sa-font-serif) !important; font-size: var(--sa-t-h3) !important; color: var(--sa-ink) !important; margin: 0 0 var(--sa-s2) 0 !important; padding: 0 !important; }
.sa-empty p { color: var(--sa-ink-2); margin: 0 auto; max-width: 34rem; font-size: var(--sa-t-ui); }
.sa-skeleton { height: 320px; border-radius: var(--sa-r2); background: linear-gradient(90deg, var(--sa-bg-3) 0%, var(--sa-bg-2) 50%, var(--sa-bg-3) 100%);
  background-size: 200% 100%; animation: sa-shimmer 1.6s ease-in-out infinite; margin: var(--sa-s3) 0; }
@keyframes sa-shimmer { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }

/* Footer */
.sa-footer { margin-top: var(--sa-s7); padding-top: var(--sa-s4); border-top: 1px solid var(--sa-line);
  font-size: var(--sa-t-meta); color: var(--sa-ink-2); line-height: 1.6; }
.sa-footer dl { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: var(--sa-s2) var(--sa-s5); margin: 0 0 var(--sa-s3) 0; }
.sa-footer dt { font-size: 11px; letter-spacing: .08em; text-transform: uppercase; color: var(--sa-ink-3); }
.sa-footer dd { margin: 2px 0 0 0; color: var(--sa-ink); }
.sa-footer .sa-disclaimer { max-width: 60rem; color: var(--sa-ink-2); }
.sa-footer a, .sa-link { color: var(--sa-blue); text-decoration: underline; text-underline-offset: 2px; }

/* Navigation cards on overview */
.sa-nav-card { background: var(--sa-panel); border: 1px solid var(--sa-line); border-radius: var(--sa-r2);
  padding: var(--sa-s4) var(--sa-s5) var(--sa-s2) var(--sa-s5); box-shadow: var(--sa-shadow); }
.sa-nav-card p.sa-eyebrow { margin-bottom: var(--sa-s1); font-size: 12px; min-height: 0; color: var(--sa-blue); }
.sa-nav-card h3 { font-family: var(--sa-font-serif) !important; font-size: var(--sa-t-h3) !important; margin: 0 0 var(--sa-s2) 0 !important; padding: 0 !important; color: var(--sa-ink) !important; }
.sa-nav-card p { font-size: var(--sa-t-ui); color: var(--sa-ink-2); margin: 0; line-height: 1.5; min-height: 3em; }

/* Content page links look like links */
[data-testid="stMain"] [data-testid="stPageLink"] a p { color: var(--sa-blue) !important; font-weight: 600; }
[data-testid="stMain"] [data-testid="stPageLink"] a:hover p { text-decoration: underline; }

/* Bordered containers act as chart and form cards */
[data-testid="stMain"] [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"] { border-color: var(--sa-line) !important; }

/* Expander */
[data-testid="stExpander"] details { border-color: var(--sa-line) !important; background: var(--sa-panel); border-radius: var(--sa-r2) !important; }
[data-testid="stExpander"] summary p { font-weight: 600; color: var(--sa-ink) !important; font-size: var(--sa-t-ui) !important; }

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] { background: var(--sa-sidebar); }
[data-testid="stSidebarContent"] { padding-bottom: var(--sa-s5); }
[data-testid="stSidebarUserContent"] { padding-top: 0; }
.sa-brand { padding: 0 0 var(--sa-s4) 0; margin: 0 0 var(--sa-s4) 0; border-bottom: 1px solid rgba(255,255,255,.14); }
[data-testid="stSidebar"] .sa-brand-name { font-family: var(--sa-font-serif); font-size: 20px; line-height: 1.25; font-weight: 600;
  color: var(--sa-sidebar-ink); margin: 0; position: relative; padding-left: 14px; }
[data-testid="stSidebar"] .sa-brand-name::before { content: ""; position: absolute; left: 0; top: 4px; bottom: 4px; width: 3px; background: var(--sa-sidebar-gold); border-radius: 2px; }
[data-testid="stSidebar"] .sa-brand-sub { font-family: var(--sa-font-mono); font-size: 11px !important; letter-spacing: .12em; text-transform: uppercase;
  color: var(--sa-sidebar-muted); margin: 6px 0 0 14px; }
[data-testid="stSidebar"] .sa-nav-group { font-family: var(--sa-font-mono); font-size: 11px !important; letter-spacing: .14em; text-transform: uppercase;
  color: var(--sa-sidebar-muted); font-weight: 600; margin: var(--sa-s5) 0 var(--sa-s1) 0; padding: 0 0 0 12px; }
[data-testid="stSidebar"] .sa-nav-group.is-first { margin-top: var(--sa-s2); }
[data-testid="stSidebar"] [data-testid="stPageLink"] { margin: 0; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {
  border-radius: var(--sa-r1); padding: 6px 12px; margin: 1px 0; min-height: 36px; border-left: 3px solid transparent;
  background: transparent; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p { color: rgba(255,255,255,.88) !important; font-size: 14px !important; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover { background: rgba(255,255,255,.07); }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover p { color: #fff !important; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:focus-visible { outline: 2px solid var(--sa-sidebar-gold); outline-offset: 1px; }
.sa-nav-active { display: flex; align-items: center; min-height: 36px; box-sizing: border-box; padding: 6px 12px 6px 9px;
  margin: 1px 0; border-left: 3px solid var(--sa-sidebar-gold); border-radius: var(--sa-r1);
  background: rgba(226,190,106,.14); color: #fff; font-size: 14px; font-weight: 600; }
[data-testid="stSidebar"] .sa-side-meta { margin-top: var(--sa-s5); padding-top: var(--sa-s4); border-top: 1px solid rgba(255,255,255,.14);
  font-size: 12px !important; line-height: 1.55; color: var(--sa-sidebar-muted); }
[data-testid="stSidebar"] .sa-side-meta dt { font-family: var(--sa-font-mono); font-size: 10px !important; letter-spacing: .12em; text-transform: uppercase; color: rgba(255,255,255,.6); margin-top: var(--sa-s2); }
[data-testid="stSidebar"] .sa-side-meta dd { font-size: 12px !important; line-height: 1.5; margin: 1px 0 0 0; color: rgba(255,255,255,.9); }
.sa-side-meta a { color: var(--sa-sidebar-gold) !important; text-decoration: underline; text-underline-offset: 2px; }
.sa-side-meta a:focus-visible { outline: 2px solid var(--sa-sidebar-gold); outline-offset: 2px; }

/* ---------- Focus and motion ---------- */
[data-testid="stMain"] a:focus-visible, [data-testid="stMain"] button:focus-visible,
[data-testid="stMain"] [role="radio"]:focus-visible, [data-testid="stMain"] [role="tab"]:focus-visible {
  outline: 2px solid var(--sa-blue) !important; outline-offset: 2px !important; }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; scroll-behavior: auto !important; }
}

/* ---------- Responsive ---------- */
@media (max-width: 900px) {
  .sa-result-grid { grid-template-columns: repeat(2, minmax(0,1fr)); }
}
@media (max-width: 640px) {
  [data-testid="stMainBlockContainer"] { padding-left: 1rem; padding-right: 1rem; padding-top: 3.5rem; }
  :root { --sa-t-hero: 25px; --sa-t-h2: 20px; --sa-t-stat: 26px; }
  .sa-result-value { font-size: 42px; }
  .sa-result-grid { grid-template-columns: 1fr; }
  .sa-stat-grid { grid-template-columns: repeat(2, minmax(0,1fr)); }
  .sa-select-card { min-height: 0; }
  .sa-nav-card p { min-height: 0; }
  table.sa-table th, table.sa-table td { padding: 8px 10px; }
}
"""


def _important_font_sizes(css: str) -> str:
    """Mark font sizes in the app's own rules as important.

    Streamlit's markdown container sets ``p { font-size: inherit }`` with a
    class-plus-element selector, which outranks single-class component rules.
    """
    return re.sub(r"font-size:\s*([^;!}]+?)\s*(;|})", r"font-size: \1 !important\2", css)


def _dark_overrides() -> str:
    """Override native widget colors in dark mode (config.toml is light).

    Restricted to documented ``data-testid`` hooks and BaseWeb attributes.
    """
    return """
[data-testid="stApp"] { color-scheme: dark; }
[data-testid="stMain"] label, [data-testid="stMain"] [data-testid="stWidgetLabel"] p,
[data-testid="stMain"] [data-testid="stMarkdownContainer"] { color: var(--sa-ink) !important; }
[data-testid="stMain"] [data-baseweb="select"] > div,
[data-testid="stMain"] [data-baseweb="input"], [data-testid="stMain"] [data-baseweb="input"] input,
[data-testid="stMain"] [data-baseweb="base-input"], [data-testid="stMain"] textarea {
  background: var(--sa-panel) !important; color: var(--sa-ink) !important; border-color: var(--sa-line-strong) !important; }
[data-testid="stMain"] [data-baseweb="select"] * { color: var(--sa-ink) !important; }
[data-testid="stMain"] [data-testid="stSelectbox"] [data-rac][role="group"], [data-testid="stMain"] [data-testid="stMultiSelect"] [data-rac][role="group"],
[data-testid="stMain"] [data-testid="stNumberInputContainer"], [data-testid="stMain"] input[type="text"], [data-testid="stMain"] input[type="number"], [data-testid="stMain"] textarea {
  background: var(--sa-panel) !important; color: var(--sa-ink) !important; border-color: var(--sa-line-strong) !important; }
[data-testid="stMain"] [data-testid="stSelectbox"] button, [data-testid="stMain"] [data-testid="stMultiSelect"] button, [data-testid="stMain"] [data-testid="stNumberInputContainer"] button { color: var(--sa-ink-2) !important; background: transparent !important; }
[role="listbox"], [role="listbox"] [role="option"], [data-rac][role="dialog"] { background: var(--sa-panel) !important; color: var(--sa-ink) !important; }
[role="listbox"] [role="option"][data-focused], [role="listbox"] [role="option"]:hover,
[role="listbox"] [role="option"][aria-selected="true"] { background: var(--sa-bg-3) !important; }
[data-testid="stMain"] [data-testid="stMultiSelect"] [data-rac] span[class] { color: inherit; }
[data-testid="stMain"] [data-baseweb="tag"] { background: var(--sa-bg-3) !important; }
[data-baseweb="popover"] [role="listbox"], [data-baseweb="popover"] ul, [data-baseweb="menu"] {
  background: var(--sa-panel) !important; color: var(--sa-ink) !important; }
[data-baseweb="popover"] li { color: var(--sa-ink) !important; }
[data-baseweb="popover"] li:hover, [data-baseweb="popover"] li[aria-selected="true"] { background: var(--sa-bg-3) !important; }
[data-testid="stMain"] [data-testid="stBaseButton-secondary"], [data-testid="stMain"] [data-testid="stBaseButton-secondaryFormSubmit"],
[data-testid="stMain"] [data-testid="stDownloadButton"] button {
  background: var(--sa-panel) !important; color: var(--sa-ink) !important; border-color: var(--sa-line-strong) !important; }
[data-testid="stMain"] [data-testid="stBaseButton-secondary"] p { color: var(--sa-ink) !important; }
[data-testid="stMain"] [data-testid="stBaseButton-primary"] { background: var(--sa-blue) !important; border-color: var(--sa-blue) !important; color: #0B1F3F !important; }
[data-testid="stMain"] [data-testid="stBaseButton-primary"] p { color: #0B1F3F !important; }
[data-testid="stMain"] [data-baseweb="tab"] p, [data-testid="stMain"] [role="tab"] p { color: var(--sa-ink-2) !important; }
[data-testid="stMain"] [role="tab"][aria-selected="true"] p { color: var(--sa-ink) !important; }
[data-testid="stMain"] [data-baseweb="tab-list"] { border-color: var(--sa-line) !important; }
[data-testid="stMain"] [data-testid="stExpander"] details { background: var(--sa-panel) !important; }
[data-testid="stMain"] [data-testid="stExpander"] summary:hover p { color: var(--sa-blue) !important; }
[data-testid="stMain"] [data-testid="stSliderTickBar"] { color: var(--sa-ink-3) !important; }
[data-testid="stMain"] [data-testid="stSegmentedControl"] button, [data-testid="stMain"] [data-testid="stButtonGroup"] button {
  background: var(--sa-panel) !important; color: var(--sa-ink) !important; border-color: var(--sa-line-strong) !important; }
[data-testid="stMain"] [data-testid="stButtonGroup"] button[aria-checked="true"],
[data-testid="stMain"] [data-testid="stButtonGroup"] button[kind*="Active"] { background: var(--sa-blue-bg) !important; border-color: var(--sa-blue) !important; }
[data-testid="stMain"] hr { border-color: var(--sa-line) !important; }
[data-testid="stTooltipIcon"] svg, [data-testid="stTooltipHoverTarget"] svg { color: var(--sa-ink-3) !important; }
[data-testid="stMain"] [data-testid="stAlertContainer"] { color: var(--sa-ink) !important; }
"""


def apply_theme(theme: str) -> None:
    """Inject global CSS for the active theme (call once per run)."""
    theme = normalize_theme(theme)
    st.html(f"<style>{build_css(theme)}</style>")


def build_css(theme: str) -> str:
    """Return the full CSS string for a theme (used by tests)."""
    theme = normalize_theme(theme)
    return _css_variables(theme) + _important_font_sizes(_BASE_CSS) + (_dark_overrides() if theme == "dark" else "")


def get_plotly_template(theme: str) -> dict:
    """Return a minimal Plotly layout dict for the given theme (legacy helper)."""
    theme = normalize_theme(theme)
    bg = TOKENS["bg_elevated"][theme]
    text = TOKENS["text_primary"][theme]
    grid = TOKENS["border"][theme]
    return {
        "paper_bgcolor": bg,
        "plot_bgcolor": bg,
        "font": {"color": text, "family": FONT_SANS, "size": 13},
        "xaxis": {"gridcolor": grid, "linecolor": grid},
        "yaxis": {"gridcolor": grid, "linecolor": grid},
    }


def get_plotly_base_layout(theme: str) -> dict:
    """Shared Plotly layout. Merge with ``fig.update_layout(**get_plotly_base_layout(theme))``.

    Does not include ``margin`` or ``legend`` so callers can pass their own
    without "multiple values for keyword argument" errors.
    """
    theme = normalize_theme(theme)
    bg = get_color("bg_elevated", theme)
    grid = get_color("border_subtle", theme)
    axis_line = get_color("border_strong", theme)
    text = get_color("text_secondary", theme)
    ink = get_color("text_primary", theme)
    border = get_color("border", theme)
    return {
        "paper_bgcolor": bg,
        "plot_bgcolor": bg,
        "font": {"family": FONT_SANS, "size": 13, "color": text},
        "separators": ", ",
        "xaxis": {
            "gridcolor": grid, "linecolor": axis_line, "zerolinecolor": grid, "showline": True,
            "ticks": "outside", "tickcolor": axis_line, "ticklen": 4,
            "title": {"font": {"size": 13, "color": text}},
        },
        "yaxis": {
            "gridcolor": grid, "linecolor": axis_line, "zerolinecolor": grid, "showline": True,
            "ticks": "outside", "tickcolor": axis_line, "ticklen": 4,
            "title": {"font": {"size": 13, "color": text}},
        },
        "hoverlabel": {
            "bgcolor": bg,
            "bordercolor": border,
            "font": {"family": FONT_SANS, "size": 12, "color": ink},
            "align": "left",
        },
        "colorway": [
            get_color("romantic", theme),
            get_color("workplace", theme),
            get_color("friendship", theme),
            get_color("series_extra_1", theme),
            get_color("series_extra_2", theme),
            get_color("series_extra_3", theme),
            get_color("series_neutral", theme),
        ],
    }


def get_plotly_hover_template(label_col: str, value_col: str, unit: str = "") -> str:
    """Standardized Plotly hover template (expects customdata[0] when used)."""
    unit_str = f" {unit}" if unit else ""
    return (
        f"<b>%{{customdata[0]}}</b><br>{label_col}: %{{x}}<br>{value_col}: %{{y:.2f}}{unit_str}<extra></extra>"
    )
