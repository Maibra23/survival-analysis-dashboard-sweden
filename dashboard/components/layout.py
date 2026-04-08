"""Layout primitives: brand header, trust footer, chart shells, alerts, empty/skeleton states."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Optional

import plotly.graph_objects as go
import streamlit as st

import html

from config.ui_constants import (
    APP_VERSION,
    METHODOLOGY_URL,
    PRODUCT_NAME,
    default_plotly_export_config,
    get_data_currency_date,
)
from dashboard.components.theme import get_color, normalize_theme


def _root() -> Path:
    return Path(__file__).resolve().parents[2]


def render_brand_header() -> None:
    """Top bar: product name, SCB line, data date, version, security note."""
    theme = normalize_theme(st.session_state.get("theme", "light"))
    bg = get_color("bg_secondary", theme)
    border = get_color("border_subtle", theme)
    text = get_color("text_primary", theme)
    muted = get_color("text_secondary", theme)
    accent = get_color("accent", theme)
    data_date = get_data_currency_date(_root())

    st.markdown(
        f"""
        <div class="brand-header" role="banner" aria-label="Applikationshuvud">
          <div class="brand-header-inner">
            <div class="brand-title-block">
              <span class="brand-product" style="color:{text};">{PRODUCT_NAME}</span>
              <span class="brand-meta" style="color:{muted};">SCB-kalibrerad analys · v{APP_VERSION}</span>
            </div>
            <div class="brand-meta-block" style="color:{muted};">
              <span>Data uppdaterad: <strong style="color:{accent};">{data_date}</strong></span>
              <span class="brand-dot" aria-hidden="true">·</span>
              <span>Säker session (XSRF)</span>
            </div>
          </div>
        </div>
        <style>
        .brand-header {{
          background: {bg};
          border-bottom: 1px solid {border};
          margin: 0 0 16px 0;
          padding: 12px 16px 12px 4px;
        }}
        @media (max-width: 768px) {{
          .brand-header {{ padding: 12px 8px; }}
          .brand-header-inner {{ flex-direction: column; align-items: flex-start !important; gap: 8px; }}
        }}
        .brand-header-inner {{
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          max-width: 1400px;
          margin: 0 auto;
        }}
        .brand-title-block {{
          display: flex;
          flex-direction: column;
          gap: 2px;
        }}
        .brand-product {{
          font-family: "Inter", "SF Pro Display", -apple-system, BlinkMacSystemFont, sans-serif;
          font-size: 18px;
          font-weight: 600;
          letter-spacing: -0.02em;
        }}
        .brand-meta {{
          font-size: 12px;
        }}
        .brand-meta-block {{
          font-size: 12px;
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 6px;
        }}
        .brand-dot {{ opacity: 0.5; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_trust_footer() -> None:
    """Persistent disclaimer and methodology link."""
    theme = normalize_theme(st.session_state.get("theme", "light"))
    bg = get_color("bg_tertiary", theme)
    border = get_color("border_subtle", theme)
    text = get_color("text_secondary", theme)
    link = get_color("accent", theme)
    meth_note = (
        f'<a href="{METHODOLOGY_URL}" target="_blank" rel="noopener noreferrer">'
        "Metodologi & begränsningar</a>"
    )

    st.markdown(
        f"""
        <footer class="trust-footer" role="contentinfo" style="background:{bg};border-top:1px solid {border};">
          <p style="color:{text};margin:0 0 8px 0;font-size:12px;line-height:1.5;">
            <strong>Relevant för beslut på gruppnivå.</strong> Resultat är statistiska mönster, inte individuella förutsägelser.
            Använd som komplement till eget omdöme — inte som enda underlag för känsliga beslut.
          </p>
          <p style="color:{text};margin:0;font-size:12px;">{meth_note}</p>
        </footer>
        <style>
        .trust-footer {{
          margin-top: 32px;
          padding: 20px 0 8px 0;
          border-radius: 8px 8px 0 0;
        }}
        .trust-footer a {{ color: {link}; text-decoration: none; font-weight: 500; }}
        .trust-footer a:hover {{ text-decoration: underline; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_plotly_chart_box(
    fig: go.Figure,
    *,
    caption: Optional[str] = None,
    filename: str = "chart",
    theme: Optional[str] = None,
    use_container_width: bool = True,
    axes_reset_in_modebar: bool = False,
    plotly_config: Optional[dict[str, Any]] = None,
    chart_key: Optional[str] = None,
) -> None:
    """Plotly figure inside elevated chart shell with optional caption.

    axes_reset_in_modebar keeps zoom in/out and reset/home on the hover toolbar.
    plotly_config is merged onto default (later keys win). chart_key remounts the chart.
    """
    th = normalize_theme(theme or st.session_state.get("theme", "light"))
    muted = get_color("text_tertiary", th)

    base_cfg = default_plotly_export_config(filename)
    if axes_reset_in_modebar:
        keep = frozenset({"autoScale2d", "resetScale2d", "zoomIn2d", "zoomOut2d"})
        mb = [b for b in base_cfg.get("modeBarButtonsToRemove", []) if b not in keep]
        base_cfg = {**base_cfg, "modeBarButtonsToRemove": mb}
    cfg: dict[str, Any] = {**base_cfg, **(plotly_config or {})}
    plotly_kwargs: dict[str, Any] = {
        "use_container_width": use_container_width,
        "config": cfg,
    }
    if chart_key is not None:
        plotly_kwargs["key"] = chart_key

    # Shell styling is global CSS on .element-container:has([data-testid="stPlotlyChart"])
    # (see theme.apply_theme). Do not wrap with raw <div> — Streamlit renders each st call
    # as a sibling block, so an opening <div> in st.markdown stays empty.
    st.plotly_chart(fig, **plotly_kwargs)
    if caption:
        safe_cap = html.escape(caption)
        st.markdown(
            f'<p class="chart-caption" style="color:{muted};font-size:12px;margin:8px 0 0 0;">{safe_cap}</p>',
            unsafe_allow_html=True,
        )


def render_alert_card(
    kind: str,
    title: str,
    body: str,
    *,
    action_label: Optional[str] = None,
    action_key: Optional[str] = None,
) -> bool:
    """Styled alert: danger | warning | success | info. Returns True if action button clicked."""
    theme = normalize_theme(st.session_state.get("theme", "light"))
    if kind == "danger":
        bg = get_color("danger_bg", theme)
        border = get_color("danger_text", theme)
        icon = "!"
    elif kind == "warning":
        bg = get_color("warning_bg", theme)
        border = get_color("warning_text", theme)
        icon = "⚠"
    elif kind == "success":
        bg = get_color("success_bg", theme)
        border = get_color("success_text", theme)
        icon = "✓"
    else:
        bg = get_color("info_bg", theme)
        border = get_color("info_text", theme)
        icon = "i"

    text = get_color("text_primary", theme)
    safe_title = html.escape(title)
    safe_body = html.escape(body)
    st.markdown(
        f"""
        <div class="alert-card alert-{kind}" style="background:{bg};border-left:4px solid {border};color:{text};
             padding:14px 16px;border-radius:8px;margin:8px 0 12px 0;">
          <div style="font-weight:600;font-size:14px;margin-bottom:4px;">{icon} {safe_title}</div>
          <div style="font-size:13px;line-height:1.45;">{safe_body}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if action_label and action_key:
        return st.button(action_label, key=action_key)
    return False


def render_empty_state(
    title: str,
    description: str,
    *,
    hint: Optional[str] = None,
) -> None:
    """Centered empty state when filters yield no data."""
    theme = normalize_theme(st.session_state.get("theme", "light"))
    bg = get_color("bg_secondary", theme)
    border = get_color("border_subtle", theme)
    t1 = get_color("text_primary", theme)
    t2 = get_color("text_secondary", theme)
    hint_html = f'<p style="font-size:12px;margin:8px 0 0 0;">{hint}</p>' if hint else ""
    st.markdown(
        f"""
        <div class="empty-state" style="text-align:center;padding:32px 24px;background:{bg};
             border:1px dashed {border};border-radius:12px;margin:16px 0;">
          <div style="font-size:28px;margin-bottom:8px;opacity:0.7;">📭</div>
          <div style="font-weight:600;color:{t1};font-size:16px;margin-bottom:6px;">{title}</div>
          <div style="color:{t2};font-size:14px;">{description}</div>
          {hint_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_skeleton_chart(area_key: str = "chart_skeleton") -> None:
    """Placeholder while heavy charts compute (pulsing bar)."""
    theme = normalize_theme(st.session_state.get("theme", "light"))
    bg = get_color("bg_tertiary", theme)
    shimmer = get_color("border_strong", theme)
    st.markdown(
        f"""
        <div id="{area_key}" class="skeleton-chart" style="height:320px;background:{bg};border-radius:12px;
             position:relative;overflow:hidden;margin:12px 0;">
          <div class="skeleton-shimmer" style="position:absolute;inset:0;background:linear-gradient(
            90deg, transparent, {shimmer}22, transparent);animation:skeleton-pulse 1.5s ease-in-out infinite;"></div>
        </div>
        <style>
        @keyframes skeleton-pulse {{
          0% {{ transform: translateX(-100%); }}
          100% {{ transform: translateX(100%); }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_dashboard_card_start(extra_class: str = "") -> None:
    """Open a .dashboard-card wrapper (close with render_dashboard_card_end)."""
    theme = normalize_theme(st.session_state.get("theme", "light"))
    bg = get_color("bg_elevated", theme)
    border = get_color("border_subtle", theme)
    st.markdown(
        f'<div class="dashboard-card {extra_class}" style="background:{bg};border:1px solid {border};">',
        unsafe_allow_html=True,
    )


def render_dashboard_card_end() -> None:
    st.markdown("</div>", unsafe_allow_html=True)


def responsive_chart_height(default: int = 440) -> int:
    """Conservative default height; narrow viewports handled by container width."""
    # Streamlit has no reliable viewport width in Python; use default.
    return default


def render_analysis_page_shell(
    title: str,
    subtitle: str,
    *,
    render_filters: Callable[[], None],
    render_chart: Callable[[], None],
    render_summary: Optional[Callable[[], None]] = None,
    render_below: Optional[Callable[[], None]] = None,
    explanation_title: str = "Så tolkar du resultatet",
    render_explanation: Optional[Callable[[], None]] = None,
) -> None:
    """Standard analysis page: title, caption, filters, chart area, summary, optional expander."""
    st.markdown(f"## {title}")
    st.caption(subtitle)
    render_filters()
    render_chart()
    if render_summary:
        render_summary()
    if render_below:
        render_below()
    if render_explanation:
        with st.expander(explanation_title, expanded=False):
            render_explanation()
