"""Layout and content components shared by every page.

All user supplied or data derived text is escaped with ``html.escape`` before
it is placed in ``unsafe_allow_html`` markup. Components emit the app's own
``sa-`` classes, styled in ``theme.py`` from design tokens.

Page anatomy (docs/UX_UI_MODERNIZATION_PLAN.md 2.3):
section identifier, title, lead, controls, main analysis, supporting figures
and tables, methodology panel, provenance footer.
"""

from __future__ import annotations

import html
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, Optional, Sequence

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config.constants import SWEDISH_LABELS
from config.ui_constants import (
    APP_VERSION,
    DISCLAIMER_SHORT,
    METHODOLOGY_URL,
    PRODUCT_NAME,
    PROVENANCE,
    default_plotly_export_config,
    get_data_currency_date,
)
from dashboard.components.charts import export_config
from dashboard.components.theme import current_theme, get_color, normalize_theme

_ESC = html.escape


def _root() -> Path:
    return Path(__file__).resolve().parents[2]


def _version_label() -> str:
    ver = APP_VERSION.strip()
    return ver if ver.startswith("v") else f"v{ver}"


# ---------------------------------------------------------------------------
# Headers
# ---------------------------------------------------------------------------


def provenance_chips_html(kinds: Sequence[str], extra: Sequence[str] = ()) -> str:
    """HTML for provenance chips (observed, simulated, model) plus metadata chips."""
    chips = []
    for k in kinds:
        label = PROVENANCE.get(k, k)
        chips.append(f'<span class="sa-chip sa-chip--{_ESC(k)}">{_ESC(label)}</span>')
    for e in extra:
        chips.append(f'<span class="sa-chip sa-chip--meta">{_ESC(e)}</span>')
    return f'<div class="sa-chip-row" aria-label="Datakällor och metadata">{"".join(chips)}</div>'


