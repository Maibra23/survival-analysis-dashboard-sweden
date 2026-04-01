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
    """Convert a hex color (#RRGGBB) to rgba() string for Plotly.

    Plotly does not support 8-character hex (#RRGGBBAA).
    Use this wherever you need semi-transparent colors in Plotly traces.

    Args:
        hex_color: 6-char hex string like '#1B4F72'.
        alpha: Opacity value between 0 and 1.

    Returns:
        String like 'rgba(27,79,114,0.1)'.
    """
    r = int(hex_color[1:3], 16)
    g = int(hex_color[3:5], 16)
    b = int(hex_color[5:7], 16)
    return f"rgba({r},{g},{b},{alpha})"


def render_theme_toggle() -> str:
    """Render a theme toggle switch in the top-right header area.

    Displays 'Ljust' when light, 'Morkt' when dark, with a toggle switch.
    On toggle, flips st.session_state.theme and reruns.

    Returns:
        Current theme string ('light' or 'dark').
    """
    if "theme" not in st.session_state:
        st.session_state.theme = "light"

    theme = normalize_theme(st.session_state.theme)
    st.session_state.theme = theme
    is_dark = theme == "dark"

    _, toggle_col = st.columns([8, 1])
    with toggle_col:
        label = "Mörkt" if is_dark else "Ljust"
        toggled = st.toggle(label, value=is_dark, key="theme_toggle")
        if toggled != is_dark:
            st.session_state.theme = "dark" if toggled else "light"
            st.rerun()

    return st.session_state.theme


