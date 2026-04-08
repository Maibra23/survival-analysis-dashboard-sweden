"""Theme management for the Streamlit dashboard.

Provides dual theme (light/dark) support with header toggle switch,
CSS injection, Plotly template generation, and color token access.
"""

import streamlit as st

from config.theme_tokens import TOKENS


def normalize_theme(theme: str) -> str:
    """Return a supported theme name."""
    return theme if theme in ("light", "dark") else "light"


def hex_to_rgba(hex_color: str, alpha: float) -> str:
    """Convert a hex color (#RRGGBB) to rgba() string for Plotly."""
    r = int(hex_color[1:3], 16)
    g = int(hex_color[3:5], 16)
    b = int(hex_color[5:7], 16)
    return f"rgba({r},{g},{b},{alpha})"


def render_theme_toggle() -> str:
    """Render a theme toggle switch in the top-right header area."""
    if "theme" not in st.session_state:
        st.session_state.theme = "light"

    theme = normalize_theme(st.session_state.theme)
    st.session_state.theme = theme
    is_dark = theme == "dark"

    # Keep enough width so the label never wraps vertically.
    _, toggle_col = st.columns([6, 2])
    with toggle_col:
        toggled = st.toggle("Mörkt läge", value=is_dark, key="theme_toggle")
        if toggled != is_dark:
            st.session_state.theme = "dark" if toggled else "light"
            st.rerun()

    return st.session_state.theme