def render_page_header(
    eyebrow: str,
    title: str,
    subtitle: str = "",
    meta: str = "",
    *,
    provenance: Sequence[str] = (),
    meta_chips: Sequence[str] = (),
    show_eyebrow: bool = True,
    show_meta: bool = True,
    show_product: bool = False,
) -> None:
    """Section identifier, serif page title, constrained lead and provenance chips.

    ``meta`` is kept for backward compatibility and rendered as a metadata chip.
    ``show_product`` is accepted for compatibility; the product name lives in
    the sidebar brand.
    """
    parts = ['<header class="sa-page-header">']
    if show_eyebrow and eyebrow:
        segs = [s.strip() for s in str(eyebrow).split("·")]
        eb = '<span class="sa-eyebrow-sep" aria-hidden="true">/</span>'.join(_ESC(s) for s in segs if s)
        parts.append(f'<p class="sa-eyebrow">{eb}</p>')
    parts.append(f'<h1 class="sa-title">{_ESC(title)}</h1>')
    if subtitle:
        parts.append(f'<p class="sa-lead">{_ESC(subtitle)}</p>')
    chips_meta = list(meta_chips)
    if show_meta and meta:
        chips_meta.append(meta)
    if provenance or chips_meta:
        parts.append(provenance_chips_html(provenance, chips_meta))
    parts.append("</header>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def render_section_heading(title: str, subtitle: str = "", eyebrow: str = "") -> None:
    """Section heading (serif) with optional identifier and one line explanation."""
    eb = f'<p class="sa-eyebrow">{_ESC(eyebrow)}</p>' if eyebrow else ""
    sub = f'<p class="sa-section-sub">{_ESC(subtitle)}</p>' if subtitle else ""
    st.markdown(f'<div class="sa-section">{eb}<h2>{_ESC(title)}</h2>{sub}</div>', unsafe_allow_html=True)


def render_card_header(title: str, subtitle: str = "", tag: str = "") -> None:
    """Heading above a chart or table card (kept for compatibility)."""
    tag_html = f'<span class="sa-card-tag">{_ESC(tag)}</span>' if tag else ""
    sub = f'<p class="sa-section-sub">{_ESC(subtitle)}</p>' if subtitle else ""
    st.markdown(
        f'<div class="sa-section" style="margin-top:var(--sa-s5)"><div class="sa-card-head" style="margin:0">'
        f'<h2 style="font-size:var(--sa-t-h3) !important">{_ESC(title)}</h2>{tag_html}</div>{sub}</div>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Cards
# ---------------------------------------------------------------------------


def render_kpi_card(
    label: str,
    value: str,
    unit: str = "",
    delta: str = "",
    delta_direction: str = "flat",
    variant: str = "primary",
    tooltip: str = "",
    *,
    footnote: str = "",
) -> None:
    """Neutral KPI card: label, monospace value, unit and an explanatory footnote.

    ``delta``, ``delta_direction`` and ``variant`` are accepted for backward
    compatibility. Values are never colored good or bad.
    """
    tip = f' title="{_ESC(tooltip, quote=True)}"' if tooltip else ""
    unit_html = f'<span class="sa-kpi-unit">{_ESC(unit)}</span>' if unit else ""
    foot = footnote or delta
    foot_html = f'<div class="sa-kpi-foot">{_ESC(foot)}</div>' if foot else ""
    st.markdown(
        f'<div class="sa-kpi"{tip}><div class="sa-kpi-label">{_ESC(label)}</div>'
        f'<div class="sa-kpi-value">{_ESC(value)}{unit_html}</div>{foot_html}</div>',
        unsafe_allow_html=True,
    )


@dataclass
class StatItem:
    label: str
    value: str


def render_stat_summary_card(
    title: str,
    subtitle: str,
    hero_label: str,
    hero_value: str,
    hero_unit: str = "",
    hero_ci: str = "",
    items: Sequence[StatItem] = (),
    *,
    series_color: Optional[str] = None,
    line_key_class: str = "",
) -> None:
    """Statistical summary card: one headline estimate with CI and a small definition grid."""
    style = f' style="--sa-series:{_ESC(series_color)}"' if series_color else ""
    key = f'<span class="sa-line-key {line_key_class}" aria-hidden="true"></span>' if series_color else ""
    grid = "".join(f"<div><dt>{_ESC(i.label)}</dt><dd>{_ESC(i.value)}</dd></div>" for i in items)
    ci = f'<div class="sa-stat-ci">{_ESC(hero_ci)}</div>' if hero_ci else ""
    unit = f'<span class="u">{_ESC(hero_unit)}</span>' if hero_unit else ""
    st.markdown(
        f'<section class="sa-stat-card"{style} aria-label="{_ESC(title, quote=True)}">'
        f'<p class="sa-stat-title">{key}{_ESC(title)}</p><p class="sa-stat-sub">{_ESC(subtitle)}</p>'
        f'<div class="sa-stat-hero-label">{_ESC(hero_label)}</div>'
        f'<div class="sa-stat-hero"><span class="v">{_ESC(hero_value)}</span>{unit}</div>{ci}'
        f'<dl class="sa-stat-grid">{grid}</dl></section>',
        unsafe_allow_html=True,
    )


def render_nav_card(eyebrow: str, title: str, body: str, page: Any, link_label: str) -> None:
    """Navigation card: context, description and one explicit link."""
    with st.container():
        st.markdown(
            f'<div class="sa-nav-card"><p class="sa-eyebrow">{_ESC(eyebrow)}</p>'
            f"<h3>{_ESC(title)}</h3><p>{_ESC(body)}</p></div>",
            unsafe_allow_html=True,
        )
        st.page_link(page, label=link_label)


# ---------------------------------------------------------------------------
# Notices, badges and states
# ---------------------------------------------------------------------------

_NOTICE_TITLES = {"info": "Information", "warning": "Observera", "danger": "Fel", "success": "Klart", "model": "Modellbegränsning"}


def render_notice(kind: str, body: str, title: str = "", *, role: Optional[str] = None) -> None:
    """Notice with a text label, so status never relies on color alone."""
    kind = kind if kind in _NOTICE_TITLES else "info"
    t = title or _NOTICE_TITLES[kind]
    aria_role = role or ("alert" if kind == "danger" else "status")
    st.markdown(
        f'<div class="sa-notice sa-notice--{kind}" role="{aria_role}">'
        f'<span class="sa-notice-title">{_ESC(t)}.</span>{_ESC(body)}</div>',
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
    """Compatibility wrapper around ``render_notice``. Returns True if action clicked."""
    render_notice(kind, body, title)
    if action_label and action_key:
        return st.button(action_label, key=action_key)
    return False


def status_badge_html(text: str, kind: str = "neutral") -> str:
    kind = kind if kind in ("neutral", "info", "success", "warning", "danger") else "neutral"
    return f'<span class="sa-badge sa-badge--{kind}">{_ESC(text)}</span>'


def render_status_badge(text: str, kind: str = "neutral") -> None:
    st.markdown(status_badge_html(text, kind), unsafe_allow_html=True)


def render_empty_state(message: str, guidance: str = "", *, hint: Optional[str] = None) -> None:
    """Empty state with a clear next step."""
    sub = hint if hint is not None else guidance
    sub_html = f"<p>{_ESC(sub)}</p>" if sub else ""
    st.markdown(
        f'<div class="sa-empty" role="status"><h3>{_ESC(message)}</h3>{sub_html}</div>',
        unsafe_allow_html=True,
    )


def render_error_card(message: str, technical_detail: str = "") -> None:
    """Error state with a recovery hint.

    ``technical_detail`` is accepted for compatibility but intentionally not
    shown: exception text can reveal file paths or schema details. Details are
    logged server side by ``security.safe_error``.
    """
    hint = SWEDISH_LABELS.get("error_retry_hint", "")
    st.markdown(
        f'<div class="sa-notice sa-notice--danger" role="alert"><span class="sa-notice-title">'
        f"{_ESC(message)}</span>{_ESC(hint)}</div>",
        unsafe_allow_html=True,
    )


def render_skeleton_chart(area_key: str = "chart_skeleton") -> None:
    """Loading placeholder for heavy charts (animation disabled for reduced motion)."""
    st.markdown(
        f'<div class="sa-skeleton" id="{_ESC(area_key, quote=True)}" role="status" aria-label="Beräknar diagram"></div>',
        unsafe_allow_html=True,
    )


def render_loading_state(message: str = "Beräknar") -> Any:
    """Context manager spinner with a screen reader friendly message."""
    return st.spinner(message)


def confirm_dialog(title: str, body: str, confirm_label: str, on_confirm: Callable[[], None], key: str) -> None:
    """Open a modal confirmation dialog; calls ``on_confirm`` and reruns when confirmed."""

    @st.dialog(title)
    def _dlg() -> None:
        st.markdown(f'<p class="sa-prose">{_ESC(body)}</p>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Avbryt", key=f"{key}_cancel", width="stretch"):
                st.rerun()
        with c2:
            if st.button(confirm_label, key=f"{key}_ok", type="primary", width="stretch"):
                on_confirm()
                st.rerun()

    _dlg()


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------


def table_html(
    df: pd.DataFrame,
    *,
    numeric_cols: Iterable[str] = (),
    caption: str = "",
    swatches: Optional[dict] = None,
    swatch_col: Optional[str] = None,
    html_cols: Iterable[str] = (),
) -> str:
    """Escaped HTML table. ``html_cols`` may contain pre-escaped markup (badges)."""
    num = set(numeric_cols)
    raw = set(html_cols)
    head = "".join(
        f'<th scope="col" class="{"num" if c in num else ""}">{_ESC(str(c))}</th>' for c in df.columns
    )
    body_rows = []
    for _, row in df.iterrows():
        cells = []
        for c in df.columns:
            v = row[c]
            text = "" if v is None else str(v)
            content = text if c in raw else _ESC(text)
            if swatches and swatch_col == c and text in swatches:
                content = f'<span class="sa-swatch" style="background:{_ESC(swatches[text])}" aria-hidden="true"></span>{content}'
            cells.append(f'<td class="{"num" if c in num else ""}">{content}</td>')
        body_rows.append(f"<tr>{''.join(cells)}</tr>")
    cap = f"<caption>{_ESC(caption)}</caption>" if caption else ""
    return (
        f'<div class="sa-table-wrap" role="region" aria-label="{_ESC(caption or "Tabell", quote=True)}" tabindex="0">'
        f'<table class="sa-table">{cap}<thead><tr>{head}</tr></thead><tbody>{"".join(body_rows)}</tbody></table></div>'
    )


def render_table(
    df: pd.DataFrame,
    *,
    numeric_cols: Iterable[str] = (),
    caption: str = "",
    note: str = "",
    download_name: Optional[str] = None,
    download_df: Optional[pd.DataFrame] = None,
    swatches: Optional[dict] = None,
    swatch_col: Optional[str] = None,
    html_cols: Iterable[str] = (),
    key: Optional[str] = None,
) -> None:
    """Professional table with optional note and CSV export."""
    st.markdown(
        table_html(df, numeric_cols=numeric_cols, caption=caption, swatches=swatches, swatch_col=swatch_col, html_cols=html_cols),
        unsafe_allow_html=True,
    )
    if note:
        st.markdown(f'<p class="sa-table-note">{_ESC(note)}</p>', unsafe_allow_html=True)
    if download_name:
        out = download_df if download_df is not None else df
        st.download_button(
            SWEDISH_LABELS["download_csv"],
            out.to_csv(index=False).encode("utf-8"),
            file_name=download_name,
            mime="text/csv",
            key=key or f"dl_{download_name}",
        )


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------


def figure_note_html(text: str, source: str = "") -> str:
    src = f' <span class="sa-src">Källa: {_ESC(source)}.</span>' if source else ""
    return f'<p class="sa-figure-note">{_ESC(text)}{src}</p>'


def render_chart(
    fig: go.Figure,
    *,
    title: str = "",
    subtitle: str = "",
    note: str = "",
    source: str = "",
    filename: str = "diagram",
    key: Optional[str] = None,
    zoom_reset: bool = False,
    border: bool = True,
) -> None:
    """Chart container: heading, figure, note with source. Export via modebar."""
    with st.container(border=border):
        if title:
            sub = f'<p class="sa-section-sub" style="margin-top:2px">{_ESC(subtitle)}</p>' if subtitle else ""
            st.markdown(
                f'<div style="margin:2px 0 4px 0"><p style="font-family:var(--sa-font-serif);font-size:var(--sa-t-h3);'
                f'font-weight:600;color:var(--sa-ink);margin:0">{_ESC(title)}</p>{sub}</div>',
                unsafe_allow_html=True,
            )
        kwargs: dict[str, Any] = {"width": "stretch", "theme": None, "config": export_config(filename, show_zoom_reset=zoom_reset)}
        if key is not None:
            kwargs["key"] = key
        st.plotly_chart(fig, **kwargs)
        if note or source:
            st.markdown(figure_note_html(note, source), unsafe_allow_html=True)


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
    """Compatibility wrapper: Plotly figure in a bordered container with caption."""
    with st.container(border=True):
        cfg = {**export_config(filename, show_zoom_reset=axes_reset_in_modebar), **(plotly_config or {})}
        kwargs: dict[str, Any] = {"width": "stretch" if use_container_width else "content", "theme": None, "config": cfg}
        if chart_key is not None:
            kwargs["key"] = chart_key
        st.plotly_chart(fig, **kwargs)
        if caption:
            st.markdown(figure_note_html(caption), unsafe_allow_html=True)


def responsive_chart_height(default: int = 440) -> int:
    """Default chart height. Width is responsive; Streamlit exposes no viewport width."""
    return default


# ---------------------------------------------------------------------------
# Methodology and footer
# ---------------------------------------------------------------------------


def render_methodology_panel(title: str, markdown_body: str, *, expanded: bool = False) -> None:
    """Collapsible methodology text in the long-form reading style."""
    with st.expander(title, expanded=expanded):
        st.markdown(markdown_body)


def render_filter_bar(n_columns: int | Sequence[float] = 3) -> list:
    """Columns for a row of controls. Streamlit stacks them on narrow screens."""
    return st.columns(n_columns, gap="medium", vertical_alignment="bottom")


def render_page_footer(
    sources: Sequence[str],
    *,
    period: str = "",
    model: str = "",
    observations: str = "",
    confidence: str = "95 % konfidensintervall",
    extra: Sequence[tuple[str, str]] = (),
) -> None:
    """Provenance and trust footer: sources, period, model, version and disclaimer."""
    items = [("Datakällor", "; ".join(sources))]
    if period:
        items.append(("Period", period))
    if observations:
        items.append(("Observationer", observations))
    if model:
        items.append(("Modell", model))
    if confidence:
        items.append(("Osäkerhet", confidence))
    items.extend(extra)
    items.append(("Datafiler, tidsstämpel", get_data_currency_date(_root())))
    items.append(("Version", f"{PRODUCT_NAME} {_version_label()}"))
    dl = "".join(f"<div><dt>{_ESC(k)}</dt><dd>{_ESC(v)}</dd></div>" for k, v in items)
    st.markdown(
        f'<footer class="sa-footer" role="contentinfo"><dl>{dl}</dl>'
        f'<p class="sa-disclaimer">{_ESC(DISCLAIMER_SHORT)} '
        f'<a href="{_ESC(METHODOLOGY_URL, quote=True)}" target="_blank" rel="noopener noreferrer">'
        f'Metod och begränsningar<span class="sr-only"> (öppnas i ny flik)</span></a></p></footer>',
        unsafe_allow_html=True,
    )


def render_footer_note(source: str, version: str) -> None:
    """Compatibility wrapper used by legacy calls: renders the standard footer."""
    render_page_footer([source])


def render_trust_footer() -> None:
    """Kept for compatibility. The disclaimer is part of ``render_page_footer``."""
    return None


def render_brand_header() -> None:
    """Kept for compatibility. Brand identity lives in the sidebar."""
    return None


def render_dashboard_card_start(extra_class: str = "") -> None:
    """Deprecated: split HTML wrappers cannot contain Streamlit elements. Use st.container(border=True)."""
    return None


def render_dashboard_card_end() -> None:
    return None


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
    """Standard analysis page skeleton (kept for compatibility)."""
    render_page_header("", title, subtitle)
    render_filters()
    render_chart()
    if render_summary:
        render_summary()
    if render_below:
        render_below()
    if render_explanation:
        with st.expander(explanation_title, expanded=False):
            render_explanation()
