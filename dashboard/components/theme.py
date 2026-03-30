"""Theme management for the Streamlit dashboard.

Provides dual theme (light/dark) support with sidebar toggle,
CSS injection, Plotly template generation, and color token access.
"""

import streamlit as st

from config.theme_tokens import TOKENS


def render_theme_toggle() -> str:
    """Render a theme toggle button in the sidebar.

    If current theme is 'light', button label is 'Morkt lage'.
    If current theme is 'dark', button label is 'Ljust lage'.
    On click, flips st.session_state.theme and reruns.

    Returns:
        Current theme string ('light' or 'dark').
    """
    if "theme" not in st.session_state:
        st.session_state.theme = "light"

    theme = st.session_state.theme
    label = "Morkt lage" if theme == "light" else "Ljust lage"

    if st.sidebar.button(label, key="theme_toggle"):
        st.session_state.theme = "dark" if theme == "light" else "light"
        st.rerun()

    return st.session_state.theme


def apply_theme(theme: str) -> None:
    """Inject CSS to override Streamlit's default theme.

    Targets [data-testid='stAppViewContainer'] for main background,
    [data-testid='stSidebar'] for sidebar background, and text colors.

    Args:
        theme: 'light' or 'dark'.
    """
    bg_primary = TOKENS["bg_primary"][theme]
    bg_secondary = TOKENS["bg_secondary"][theme]
    text_primary = TOKENS["text_primary"][theme]
    text_secondary = TOKENS["text_secondary"][theme]
    border = TOKENS["border"][theme]

    css = f"""
    [data-testid="stAppViewContainer"] {{
        background-color: {bg_primary};
        color: {text_primary};
    }}
    [data-testid="stSidebar"] {{
        background-color: {bg_secondary};
        color: {text_primary};
    }}
    [data-testid="stSidebar"] .stMarkdown {{
        color: {text_primary};
    }}
    .stMarkdown {{
        color: {text_primary};
    }}
    h1, h2, h3, h4, h5, h6 {{
        color: {text_primary} !important;
    }}
    p, span, li {{
        color: {text_secondary};
    }}
    hr {{
        border-color: {border};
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
    if theme == "dark":
        return {
            "paper_bgcolor": "#0E1117",
            "plot_bgcolor": "#0E1117",
            "font": {"color": "#E2E8F0"},
            "xaxis": {"gridcolor": "#2D3748", "linecolor": "#2D3748"},
            "yaxis": {"gridcolor": "#2D3748", "linecolor": "#2D3748"},
        }
    else:
        return {
            "paper_bgcolor": "#FFFFFF",
            "plot_bgcolor": "#FFFFFF",
            "font": {"color": "#1B2A4A"},
            "xaxis": {"gridcolor": "#E8E8E8", "linecolor": "#E8E8E8"},
            "yaxis": {"gridcolor": "#E8E8E8", "linecolor": "#E8E8E8"},
        }


def get_color(token: str, theme: str) -> str:
    """Get a color value from the design tokens.

    Args:
        token: Token name (e.g., 'romantic', 'accent', 'bg_primary').
        theme: 'light' or 'dark'.

    Returns:
        Hex color string.
    """
    return TOKENS[token][theme]