def apply_theme(theme: str) -> None:
    """Inject global CSS: typography (Inter), navigation, cards, charts, tables, a11y."""
    theme = normalize_theme(theme)

    bg_primary = TOKENS["bg_primary"][theme]
    bg_secondary = TOKENS["bg_secondary"][theme]
    bg_tertiary = TOKENS["bg_tertiary"][theme]
    bg_elevated = TOKENS["bg_elevated"][theme]
    text_primary = TOKENS["text_primary"][theme]
    text_secondary = TOKENS["text_secondary"][theme]
    text_tertiary = TOKENS["text_tertiary"][theme]
    border = TOKENS["border"][theme]
    border_subtle = TOKENS["border_subtle"][theme]
    accent = TOKENS["accent"][theme]
    active_bg = TOKENS["active_bg"][theme]
    active_text = TOKENS["active_text"][theme]
    info_bg = TOKENS["info_bg"][theme]
    info_text = TOKENS["info_text"][theme]

    font_stack = (
        '"Inter", "SF Pro Display", -apple-system, BlinkMacSystemFont, "Segoe UI", '
        'Roboto, sans-serif'
    )

    css = f"""
    :root {{
      --font-sans: {font_stack};
    }}

    html, body, [data-testid="stAppViewContainer"] {{
      font-family: {font_stack};
    }}

    /* Main app container */
    [data-testid="stAppViewContainer"] {{
        background-color: {bg_primary};
        color: {text_primary};
    }}

    /* Main block: readable line length on ultra-wide */
    .main .block-container {{
        max-width: 1400px;
        padding-top: 1rem;
        padding-bottom: 2rem;
    }}

    /* Sidebar + st.navigation */
    [data-testid="stSidebar"] {{
        background-color: {bg_secondary};
        border-right: 1px solid {border_subtle};
    }}
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {{
        color: {text_primary};
    }}

    /* Navigation links (Streamlit 1.30+) */
    [data-testid="stSidebarNav"] {{
        font-family: {font_stack};
    }}
    [data-testid="stSidebarNav"] a {{
        border-radius: 8px !important;
        padding: 8px 12px !important;
        margin: 2px 0 !important;
        font-size: 13px !important;
        font-weight: 500 !important;
        color: {text_secondary} !important;
    }}
    [data-testid="stSidebarNav"] a:hover {{
        background-color: {bg_tertiary} !important;
        color: {text_primary} !important;
    }}
    [data-testid="stSidebarNav"] a[aria-current="page"] {{
        background-color: {active_bg} !important;
        color: {active_text} !important;
        border-left: 3px solid {accent} !important;
    }}

    /* Nav section labels (Streamlit renders small caps headers) */
    [data-testid="stSidebarNav"] + div,
    [data-testid="stSidebar"] span[data-testid="stCaptionContainer"] {{
        color: {text_tertiary} !important;
        font-size: 11px !important;
        font-weight: 600 !important;
        letter-spacing: 0.06em;
        text-transform: uppercase;
    }}

    /* Legacy sidebar radio (if any) */
    [data-testid="stSidebar"] .stRadio label {{
        font-size: 13px !important;
        padding: 8px 12px !important;
        border-radius: 8px !important;
        color: {text_secondary} !important;
    }}

    /* Typography scale */
    .stMarkdown {{
        color: {text_primary};
    }}
    h1 {{
        color: {text_primary} !important;
        font-size: 28px !important;
        font-weight: 600 !important;
        letter-spacing: -0.02em !important;
        line-height: 1.25 !important;
        margin-bottom: 8px !important;
    }}
    h2 {{
        color: {text_primary} !important;
        font-size: 20px !important;
        font-weight: 600 !important;
        line-height: 1.3 !important;
        margin-top: 24px !important;
        margin-bottom: 8px !important;
    }}
    h3, h4, h5, h6 {{
        color: {text_primary} !important;
        font-size: 16px !important;
        font-weight: 500 !important;
    }}
    p, li {{
        color: {text_secondary};
        font-size: 14px;
        line-height: 1.55;
    }}
    .stCaption, [data-testid="stCaption"] {{
        font-size: 12px !important;
        color: {text_tertiary} !important;
    }}
    span {{
        color: inherit;
    }}
    hr {{
        border-color: {border_subtle};
    }}

    /* Hide Streamlit heading anchor/link icons */
    a.stMarkdownHeaderAnchor {{
        display: none !important;
    }}
    [data-testid="stMarkdownContainer"] a[href^="#"] {{
        display: none !important;
    }}

    /* Toggle */
    [data-testid="stAppViewContainer"] .stToggle label span {{
        font-size: 12px !important;
        color: {text_secondary} !important;
    }}

    /* Dashboard cards */
    .dashboard-card {{
        background: {bg_elevated};
        border: 1px solid {border_subtle};
        border-radius: 12px;
        padding: 24px;
        margin-bottom: 16px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }}

    /* Chart shell: apply to Streamlit blocks that contain Plotly. Split open/close HTML
       divs do not wrap st.plotly_chart (each st.* is a separate DOM node), so we style
       the element-container that actually holds the chart. */
    section.main div.element-container:has([data-testid="stPlotlyChart"]) {{
        background: {bg_tertiary};
        border: 1px solid {border_subtle};
        border-radius: 12px;
        padding: 16px;
        margin-bottom: 16px;
    }}
    .chart-caption {{
        font-size: 12px;
        color: {text_tertiary};
        margin-top: 8px;
    }}

    /* KPI tile */
    .kpi-tile {{
        background: {bg_elevated};
        border: 1px solid {border_subtle};
        border-radius: 12px;
        padding: 20px;
        border-top: 3px solid var(--kpi-accent, {accent});
        min-height: 140px;
    }}
    .kpi-tile-title {{
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        color: {text_secondary};
        margin-bottom: 12px;
    }}
    .kpi-tile-metrics {{
        display: flex;
        flex-wrap: wrap;
        gap: 16px;
    }}
    .kpi-metric-label {{
        font-size: 11px;
        color: {text_tertiary};
    }}
    .kpi-metric-value {{
        font-size: 22px;
        font-weight: 600;
        color: {text_primary};
    }}

    /* Quick action */
    .action-card {{
        border: 1px solid {border_subtle};
        border-radius: 12px;
        padding: 20px;
        text-align: center;
        background: {bg_secondary};
        transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }}
    .action-card:hover {{
        border-color: {accent};
        box-shadow: 0 4px 12px rgba(0,0,0,0.06);
    }}
    .action-card h4 {{
        margin: 0 0 6px 0;
        font-size: 15px !important;
    }}
    .action-card p {{
        margin: 0;
        font-size: 13px;
    }}

    /* Info boxes */
    .info-box {{
        background: {info_bg};
        border-radius: 8px;
        padding: 12px 16px;
        font-size: 13px;
        color: {info_text};
        border: 1px solid {border_subtle};
    }}

    /* Result box */
    .result-box {{
        background: {bg_secondary};
        border-radius: 12px;
        padding: 24px;
        text-align: center;
        margin-bottom: 16px;
        border: 1px solid {border_subtle};
    }}
    .result-box .big-num {{
        font-size: 40px;
        font-weight: 600;
        color: {accent};
    }}
    .result-box .big-ci {{
        font-size: 13px;
        color: {text_secondary};
    }}
    .result-box .sub-label {{
        font-size: 14px;
        color: {text_secondary};
        margin: 0 0 4px;
    }}
    .result-box .cond-note {{
        font-size: 12px;
        color: {text_tertiary};
        margin: 8px 0 0;
    }}

    /* Step indicator */
    .step-indicator {{
        display: flex;
        align-items: center;
        gap: 8px;
        margin-bottom: 16px;
    }}
    .step-dot {{
        width: 28px;
        height: 28px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 13px;
        font-weight: 500;
    }}
    .step-dot.done {{
        background: {TOKENS["success_bg"][theme]};
        color: {TOKENS["success_text"][theme]};
    }}
    .step-dot.current {{
        background: {info_bg};
        color: {info_text};
    }}
    .step-dot.pending {{
        background: {bg_secondary};
        color: {text_tertiary};
    }}
    .step-line {{
        width: 24px;
        height: 1px;
        background: {border_subtle};
    }}
    .step-label {{
        font-size: 12px;
        color: {text_secondary};
        margin-left: 8px;
    }}

    /* Relation / domain cards */
    .relation-card {{
        border: 1px solid {border_subtle};
        border-radius: 12px;
        padding: 20px 16px;
        text-align: center;
        cursor: pointer;
        transition: border-color 0.15s, box-shadow 0.15s;
        background: {bg_elevated};
    }}
    .relation-card:hover {{
        border-color: {accent};
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    }}
    .relation-card.selected {{
        border: 2px solid {accent};
    }}
    .relation-card .card-icon {{
        font-size: 24px;
        margin-bottom: 6px;
    }}
    .relation-card .card-name {{
        font-size: 15px;
        font-weight: 600;
        color: {text_primary};
        margin: 0 0 4px;
    }}
    .relation-card .card-desc {{
        font-size: 12px;
        color: {text_secondary};
        margin: 0;
    }}

    /* Badge */
    .badge {{
        display: inline-block;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 11px;
        font-weight: 500;
    }}
    .badge-success {{
        background: {TOKENS["success_bg"][theme]};
        color: {TOKENS["success_text"][theme]};
    }}
    .badge-danger {{
        background: {TOKENS["danger_bg"][theme]};
        color: {TOKENS["danger_text"][theme]};
    }}

    /* Risk bars */
    .risk-bar {{
        display: flex;
        align-items: center;
        gap: 8px;
        margin-bottom: 8px;
        font-size: 13px;
        color: {text_secondary};
    }}
    .risk-bar-label {{
        min-width: 140px;
        color: {text_secondary};
    }}

    /* Caveat */
    .caveat {{
        font-size: 12px;
        color: {text_tertiary};
        font-style: italic;
        margin-top: 12px;
        padding-top: 8px;
        border-top: 1px solid {border_subtle};
    }}

    /* Horizon table */
    .horizon-table {{
        background: {bg_secondary};
        border-radius: 8px;
        padding: 12px 16px;
        border: 1px solid {border_subtle};
    }}
    .horizon-table table {{
        width: 100%;
        font-size: 13px;
        color: {text_primary};
    }}
    .horizon-table th {{
        font-weight: 600;
        padding: 6px 0;
        border-bottom: 1px solid {border_subtle};
        color: {text_primary};
    }}
    .horizon-table td {{
        padding: 6px 0;
        color: {text_secondary};
    }}

    /* Dataframe / table striping */
    [data-testid="stDataFrame"] {{
        border-radius: 8px;
        overflow: hidden;
        border: 1px solid {border_subtle};
    }}

    /* Focus visible for a11y */
    a:focus-visible, button:focus-visible, [role="button"]:focus-visible {{
        outline: 2px solid {accent};
        outline-offset: 2px;
    }}
    """

    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def get_plotly_template(theme: str) -> dict:
    """Return a Plotly layout template dict for the given theme."""
    theme = normalize_theme(theme)
    bg = TOKENS["bg_primary"][theme]
    text = TOKENS["text_primary"][theme]
    grid = TOKENS["border"][theme]
    font_family = (
        "Inter, SF Pro Display, -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif"
    )

    return {
        "paper_bgcolor": bg,
        "plot_bgcolor": bg,
        "font": {"color": text, "family": font_family, "size": 13},
        "xaxis": {"gridcolor": grid, "linecolor": grid},
        "yaxis": {"gridcolor": grid, "linecolor": grid},
    }


def get_color(token: str, theme: str) -> str:
    """Get a color value from the design tokens."""
    theme = normalize_theme(theme)
    return TOKENS[token][theme]