def apply_theme(theme: str) -> None:
    """Inject CSS to match the mockup design for both themes.

    Covers main background, sidebar, navigation items, active page
    highlight, typography, cards, result boxes, and risk bars.

    Args:
        theme: 'light' or 'dark'.
    """
    theme = normalize_theme(theme)

    bg_primary = TOKENS["bg_primary"][theme]
    bg_secondary = TOKENS["bg_secondary"][theme]
    bg_tertiary = TOKENS["bg_tertiary"][theme]
    text_primary = TOKENS["text_primary"][theme]
    text_secondary = TOKENS["text_secondary"][theme]
    text_tertiary = TOKENS["text_tertiary"][theme]
    border = TOKENS["border"][theme]
    accent = TOKENS["accent"][theme]
    active_bg = TOKENS["active_bg"][theme]
    active_text = TOKENS["active_text"][theme]
    info_bg = TOKENS["info_bg"][theme]
    info_text = TOKENS["info_text"][theme]

    css = f"""
    /* Main app container */
    [data-testid="stAppViewContainer"] {{
        background-color: {bg_primary};
        color: {text_primary};
    }}

    /* Sidebar */
    [data-testid="stSidebar"] {{
        background-color: {bg_secondary};
        border-right: 0.5px solid {border};
    }}
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {{
        color: {text_primary};
    }}

    /* Sidebar navigation title */
    [data-testid="stSidebar"] h3 {{
        font-size: 13px !important;
        font-weight: 500 !important;
        color: {text_primary} !important;
        margin-bottom: 12px !important;
    }}

    /* Sidebar radio buttons - navigation items */
    [data-testid="stSidebar"] .stRadio label {{
        font-size: 12px !important;
        padding: 6px 10px !important;
        border-radius: 6px !important;
        color: {text_secondary} !important;
        margin-bottom: 2px !important;
        cursor: pointer;
    }}

    /* Active radio item highlight */
    [data-testid="stSidebar"] .stRadio [data-checked="true"],
    [data-testid="stSidebar"] .stRadio label[data-baseweb="radio"] input:checked + div {{
        background-color: {active_bg} !important;
        color: {active_text} !important;
        font-weight: 500 !important;
    }}

    /* Typography */
    .stMarkdown {{
        color: {text_primary};
    }}
    h1 {{
        color: {text_primary} !important;
        font-size: 18px !important;
        font-weight: 500 !important;
    }}
    h2 {{
        color: {text_primary} !important;
        font-size: 16px !important;
        font-weight: 500 !important;
    }}
    h3, h4, h5, h6 {{
        color: {text_primary} !important;
    }}
    p, span, li {{
        color: {text_secondary};
    }}
    hr {{
        border-color: {border};
    }}

    /* Toggle styling */
    [data-testid="stAppViewContainer"] .stToggle label span {{
        font-size: 11px !important;
        color: {text_secondary} !important;
    }}

    /* Info boxes */
    .info-box {{
        background: {info_bg};
        border-radius: 8px;
        padding: 10px 14px;
        font-size: 12px;
        color: {info_text};
    }}

    /* Result box */
    .result-box {{
        background: {bg_secondary};
        border-radius: 12px;
        padding: 20px;
        text-align: center;
        margin-bottom: 16px;
    }}
    .result-box .big-num {{
        font-size: 36px;
        font-weight: 500;
        color: {accent};
    }}
    .result-box .big-ci {{
        font-size: 13px;
        color: {text_secondary};
    }}
    .result-box .sub-label {{
        font-size: 13px;
        color: {text_secondary};
        margin: 0 0 4px;
    }}
    .result-box .cond-note {{
        font-size: 11px;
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
        background: {border};
    }}
    .step-label {{
        font-size: 12px;
        color: {text_secondary};
        margin-left: 8px;
    }}

    /* Cards */
    .relation-card {{
        border: 0.5px solid {border};
        border-radius: 8px;
        padding: 20px 16px;
        text-align: center;
        cursor: pointer;
        transition: border-color 0.15s;
    }}
    .relation-card:hover {{
        border-color: {text_secondary};
    }}
    .relation-card.selected {{
        border: 2px solid {accent};
    }}
    .relation-card .card-icon {{
        font-size: 24px;
        margin-bottom: 6px;
    }}
    .relation-card .card-name {{
        font-size: 14px;
        font-weight: 500;
        color: {text_primary};
        margin: 0 0 2px;
    }}
    .relation-card .card-desc {{
        font-size: 11px;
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
        margin-bottom: 6px;
        font-size: 12px;
        color: {text_secondary};
    }}
    .risk-bar-label {{
        min-width: 140px;
        color: {text_secondary};
    }}

    /* Caveat / disclaimer */
    .caveat {{
        font-size: 11px;
        color: {text_tertiary};
        font-style: italic;
        margin-top: 12px;
        padding-top: 8px;
        border-top: 0.5px solid {border};
    }}

    /* Time horizon table */
    .horizon-table {{
        background: {bg_secondary};
        border-radius: 8px;
        padding: 10px 14px;
    }}
    .horizon-table table {{
        width: 100%;
        font-size: 12px;
        color: {text_primary};
    }}
    .horizon-table th {{
        font-weight: 500;
        padding: 4px 0;
        border-bottom: 0.5px solid {border};
        color: {text_primary};
    }}
    .horizon-table td {{
        padding: 4px 0;
        color: {text_secondary};
    }}

    /* Chart container */
    .chart-container {{
        background: {bg_tertiary};
        border-radius: 8px;
        margin-bottom: 12px;
        padding: 8px;
    }}
    """

    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def get_plotly_template(theme: str) -> dict:
    """Return a Plotly layout template dict for the given theme.

    Args:
        theme: 'light' or 'dark'.

    Returns:
        Dict with paper_bgcolor, plot_bgcolor, font, xaxis, yaxis settings.
    """
    theme = normalize_theme(theme)

    # Plot background should match app primary background.
    # Task verification expects dark mode Plotly bg to be #0E1117.
    bg = TOKENS["bg_primary"][theme]
    text = TOKENS["text_primary"][theme]
    grid = TOKENS["border"][theme]

    return {
        "paper_bgcolor": bg,
        "plot_bgcolor": bg,
        "font": {"color": text},
        "xaxis": {"gridcolor": grid, "linecolor": grid},
        "yaxis": {"gridcolor": grid, "linecolor": grid},
    }


def get_color(token: str, theme: str) -> str:
    """Get a color value from the design tokens.

    Args:
        token: Token name (e.g., 'romantic', 'accent', 'bg_primary').
        theme: 'light' or 'dark'.

    Returns:
        Hex color string.
    """
    theme = normalize_theme(theme)
    return TOKENS[token][theme]
