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


def ensure_theme() -> str:
    """Initialize session theme and return the active theme name (no widgets)."""
    if "theme" not in st.session_state:
        st.session_state.theme = "light"
    theme = normalize_theme(st.session_state.theme)
    st.session_state.theme = theme
    return theme


def render_theme_toggle() -> None:
    """Render the dark-mode toggle in the sidebar (no wide empty columns)."""
    theme = normalize_theme(st.session_state.get("theme", "light"))
    st.session_state.theme = theme
    is_dark = theme == "dark"
    toggled = st.toggle("Mörkt läge", value=is_dark, key="theme_toggle")
    if toggled != is_dark:
        st.session_state.theme = "dark" if toggled else "light"
        st.rerun()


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
    gold_accent = TOKENS["gold_accent"][theme]
    sidebar_bg = TOKENS["sidebar_bg"][theme]
    sidebar_text = TOKENS["sidebar_text"][theme]
    sidebar_muted = TOKENS["sidebar_text_muted"][theme]
    risk_low_c = TOKENS["risk_low"][theme]
    risk_medium_c = TOKENS["risk_medium"][theme]
    risk_high_c = TOKENS["risk_high"][theme]
    bg_app = TOKENS["bg_app"][theme]
    gold_active_bg = hex_to_rgba(gold_accent, 0.18)
    gold_hover_bg = hex_to_rgba(gold_accent, 0.1)
    # Sidebar is always navy; use the lighter gold for section labels in both app themes
    sidebar_gold_bright = TOKENS["gold_accent"]["dark"]
    # High-contrast primary text for nav rows (Streamlit may nest label in span/p)
    sidebar_nav_link_text = "#FFFFFF"

    dark_widget_css = ""
    if theme == "dark":
        dark_widget_css = f"""
    /* ── Dark mode: override Streamlit CSS variables so all native components go dark ── */
    :root {{
        --background-color: {bg_primary} !important;
        --secondary-background-color: {bg_secondary} !important;
        --text-color: {text_primary} !important;
        --primary-color: {accent} !important;
    }}

    /* Text inputs / number inputs */
    section.main [data-testid="stTextInput"] input,
    section.main [data-testid="stNumberInput"] input {{
        color: {text_primary} !important;
        background-color: {bg_elevated} !important;
        border-color: {border_subtle} !important;
        caret-color: {text_primary} !important;
    }}
    section.main [data-testid="stTextArea"] textarea {{
        color: {text_primary} !important;
        background-color: {bg_elevated} !important;
        border-color: {border_subtle} !important;
    }}

    /* Selectbox / MultiSelect: control row */
    section.main [data-testid="stSelectbox"] div[data-baseweb="select"] > div,
    section.main [data-testid="stMultiSelect"] div[data-baseweb="select"] > div {{
        background-color: {bg_elevated} !important;
        border-color: {border_subtle} !important;
        color: {text_primary} !important;
    }}
    /* MultiSelect chips/tags */
    section.main [data-testid="stMultiSelect"] span[data-baseweb="tag"] {{
        background-color: {bg_tertiary} !important;
        color: {text_primary} !important;
    }}
    section.main [data-testid="stMultiSelect"] span[data-baseweb="tag"] span,
    section.main [data-testid="stMultiSelect"] span[data-baseweb="tag"] svg {{
        color: {text_primary} !important;
        fill: {text_secondary} !important;
    }}

    /* Dropdown/select popup overlays (portaled to body, outside section.main) */
    [data-baseweb="popover"] [data-baseweb="menu"],
    ul[data-testid="stSelectboxVirtualDropdown"],
    ul[data-testid="stMultiSelectDropdown"] {{
        background-color: {bg_elevated} !important;
        border: 1px solid {border_subtle} !important;
    }}
    [data-baseweb="popover"] [data-baseweb="menu"] li,
    ul[data-testid="stSelectboxVirtualDropdown"] li,
    ul[data-testid="stMultiSelectDropdown"] li {{
        background-color: {bg_elevated} !important;
        color: {text_primary} !important;
    }}
    [data-baseweb="popover"] [data-baseweb="menu"] li:hover,
    ul[data-testid="stSelectboxVirtualDropdown"] li:hover,
    ul[data-testid="stMultiSelectDropdown"] li:hover {{
        background-color: {bg_tertiary} !important;
    }}
    [data-baseweb="popover"] [data-baseweb="menu"] li[aria-selected="true"],
    ul[data-testid="stSelectboxVirtualDropdown"] li[aria-selected="true"],
    ul[data-testid="stMultiSelectDropdown"] li[aria-selected="true"] {{
        background-color: {active_bg} !important;
        color: {active_text} !important;
    }}

    /* Widget labels */
    section.main [data-testid="stSelectbox"] label,
    section.main [data-testid="stMultiSelect"] label,
    section.main [data-testid="stTextInput"] label,
    section.main [data-testid="stNumberInput"] label,
    section.main [data-testid="stTextArea"] label {{
        color: {text_secondary} !important;
    }}
    section.main [data-testid="stSlider"] label,
    section.main [data-testid="stSlider"] [data-testid="stWidgetLabel"] {{
        color: {text_secondary} !important;
    }}
    section.main [data-testid="stDateInput"] label {{
        color: {text_secondary} !important;
    }}
    section.main [data-testid="stDateInput"] input {{
        color: {text_primary} !important;
        background-color: {bg_elevated} !important;
    }}
    section.main [data-testid="stRadio"] label,
    section.main [data-testid="stCheckbox"] label {{
        color: {text_secondary} !important;
    }}

    /* Expander */
    section.main [data-testid="stExpander"] summary,
    section.main [data-testid="stExpander"] summary span {{
        color: {text_primary} !important;
    }}
    section.main [data-testid="stExpander"] details {{
        background-color: {bg_elevated} !important;
        border: 1px solid {border_subtle} !important;
        border-radius: 8px !important;
    }}
    section.main [data-testid="stExpander"] [data-testid="stMarkdownContainer"],
    section.main [data-testid="stExpander"] [data-testid="stVerticalBlock"] {{
        background-color: transparent !important;
        color: {text_secondary} !important;
    }}

    /* Metrics */
    section.main [data-testid="stMetric"] label,
    section.main [data-testid="stMetric"] [data-testid="stMetricLabel"] {{
        color: {text_secondary} !important;
    }}
    section.main [data-testid="stMetric"] [data-testid="stMetricValue"] {{
        color: {text_primary} !important;
    }}
    section.main [data-testid="stMetric"] [data-testid="stMetricDelta"] {{
        color: {text_tertiary} !important;
    }}

    /* Tabs */
    section.main [data-testid="stTabs"] [data-testid="stHorizontalBlock"] {{
        background-color: transparent !important;
    }}
    section.main [data-testid="stTabs"] button {{
        color: {text_secondary} !important;
        background-color: transparent !important;
    }}
    section.main [data-testid="stTabs"] [aria-selected="true"] {{
        color: {text_primary} !important;
    }}
    section.main [data-testid="stTabs"] [data-testid="stTabContent"] {{
        background-color: transparent !important;
    }}

    /* Container (st.container / st.container(border=True)) */
    section.main [data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: {bg_elevated} !important;
        border-color: {border_subtle} !important;
    }}
    section.main [data-testid="stVerticalBlockBorderWrapper"] > div {{
        background-color: transparent !important;
    }}

    /* Dataframe: outer wrapper + AG Grid internals */
    section.main [data-testid="stDataFrame"] {{
        background-color: {bg_elevated} !important;
    }}
    section.main [data-testid="stDataFrame"] .ag-root-wrapper,
    section.main [data-testid="stDataFrame"] .ag-body-viewport,
    section.main [data-testid="stDataFrame"] .ag-center-cols-container {{
        background-color: {bg_elevated} !important;
        border-color: {border_subtle} !important;
    }}
    section.main [data-testid="stDataFrame"] .ag-header,
    section.main [data-testid="stDataFrame"] .ag-header-row {{
        background-color: {bg_secondary} !important;
        border-color: {border_subtle} !important;
    }}
    section.main [data-testid="stDataFrame"] .ag-header-cell-text,
    section.main [data-testid="stDataFrame"] .ag-header-cell-label {{
        color: {text_secondary} !important;
    }}
    section.main [data-testid="stDataFrame"] .ag-row {{
        background-color: {bg_elevated} !important;
        border-color: {border_subtle} !important;
        color: {text_primary} !important;
    }}
    section.main [data-testid="stDataFrame"] .ag-row-odd {{
        background-color: {bg_tertiary} !important;
    }}
    section.main [data-testid="stDataFrame"] .ag-row:hover {{
        background-color: {active_bg} !important;
    }}
    section.main [data-testid="stDataFrame"] .ag-cell {{
        color: {text_primary} !important;
        border-color: {border_subtle} !important;
    }}

    /* Buttons */
    section.main .stDownloadButton button,
    section.main [data-testid="baseButton-secondary"] {{
        color: {text_primary} !important;
        background-color: {bg_elevated} !important;
        border-color: {border_subtle} !important;
    }}
    section.main [data-testid="stBaseButton-primary"] {{
        color: {bg_primary} !important;
        background-color: {accent} !important;
        border-color: {accent} !important;
    }}

    /* Form */
    section.main [data-testid="stForm"] {{
        border-color: {border_subtle} !important;
        background-color: {bg_elevated} !important;
    }}

    /* st.columns: ensure transparent background so stMain dark bg shows through */
    section.main [data-testid="column"] {{
        background-color: transparent !important;
    }}

    /* Spinner / status widgets */
    section.main [data-testid="stStatusWidget"],
    section.main [data-testid="stSpinner"] {{
        color: {text_secondary} !important;
    }}

    /* Caption / small text in main */
    section.main [data-testid="stCaption"] {{
        color: {text_tertiary} !important;
    }}

    /* Markdown paragraphs and lists in main content */
    section.main [data-testid="stMarkdownContainer"] p,
    section.main [data-testid="stMarkdownContainer"] li,
    section.main [data-testid="stMarkdownContainer"] ol,
    section.main [data-testid="stMarkdownContainer"] ul {{
        color: {text_secondary} !important;
    }}
    section.main [data-testid="stMarkdownContainer"] h1,
    section.main [data-testid="stMarkdownContainer"] h2,
    section.main [data-testid="stMarkdownContainer"] h3,
    section.main [data-testid="stMarkdownContainer"] strong {{
        color: {text_primary} !important;
    }}
    section.main [data-testid="stMarkdownContainer"] code {{
        background-color: {bg_tertiary} !important;
        color: {text_primary} !important;
        border: 1px solid {border_subtle} !important;
    }}
    section.main [data-testid="stMarkdownContainer"] a {{
        color: {accent} !important;
    }}

    /* Slider track and thumb */
    section.main [data-testid="stSlider"] [data-testid="stTickBarMin"],
    section.main [data-testid="stSlider"] [data-testid="stTickBarMax"] {{
        color: {text_tertiary} !important;
    }}

    /* Checkbox: tick and unchecked state */
    section.main [data-testid="stCheckbox"] input:not(:checked) + div {{
        background-color: {bg_elevated} !important;
        border-color: {border_subtle} !important;
    }}
    """

    font_stack = (
        '"Inter", "SF Pro Display", -apple-system, BlinkMacSystemFont, "Segoe UI", '
        'Roboto, sans-serif'
    )
    mono_stack = "'IBM Plex Mono', ui-monospace, monospace"

    css = f"""
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Inter:wght@300;400;600;700&display=swap');

    :root {{
      --font-sans: {font_stack};
      --font-mono: {mono_stack};
      --kri-pad-x: 1.5rem;
      --kri-pad-y: 2rem;
      --kri-label-upper: 11px;
      --kri-label-track: 1.5px;
      --gold-accent: {gold_accent};
      --risk-low: {risk_low_c};
      --risk-medium: {risk_medium_c};
      --risk-high: {risk_high_c};
    }}

    html, body, [data-testid="stAppViewContainer"] {{
      font-family: {font_stack};
    }}

    /* Main content area (KRI-style light canvas) */
    [data-testid="stMain"] {{
        background-color: {bg_app};
        color: {text_primary};
    }}

    [data-testid="stAppViewContainer"] {{
        color: {text_primary};
    }}

    /* Main block: readable line length on ultra-wide */
    .main .block-container {{
        max-width: 1400px;
        padding: var(--kri-pad-y) var(--kri-pad-x) 2rem var(--kri-pad-x);
    }}

    /* Typography: mono + eyebrow (KRI) */
    .mono, .num {{
      font-family: var(--font-mono);
      font-variant-numeric: tabular-nums;
    }}
    .eyebrow {{
      font-size: var(--kri-label-upper);
      letter-spacing: var(--kri-label-track);
      text-transform: uppercase;
      color: {gold_accent};
      font-weight: 600;
      margin: 0 0 6px 0;
    }}

    /* Page / card / KPI / footer components */
    .page-header {{
      display: flex;
      flex-wrap: wrap;
      align-items: flex-start;
      justify-content: space-between;
      gap: 1rem 2rem;
      padding-bottom: 0.875rem;
      margin-bottom: 1rem;
      margin-top: 0;
      border-bottom: 1px solid {border_subtle};
    }}
    .page-header-left {{ flex: 1 1 min(280px, 100%); min-width: 0; }}
    .page-header-product {{
      font-size: 13px;
      font-weight: 600;
      letter-spacing: 0.02em;
      color: {text_secondary};
      margin: 0 0 10px 0;
      line-height: 1.35;
    }}
    h1.page-title {{
      color: {text_primary} !important;
      font-size: clamp(22px, 5vw, 28px) !important;
      font-weight: 600 !important;
      margin: 0 0 6px 0 !important;
    }}
    .page-sub {{
      font-size: 14px;
      color: {text_secondary};
      margin: 0;
      line-height: 1.45;
    }}
    .header-meta {{
      text-align: right;
      flex: 0 0 auto;
    }}
    .header-meta-period {{
      font-size: clamp(18px, 4vw, 22px);
      font-weight: 300;
      color: {text_primary};
      line-height: 1.2;
    }}

    .card-header {{
      display: flex;
      flex-wrap: wrap;
      align-items: flex-end;
      justify-content: space-between;
      gap: 8px 16px;
      padding-bottom: 10px;
      margin-bottom: 12px;
      border-bottom: 1px solid {border_subtle};
    }}
    .card-title {{
      font-size: 16px;
      font-weight: 600;
      color: {text_primary};
      margin: 0;
    }}
    .card-subtitle {{
      font-size: 13px;
      color: {text_secondary};
      margin: 4px 0 0 0;
    }}
    .card-tag {{
      font-family: var(--font-mono);
      font-size: 10px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      padding: 4px 10px;
      border-radius: 999px;
      border: 1px solid {hex_to_rgba(gold_accent, 0.45)};
      color: {gold_accent};
      background: {hex_to_rgba(gold_accent, 0.08)};
    }}

    .kpi-card {{
      position: relative;
      background: {bg_elevated};
      border: 1px solid {border_subtle};
      border-radius: 12px;
      padding: 18px 18px 18px 22px;
      min-height: 120px;
      box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }}
    .kpi-card::before {{
      content: "";
      position: absolute;
      left: 0;
      top: 12px;
      bottom: 12px;
      width: 3px;
      border-radius: 2px;
      background: var(--kpi-bar, {accent});
    }}
    .kpi-card--primary {{ --kpi-bar: {accent}; }}
    .kpi-card--gold {{ --kpi-bar: {gold_accent}; }}
    .kpi-card--danger {{ --kpi-bar: {risk_high_c}; }}
    .kpi-card--success {{ --kpi-bar: {risk_low_c}; }}
    .kpi-label {{
      font-size: var(--kri-label-upper);
      letter-spacing: var(--kri-label-track);
      text-transform: uppercase;
      color: {text_secondary};
      font-weight: 600;
      margin-bottom: 10px;
    }}
    .kpi-value-row {{
      display: flex;
      align-items: baseline;
      flex-wrap: wrap;
      gap: 4px 8px;
    }}
    .kpi-value {{
      font-family: var(--font-mono);
      font-size: clamp(24px, 4vw, 32px);
      font-weight: 600;
      color: {text_primary};
      line-height: 1.1;
    }}
    .kpi-unit {{
      font-family: var(--font-mono);
      font-size: 14px;
      color: {text_secondary};
    }}
    .kpi-delta {{
      font-size: 13px;
      margin-top: 8px;
    }}
    .kpi-delta.delta-up {{ color: {risk_low_c}; }}
    .kpi-delta.delta-down {{ color: {risk_high_c}; }}
    .kpi-delta.delta-flat {{ color: {text_secondary}; }}

    .footer-note {{
      margin-top: 2rem;
      padding-top: 1rem;
      border-top: 1px solid {border_subtle};
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px 16px;
      font-size: 12px;
      color: {text_tertiary};
    }}
    .footer-note code {{
      font-family: var(--font-mono);
      font-size: 11px;
      padding: 2px 8px;
      border-radius: 6px;
      background: {bg_tertiary};
      border: 1px solid {border_subtle};
      color: {text_secondary};
    }}

    .nav-section {{
      font-size: var(--kri-label-upper);
      letter-spacing: var(--kri-label-track);
      text-transform: uppercase;
      color: {gold_accent};
      font-weight: 700;
      margin: 16px 0 8px 0;
    }}

    .brand-mark {{
      margin-bottom: 18px;
      padding-bottom: 16px;
      border-bottom: 1px solid rgba(255,255,255,0.12);
    }}
    [data-testid="stSidebar"] div[data-testid="column"] .stToggle,
    [data-testid="stSidebar"] .stToggle {{
      margin-bottom: 18px;
      padding-bottom: 4px;
      min-height: 44px;
    }}
    [data-testid="stSidebar"] .stToggle label span {{
      color: {sidebar_text} !important;
      font-size: 13px !important;
      font-weight: 500 !important;
    }}
    .brand-mark-inner {{
      position: relative;
      padding-left: 18px;
    }}
    .brand-mark-inner::before {{
      content: "";
      position: absolute;
      left: 0;
      top: 2px;
      width: 4px;
      height: 16px;
      background: {gold_accent};
      border-radius: 1px;
    }}
    .brand-title {{
      color: {sidebar_text};
      font-size: 17px;
      font-weight: 700;
      letter-spacing: -0.02em;
      margin: 0;
    }}
    .brand-sub {{
      color: {sidebar_muted};
      font-size: 12px;
      margin: 4px 0 0 0;
    }}
    /* Stronger than .stMarkdown p in sidebar — single-line brand identity */
    [data-testid="stSidebar"] .brand-mark .brand-title {{
      color: {sidebar_text} !important;
    }}

    .risk-pill {{
      display: inline-block;
      padding: 2px 10px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }}
    .risk-pill--low {{
      color: {risk_low_c};
      background: {hex_to_rgba(risk_low_c, 0.15)};
      border: 1px solid {hex_to_rgba(risk_low_c, 0.35)};
    }}
    .risk-pill--medium {{
      color: {risk_medium_c};
      background: {hex_to_rgba(risk_medium_c, 0.15)};
      border: 1px solid {hex_to_rgba(risk_medium_c, 0.35)};
    }}
    .risk-pill--high {{
      color: {risk_high_c};
      background: {hex_to_rgba(risk_high_c, 0.15)};
      border: 1px solid {hex_to_rgba(risk_high_c, 0.35)};
    }}

    .kri-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }}
    .kri-table thead th {{
      font-size: var(--kri-label-upper);
      letter-spacing: var(--kri-label-track);
      text-transform: uppercase;
      font-weight: 600;
      color: {text_secondary};
      text-align: left;
      padding: 10px 12px;
      border-bottom: 2px solid {text_primary};
    }}
    .kri-table tbody td {{
      padding: 10px 12px;
      border-bottom: 1px solid {border_subtle};
      color: {text_secondary};
    }}
    .kri-table tbody tr:hover {{
      background: {bg_tertiary};
    }}
    .kri-table .num {{
      text-align: right;
    }}

    .sidebar-footer {{
      margin-top: 20px;
      padding-top: 18px;
      border-top: 1px solid rgba(255,255,255,0.12);
      font-size: 12px;
      line-height: 1.5;
      color: rgba(255, 255, 255, 0.82);
    }}
    .sidebar-footer strong {{
      color: {sidebar_text};
      font-weight: 600;
    }}
    .sidebar-footer a {{
      color: {gold_accent} !important;
    }}

    /* Sidebar + st.navigation — dark navy (KRI) */
    [data-testid="stSidebar"] {{
        background-color: {sidebar_bg};
        border-right: 1px solid rgba(255,255,255,0.08);
        min-width: 260px;
        width: 260px;
        padding: var(--kri-pad-y) var(--kri-pad-x) 20px var(--kri-pad-x);
        box-sizing: border-box;
    }}
    [data-testid="stSidebarContent"] {{
        color: {sidebar_text};
    }}

    /* Hide built-in multipage nav list; custom flat nav uses section labels + st.page_link */
    [data-testid="stSidebar"] [data-testid="stSidebarNav"] {{
        display: none !important;
    }}

    /* Soft section labels (Utforska / Analys / Validering) — non-interactive dividers */
    [data-testid="stSidebar"] .sidebar-nav-section-label {{
        color: {sidebar_gold_bright} !important;
        font-size: 12px !important;
        font-weight: 700 !important;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        margin: 16px 0 8px 0;
        padding: 0;
        line-height: 1.35;
        opacity: 1 !important;
    }}
    [data-testid="stSidebar"] .sidebar-nav-section-label--first {{
        margin-top: 6px;
    }}

    /* Flat nav page links (widget rows, not markdown footer links) */
    [data-testid="stSidebar"] [data-testid="stElementContainer"] a,
    [data-testid="stSidebar"] a[data-testid^="stPageLink"],
    [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] a {{
        border-radius: 8px !important;
        padding: 10px 12px !important;
        margin: 3px 0 !important;
        min-height: 44px !important;
        box-sizing: border-box !important;
        display: flex !important;
        align-items: center !important;
        font-size: 14px !important;
        line-height: 1.35 !important;
        font-weight: 500 !important;
        color: {sidebar_nav_link_text} !important;
        border-left: 3px solid transparent !important;
        text-decoration: none !important;
        cursor: pointer !important;
        -webkit-text-fill-color: {sidebar_nav_link_text} !important;
    }}
    [data-testid="stSidebar"] [data-testid="stElementContainer"] a *,
    [data-testid="stSidebar"] a[data-testid^="stPageLink"] *,
    [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] a * {{
        color: inherit !important;
        -webkit-text-fill-color: inherit !important;
        opacity: 1 !important;
    }}
    [data-testid="stSidebar"] [data-testid="stElementContainer"] a:hover,
    [data-testid="stSidebar"] a[data-testid^="stPageLink"]:hover,
    [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] a:hover {{
        background-color: {gold_hover_bg} !important;
        color: {sidebar_nav_link_text} !important;
        -webkit-text-fill-color: {sidebar_nav_link_text} !important;
    }}
    [data-testid="stSidebar"] [data-testid="stElementContainer"] a[aria-current="page"],
    [data-testid="stSidebar"] [data-testid="stElementContainer"] a[aria-selected="true"],
    [data-testid="stSidebar"] a[data-testid^="stPageLink"][aria-current="page"],
    [data-testid="stSidebar"] a[data-testid^="stPageLink"][aria-selected="true"],
    [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] a[aria-current="page"],
    [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] a[aria-selected="true"] {{
        background-color: {gold_active_bg} !important;
        color: {sidebar_nav_link_text} !important;
        -webkit-text-fill-color: {sidebar_nav_link_text} !important;
        border-left: 3px solid {sidebar_gold_bright} !important;
        font-weight: 600 !important;
    }}
    [data-testid="stSidebar"] [data-testid="stElementContainer"] a:focus-visible,
    [data-testid="stSidebar"] a[data-testid^="stPageLink"]:focus-visible,
    [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] a:focus-visible {{
        outline: 2px solid {sidebar_gold_bright};
        outline-offset: 2px;
    }}

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {{
        color: {sidebar_text};
    }}
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] a {{
        color: {gold_accent} !important;
        text-decoration: none !important;
        cursor: pointer;
        font-weight: 500;
    }}
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] a:hover {{
        text-decoration: underline !important;
    }}
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] a:focus-visible {{
        outline: 2px solid {gold_accent};
        outline-offset: 2px;
        border-radius: 2px;
    }}

    /* Navigation links (Streamlit 1.30+) */
    /* Blanket rule: make ALL sidebar nav text and Material icons white */
    [data-testid="stSidebarNav"],
    [data-testid="stSidebarNav"] *,
    [data-testid="stSidebar"] [data-testid="stSidebarNav"] span,
    [data-testid="stSidebar"] [data-testid="stSidebarNav"] p,
    [data-testid="stSidebar"] [data-testid="stSidebarNav"] div {{
        color: {sidebar_text} !important;
        font-family: {font_stack};
    }}
    /* Material icons inside nav links */
    [data-testid="stSidebarNav"] a svg,
    [data-testid="stSidebarNav"] a [data-testid="stIconMaterial"] {{
        color: {sidebar_text} !important;
        fill: {sidebar_text} !important;
        opacity: 0.85;
    }}
    [data-testid="stSidebarNav"] a[aria-current="page"] svg,
    [data-testid="stSidebarNav"] a[aria-selected="true"] svg,
    [data-testid="stSidebarNav"] a[aria-current="page"] [data-testid="stIconMaterial"],
    [data-testid="stSidebarNav"] a[aria-selected="true"] [data-testid="stIconMaterial"] {{
        color: {gold_accent} !important;
        fill: {gold_accent} !important;
        opacity: 1;
    }}
    [data-testid="stSidebarNav"] a {{
        border-radius: 8px !important;
        padding: 10px 14px !important;
        margin: 3px 0 !important;
        min-height: 40px !important;
        box-sizing: border-box !important;
        display: flex !important;
        align-items: center !important;
        font-size: 13px !important;
        line-height: 1.35 !important;
        font-weight: 500 !important;
        color: {sidebar_text} !important;
        border-left: 3px solid transparent !important;
        text-decoration: none !important;
    }}
    [data-testid="stSidebarNav"] a:hover {{
        background-color: {gold_hover_bg} !important;
        color: {sidebar_text} !important;
    }}
    [data-testid="stSidebarNav"] a[aria-current="page"],
    [data-testid="stSidebarNav"] a[aria-selected="true"] {{
        background-color: {gold_active_bg} !important;
        color: {sidebar_text} !important;
        border-left: 3px solid {gold_accent} !important;
        font-weight: 600 !important;
    }}

    /* Nav section labels in sidebar — gold, title-style (Swedish Utforska / Analys / Validering) */
    [data-testid="stSidebarNav"] ul li > div:first-child,
    [data-testid="stSidebarNav"] ul li > div:first-child *,
    [data-testid="stSidebarNav"] [data-testid="stSidebarNavSeparatorHeader"],
    [data-testid="stSidebarNav"] [data-testid="stSidebarNavSeparatorHeader"] *,
    [data-testid="stSidebar"] span[data-testid="stCaptionContainer"] {{
        color: {gold_accent} !important;
        font-size: 11px !important;
        font-weight: 700 !important;
        letter-spacing: 0.06em;
        text-transform: none;
    }}

    /* Legacy sidebar radio (if any) */
    [data-testid="stSidebar"] .stRadio label {{
        font-size: 13px !important;
        padding: 8px 12px !important;
        border-radius: 8px !important;
        color: {sidebar_text} !important;
    }}
    /* Do not dim brand or nav section labels (higher-specificity .stMarkdown p was washing them out) */
    [data-testid="stSidebar"] .stMarkdown p:not(.sidebar-nav-section-label):not(.brand-title):not(.brand-sub),
    [data-testid="stSidebar"] .stMarkdown li {{
        color: rgba(255, 255, 255, 0.78);
    }}

    /* Typography scale */
    .stMarkdown {{
        color: {text_primary};
    }}
    h1 {{
        color: {text_primary} !important;
        font-size: clamp(22px, 5vw, 28px) !important;
        font-weight: 600 !important;
        letter-spacing: -0.02em !important;
        line-height: 1.25 !important;
        margin-bottom: 8px !important;
    }}
    h2 {{
        color: {text_primary} !important;
        font-size: clamp(18px, 3.5vw, 20px) !important;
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

    /* Sliders: extra vertical padding for easier touch targets */
    section.main [data-testid="stSlider"] {{
        padding: 8px 0;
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

    /* Snabbval på översikt: informationskort utan klickbar stil */
    .snabbval-info-card {{
        border: 1px solid {border_subtle};
        border-radius: 12px;
        padding: 20px;
        text-align: center;
        background: {bg_elevated};
    }}
    .snabbval-info-card h4 {{
        margin: 0 0 6px 0;
        font-size: 15px !important;
        color: {text_primary} !important;
    }}
    .snabbval-info-card p {{
        margin: 0;
        font-size: 13px;
        color: {text_secondary};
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
        font-size: clamp(28px, 7vw, 40px);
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
        width: 36px;
        height: 36px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 14px;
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
        width: 20px;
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

    /* ── Responsive breakpoints ── */
    @media (max-width: 900px) {{
        .lp-stat-strip {{ grid-template-columns: repeat(2, 1fr); }}
        .lp-steps {{ flex-direction: column; }}
        .lp-step-connector {{ transform: rotate(90deg); }}
        .lp-nav-grid {{ grid-template-columns: 1fr; }}
        .kpi-grid {{ grid-template-columns: repeat(2, 1fr); }}
        [data-testid="stSidebar"] {{ min-width: 200px !important; width: 200px !important; }}
    }}

    @media (max-width: 768px) {{
        :root {{
            --kri-pad-x: 1rem;
            --kri-pad-y: 1.25rem;
        }}
        .page-header {{
            flex-direction: column;
            align-items: stretch;
        }}
        .page-header-left {{
            flex-basis: auto;
        }}
        .header-meta {{
            text-align: left;
            margin-top: 8px;
        }}
        .kpi-card {{
            min-height: 100px;
            padding: 14px 14px 14px 18px;
        }}
        .result-box .big-num {{
            font-size: clamp(26px, 9vw, 32px);
        }}
        .footer-note {{
            font-size: 13px;
        }}
        .dashboard-card {{
            padding: 18px;
        }}
        .risk-bar {{
            flex-wrap: wrap;
        }}
        .risk-bar-label {{
            min-width: 0;
            flex: 1 1 100%;
        }}
        .step-indicator {{
            flex-wrap: wrap;
            row-gap: 10px;
        }}
    }}

    @media (max-width: 520px) {{
        .lp-stat-strip {{
            grid-template-columns: 1fr;
        }}
        .lp-stat-cell {{
            border-right: none;
            border-bottom: 1px solid {border_subtle};
        }}
        .lp-hero {{ padding-left: 1rem; padding-right: 1rem; }}
        .kpi-grid {{ grid-template-columns: 1fr; }}
    }}

    /* ── Reduced motion (a11y) ── */
    @media (prefers-reduced-motion: reduce) {{
        .lp-step, .lp-nav-card, .kpi-card, .dashboard-card,
        .lp-step-arrow-svg, a, button {{
            transition: none !important;
            animation: none !important;
        }}
    }}
    {dark_widget_css}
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


def get_plotly_base_layout(theme: str) -> dict:
    """Shared Plotly layout — merge with fig.update_layout(**get_plotly_base_layout(theme)).

    Does NOT include 'margin' — each chart controls its own margins to avoid
    'multiple values for keyword argument' errors when callers also pass margin=.
    """
    theme = normalize_theme(theme)
    bg = get_color("bg_elevated", theme)
    grid = get_color("border_subtle", theme)
    text = get_color("text_secondary", theme)
    border = get_color("border", theme)
    font_family = "Inter, SF Pro Display, -apple-system, sans-serif"
    return {
        "paper_bgcolor": bg,
        "plot_bgcolor": bg,
        "font": {"family": font_family, "size": 12, "color": text},
        "xaxis": {"gridcolor": grid, "linecolor": grid, "zerolinecolor": grid},
        "yaxis": {"gridcolor": grid, "linecolor": grid, "zerolinecolor": grid},
        # NOTE: "legend" is intentionally excluded here — each chart that needs a
        # specific legend position passes legend=... explicitly to update_layout().
        # Including it here caused TypeError: multiple values for keyword argument 'legend'.
        "hoverlabel": {
            "bgcolor": bg,
            "bordercolor": border,
            "font": {"family": font_family, "size": 12},
        },
    }


def get_plotly_hover_template(label_col: str, value_col: str, unit: str = "") -> str:
    """Standardized Plotly hover template (expects customdata[0] when used)."""
    unit_str = f" {unit}" if unit else ""
    return (
        f"<b>%{{customdata[0]}}</b><br>{label_col}: %{{x}}<br>{value_col}: %{{y:.2f}}{unit_str}<extra></extra>"
    )


def get_color(token: str, theme: str) -> str:
    """Get a color value from the design tokens."""
    theme = normalize_theme(theme)
    return TOKENS[token][theme]
