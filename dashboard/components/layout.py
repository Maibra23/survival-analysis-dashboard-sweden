"""Layout primitives: brand header, trust footer, chart shells, alerts, empty/skeleton states."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Optional

import plotly.graph_objects as go
import streamlit as st

import html

from config.constants import SWEDISH_LABELS
from config.ui_constants import (
    METHODOLOGY_URL,
    PRODUCT_NAME,
    default_plotly_export_config,
)
from dashboard.components.theme import get_color, normalize_theme


def render_page_header(
    eyebrow: str,
    title: str,
    subtitle: str,
    meta: str = "",
    *,
    show_eyebrow: bool = True,
    show_meta: bool = True,
    show_product: bool = True,
) -> None:
    """Hero strip: product name, eyebrow, title, subtitle; optional right meta (period/year)."""
    t = html.escape(title)
    product_html = ""
    if show_product:
        product_html = f'<p class="page-header-product">{html.escape(PRODUCT_NAME)}</p>'
    eyebrow_html = ""
    if show_eyebrow and eyebrow:
        e = html.escape(eyebrow)
        eyebrow_html = f'<p class="eyebrow">{e}</p>'
    sub_html = ""
    if subtitle:
        s = html.escape(subtitle)
        sub_html = f'<p class="page-sub">{s}</p>'
    meta_block = ""
    if show_meta and meta:
        m = html.escape(meta)
        meta_block = f"""<div class="header-meta">
          <div class="header-meta-period num">{m}</div>
        </div>"""
    st.markdown(
        f"""
        <div class="page-header" role="region" aria-label="Sidhuvud">
          <div class="page-header-left">
            {product_html}
            {eyebrow_html}
            <h1 class="page-title">{t}</h1>
            {sub_html}
          </div>
          {meta_block}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_card_header(title: str, subtitle: str = "", tag: str = "") -> None:
    """Chart/section card: title, optional subtitle, optional mono tag pill."""
    tt = html.escape(title)
    st_out = f'<p class="card-subtitle">{html.escape(subtitle)}</p>' if subtitle else ""
    tag_out = ""
    if tag:
        tag_out = f'<span class="card-tag">{html.escape(tag)}</span>'
    st.markdown(
        f"""
        <div class="card-header">
          <div>
            <div class="card-title">{tt}</div>
            {st_out}
          </div>
          {tag_out}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    unit: str = "",
    delta: str = "",
    delta_direction: str = "flat",
    variant: str = "primary",
    tooltip: str = "",
) -> None:
    """KPI tile with left accent bar (primary | gold | danger | success)."""
    vmap = {"primary": "kpi-card--primary", "gold": "kpi-card--gold", "danger": "kpi-card--danger", "success": "kpi-card--success"}
    vclass = vmap.get(variant, "kpi-card--primary")
    tip = f' title="{html.escape(tooltip, quote=True)}"' if tooltip else ""
    dclass = f"delta-{delta_direction}" if delta_direction in ("up", "down", "flat") else "delta-flat"
    delta_html = ""
    if delta:
        delta_html = f'<div class="kpi-delta {dclass}">{html.escape(delta)}</div>'
    unit_html = f'<span class="kpi-unit">{html.escape(unit)}</span>' if unit else ""
    st.markdown(
        f"""
        <div class="kpi-card {vclass}"{tip}>
          <div class="kpi-label">{html.escape(label)}</div>
          <div class="kpi-value-row">
            <span class="kpi-value">{html.escape(value)}</span>{unit_html}
          </div>
          {delta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_footer_note(source: str, version: str) -> None:
    """Footer: source line + version badge."""
    ver = version.strip()
    if ver and not ver.startswith("v"):
        ver = f"v{ver}"
    st.markdown(
        f"""
        <div class="footer-note">
          <span>{html.escape(source)}</span>
          <code>{html.escape(ver)}</code>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _root() -> Path:
    return Path(__file__).resolve().parents[2]


def render_brand_header() -> None:
    """Slim top bar: product name only (trust metadata lives in the sidebar)."""
    theme = normalize_theme(st.session_state.get("theme", "light"))
    bg = get_color("bg_secondary", theme)
    border = get_color("border_subtle", theme)
    text = get_color("text_primary", theme)

    st.markdown(
        f"""
        <div class="brand-header" role="banner" aria-label="Applikationshuvud">
          <div class="brand-header-inner">
            <div class="brand-title-block">
              <span class="brand-product" style="color:{text};">{PRODUCT_NAME}</span>
            </div>
          </div>
        </div>
        <style>
        .brand-header {{
          background: {bg};
          border-bottom: 1px solid {border};
          margin: 0 0 12px 0;
          padding: 10px 16px 10px 4px;
        }}
        @media (max-width: 768px) {{
          .brand-header {{ padding: 10px 8px; }}
        }}
        .brand-header-inner {{
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          justify-content: flex-start;
          gap: 12px;
          max-width: 1400px;
          margin: 0 auto;
        }}
        .brand-title-block {{
          display: flex;
          flex-direction: column;
          gap: 0;
        }}
        .brand-product {{
          font-family: "Inter", "SF Pro Display", -apple-system, BlinkMacSystemFont, sans-serif;
          font-size: 18px;
          font-weight: 600;
          letter-spacing: -0.02em;
        }}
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
    message: str,
    guidance: str = "",
    *,
    hint: Optional[str] = None,
) -> None:
    """Centered empty state: message and optional guidance (use `hint` for legacy keyword-only hint)."""
    theme = normalize_theme(st.session_state.get("theme", "light"))
    bg = get_color("bg_secondary", theme)
    border = get_color("border_subtle", theme)
    t1 = get_color("text_primary", theme)
    t2 = get_color("text_secondary", theme)
    sub = hint if hint is not None else guidance
    sub_html = (
        f'<div style="color:{t2};font-size:14px;margin-top:8px;">{html.escape(sub)}</div>' if sub else ""
    )
    safe_msg = html.escape(message)
    st.markdown(
        f"""
        <div class="empty-state" style="text-align:center;padding:32px 24px;background:{bg};
             border:1px dashed {border};border-radius:12px;margin:16px 0;">
          <div style="font-size:28px;margin-bottom:8px;opacity:0.7;">📭</div>
          <div style="font-weight:600;color:{t1};font-size:16px;margin-bottom:6px;">{safe_msg}</div>
          {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_error_card(message: str, technical_detail: str = "") -> None:
    """Red-tinted error card with optional technical detail in expander."""
    theme = normalize_theme(st.session_state.get("theme", "light"))
    bg = get_color("danger_bg", theme)
    border = get_color("danger_text", theme)
    text = get_color("text_primary", theme)
    muted = get_color("text_secondary", theme)
    safe_msg = html.escape(message)
    st.markdown(
        f"""
        <div class="error-state-card" role="alert" style="background:{bg};border-left:4px solid {border};
             border-radius:8px;padding:14px 16px;margin:12px 0;color:{text};">
          <div style="font-weight:600;font-size:14px;margin-bottom:6px;">{safe_msg}</div>
          <div style="font-size:13px;color:{muted};">{html.escape(SWEDISH_LABELS.get("error_retry_hint", ""))}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if technical_detail:
        with st.expander(SWEDISH_LABELS["expander_technical_detail"]):
            st.code(technical_detail)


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
