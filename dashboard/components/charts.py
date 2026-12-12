"""Shared Plotly chart theme and statistical figure builders.

Every chart in the dashboard goes through ``apply_chart_theme`` so typography,
margins, grid, hover labels, number format (decimal comma) and export settings
are identical. Builders return ``go.Figure`` objects and contain no Streamlit
calls, which keeps them testable.

Series are distinguished by color and by line dash (and marker symbol), so
curves stay readable in grayscale and for color vision deficiency.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from dashboard.components.theme import (
    FONT_MONO,
    FONT_SANS,
    get_color,
    get_plotly_base_layout,
    hex_to_rgba,
    normalize_theme,
)
from models.derived_metrics import censoring_marks, number_at_risk

DOMAIN_TOKEN = {"romantisk": "romantic", "arbetsplats": "workplace", "vanskap": "friendship"}
DOMAIN_DASH = {"romantisk": "solid", "arbetsplats": "dash", "vanskap": "dot"}
DOMAIN_SYMBOL = {"romantisk": "circle", "arbetsplats": "square", "vanskap": "diamond"}
DOMAIN_LINE_KEY = {"romantisk": "", "arbetsplats": "sa-line-key--dash", "vanskap": "sa-line-key--dot"}

DASH_CYCLE = ["solid", "dash", "dot", "dashdot", "longdash", "longdashdot"]
SYMBOL_CYCLE = ["circle", "square", "diamond", "triangle-up", "cross", "x"]
_SERIES_TOKENS = ["romantic", "workplace", "friendship", "series_extra_1", "series_extra_2", "series_extra_3", "series_neutral"]


def step_xy(x: np.ndarray, y: np.ndarray):
    """Expand a right-continuous step function into explicit polyline coordinates."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.size < 2:
        return x, y
    xs = np.repeat(x, 2)[1:]
    ys = np.repeat(y, 2)[:-1]
    return xs, ys


def series_palette(theme: str) -> List[str]:
    """Ordered categorical palette (colorblind conscious, paired with dashes)."""
    return [get_color(t, theme) for t in _SERIES_TOKENS]


def domain_color(domain: str, theme: str) -> str:
    return get_color(DOMAIN_TOKEN.get(domain, "accent"), theme)


def export_config(filename: str, *, show_zoom_reset: bool = False) -> dict:
    """Plotly config: export to PNG at 2x, minimal toolbar, Swedish locale numbers."""
    remove = [
        "select2d", "lasso2d", "zoom2d", "pan2d", "zoomIn2d", "zoomOut2d",
        "autoScale2d", "resetScale2d", "hoverClosestCartesian", "hoverCompareCartesian",
        "toggleSpikelines",
    ]
    if show_zoom_reset:
        remove = [b for b in remove if b not in ("zoomIn2d", "zoomOut2d", "resetScale2d", "autoScale2d")]
    return {
        "displayModeBar": "hover",
        "displaylogo": False,
        "modeBarButtonsToRemove": remove,
        "toImageButtonOptions": {"format": "png", "filename": filename, "height": 640, "width": 1100, "scale": 2},
        "responsive": True,
    }


def apply_chart_theme(
    fig: go.Figure,
    theme: str,
    *,
    height: int = 440,
    x_title: Optional[str] = None,
    y_title: Optional[str] = None,
    legend: str = "top",
    margin: Optional[dict] = None,
    title: Optional[str] = None,
) -> go.Figure:
    """Apply the dashboard chart theme to a figure in place and return it."""
    theme = normalize_theme(theme)
    base = get_plotly_base_layout(theme)
    legend_cfg: Dict = {"bgcolor": "rgba(0,0,0,0)", "font": {"size": 12}, "title": {"text": ""}}
    if legend == "top":
        legend_cfg.update({"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "left", "x": 0})
    elif legend == "right":
        legend_cfg.update({"orientation": "v", "yanchor": "top", "y": 1, "xanchor": "left", "x": 1.02})
    elif legend == "inside":
        legend_cfg.update({"orientation": "v", "yanchor": "top", "y": 0.98, "xanchor": "right", "x": 0.99,
                           "bgcolor": hex_to_rgba(get_color("bg_elevated", theme), 0.85)})
    fig.update_layout(
        **base,
        height=height,
        margin=margin or {"l": 64, "r": 16, "t": 48 if legend == "top" else 24, "b": 56},
        legend=legend_cfg,
        showlegend=legend != "none",
        hovermode="closest",
    )
    if title:
        fig.update_layout(title={"text": title, "x": 0, "xanchor": "left",
                                 "font": {"family": "Georgia, serif", "size": 16, "color": get_color("text_primary", theme)}})
    if x_title is not None:
        fig.update_xaxes(title_text=x_title)
    if y_title is not None:
        fig.update_yaxes(title_text=y_title)
    grid = get_color("border_subtle", theme)
    axis_line = get_color("border_strong", theme)
    fig.update_xaxes(gridcolor=grid, linecolor=axis_line, zeroline=False, automargin=True)
    fig.update_yaxes(gridcolor=grid, linecolor=axis_line, zeroline=False, automargin=True)
    return fig


# ---------------------------------------------------------------------------
# Kaplan-Meier with number-at-risk table
# ---------------------------------------------------------------------------


@dataclass
class KMSeries:
    label: str
    kmf: object
    T: np.ndarray
    E: np.ndarray
    color: str
    dash: str = "solid"
    symbol: str = "circle"


def km_figure(
    series: Sequence[KMSeries],
    theme: str,
    *,
    x_max: float,
    risk_times: Sequence[float],
    show_ci: bool = True,
    show_censoring: bool = True,
    show_median: bool = True,
    height: int = 560,
    x_title: str = "Tid sedan relationens start (månader)",
    y_title: str = "Andel pågående relationer, S(t)",
    risk_title: str = "Antal i risk",
) -> go.Figure:
    """Kaplan-Meier step curves with 95 % CI, censoring marks, medians and a risk table.

    The number-at-risk table is drawn in a second row sharing the x axis, so it
    stays aligned with the curves and is included in PNG exports.
    """
    theme = normalize_theme(theme)
    n_series = len(series)
    table_share = min(0.34, 0.08 + 0.055 * n_series)
    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.09,
        row_heights=[1 - table_share, table_share],
    )
    ink3 = get_color("text_tertiary", theme)
    ci_alpha = 0.16 if theme == "dark" else 0.12

    for s in series:
        sf = s.kmf.survival_function_
        t = sf.index.values.astype(float)
        y = sf.iloc[:, 0].values.astype(float)
        ci = s.kmf.confidence_interval_survival_function_
        lo = ci.iloc[:, 0].values.astype(float)
        hi = ci.iloc[:, 1].values.astype(float)
        if show_ci:
            xs, his = step_xy(t, hi)
            _, los = step_xy(t, lo)
            fig.add_trace(
                go.Scatter(
                    x=np.concatenate([xs, xs[::-1]]), y=np.concatenate([his, los[::-1]]),
                    fill="toself", fillcolor=hex_to_rgba(s.color, ci_alpha), line={"width": 0},
                    mode="lines", hoverinfo="skip", showlegend=False, legendgroup=s.label, name=f"{s.label} 95 % KI",
                ),
                row=1, col=1,
            )
        fig.add_trace(
            go.Scatter(
                x=t, y=y, mode="lines", name=s.label, legendgroup=s.label,
                line={"color": s.color, "width": 2.4, "dash": s.dash, "shape": "hv"},
                customdata=np.stack([lo, hi], axis=1),
                hovertemplate=(
                    f"<b>{s.label}</b><br>t = %{{x:.0f}} mån<br>S(t) = %{{y:.1%}}"
                    "<br>95 % KI [%{customdata[0]:.1%}; %{customdata[1]:.1%}]<extra></extra>"
                ),
            ),
            row=1, col=1,
        )
        if show_censoring:
            ct, cs, cn = censoring_marks(s.kmf, s.T, s.E, resolution=2.0)
            keep = ct <= x_max
            if keep.any():
                fig.add_trace(
                    go.Scatter(
                        x=ct[keep], y=cs[keep], mode="markers", legendgroup=s.label, showlegend=False,
                        name=f"{s.label} censurering",
                        marker={"symbol": "line-ns-open", "size": 5, "color": hex_to_rgba(s.color, 0.35), "line": {"width": 1}},
                        customdata=cn[keep],
                        hovertemplate=f"{s.label}<br>Censurerade i intervallet från %{{x:.0f}} mån (2 mån): %{{customdata}}<extra></extra>",
                    ),
                    row=1, col=1,
                )
        if show_median:
            med = s.kmf.median_survival_time_
            if np.isfinite(med) and med <= x_max:
                fig.add_trace(
                    go.Scatter(
                        x=[med, med], y=[0, 0.5], mode="lines", legendgroup=s.label, showlegend=False,
                        line={"color": s.color, "width": 1, "dash": "dot"},
                        hovertemplate=f"{s.label}<br>Median {med:.0f} mån<extra></extra>",
                        name=f"{s.label} median",
                    ),
                    row=1, col=1,
                )
    fig.add_hline(y=0.5, line_dash="dot", line_color=ink3, line_width=1, opacity=0.6, row=1, col=1)

    # Risk table
    labels = [s.label for s in series]
    for i, s in enumerate(series):
        counts = number_at_risk(s.T, risk_times)
        fig.add_trace(
            go.Scatter(
                x=list(risk_times), y=[n_series - 1 - i] * len(risk_times), mode="text",
                text=[f"{c:,}".replace(",", " ") for c in counts],
                textfont={"family": FONT_MONO, "size": 11, "color": s.color},
                hovertemplate=f"{s.label}<br>t = %{{x:.0f}} mån<br>I risk: %{{text}}<extra></extra>",
                showlegend=False, legendgroup=s.label, name=f"{s.label} i risk", cliponaxis=False,
            ),
            row=2, col=1,
        )

    apply_chart_theme(fig, theme, height=height, legend="top")
    fig.update_yaxes(range=[0, 1.02], tickformat=".0%", title_text=y_title, row=1, col=1)
    pad = 0.035 * x_max
    fig.update_xaxes(range=[-pad, x_max + pad * 0.5], row=1, col=1, showticklabels=True, title_text="")
    fig.update_xaxes(range=[-pad, x_max + pad * 0.5], row=2, col=1, title_text=x_title, tickvals=list(risk_times),
                     showgrid=False)
    fig.update_yaxes(
        row=2, col=1, range=[-0.6, n_series - 0.4], tickvals=list(range(n_series)),
        ticktext=list(reversed(labels)), showgrid=False, zeroline=False, showline=False, ticks="",
        title_text=risk_title, title_font={"size": 11},
    )
    fig.update_layout(margin={"l": 92, "r": 28, "t": 48, "b": 56})
    return fig


# ---------------------------------------------------------------------------
# Forest plot
# ---------------------------------------------------------------------------


def forest_figure(
    labels: Sequence[str],
    estimates: Sequence[float],
    lower: Sequence[float],
    upper: Sequence[float],
    theme: str,
    *,
    x_title: str = "Riskkvot (log-skala)",
    reference_rows: Optional[Sequence[bool]] = None,
    hover_extra: Optional[Sequence[str]] = None,
    color: Optional[str] = None,
) -> go.Figure:
    """Hazard ratios with 95 % CI on a log axis and a reference line at 1."""
    theme = normalize_theme(theme)
    est = np.asarray(estimates, dtype=float)
    lo = np.asarray(lower, dtype=float)
    hi = np.asarray(upper, dtype=float)
    labels = list(labels)
    ref = list(reference_rows) if reference_rows is not None else [False] * len(labels)
    c = color or get_color("accent", theme)
    hover = list(hover_extra) if hover_extra is not None else [""] * len(labels)
    lo_err = np.where(np.isfinite(lo), est - lo, 0.0)
    hi_err = np.where(np.isfinite(hi), hi - est, 0.0)
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=est, y=labels, mode="markers",
            marker={
                "size": [9 if not r else 8 for r in ref],
                "color": [c if not r else get_color("bg_elevated", theme) for r in ref],
                "symbol": ["square" if not r else "diamond-open" for r in ref],
                "line": {"color": c, "width": 1.5},
            },
            error_x={"type": "data", "symmetric": False, "array": hi_err, "arrayminus": lo_err,
                     "thickness": 1.6, "width": 4, "color": c},
            customdata=np.stack([lo, hi, np.array(hover, dtype=object)], axis=1),
            hovertemplate="<b>%{y}</b><br>RK %{x:.2f}<br>95 % KI [%{customdata[0]:.2f}; %{customdata[1]:.2f}]%{customdata[2]}<extra></extra>",
            showlegend=False,
        )
    )
    fig.add_vline(x=1.0, line_dash="dash", line_color=get_color("text_tertiary", theme), line_width=1)
    finite = np.concatenate([est[np.isfinite(est)], lo[np.isfinite(lo)], hi[np.isfinite(hi)]])
    finite = finite[finite > 0]
    if finite.size:
        lmin, lmax = np.log10(finite.min()), np.log10(finite.max())
        span = max(lmax - lmin, 0.2)
        lmin = min(lmin - 0.08 * span, -0.05)
        lmax = max(lmax + 0.08 * span, 0.05)
    else:
        lmin, lmax = -0.3, 0.3
    apply_chart_theme(fig, theme, height=max(260, 46 * len(labels) + 110), legend="none",
                      margin={"l": 16, "r": 24, "t": 24, "b": 64})
    fig.update_xaxes(type="log", range=[lmin, lmax], title_text=x_title)
    fig.update_yaxes(autorange="reversed", showgrid=False, ticks="")
    return fig


# ---------------------------------------------------------------------------
# Generic step/line curves with CI
# ---------------------------------------------------------------------------


@dataclass
class CurveSeries:
    label: str
    x: np.ndarray
    y: np.ndarray
    color: str
    lower: Optional[np.ndarray] = None
    upper: Optional[np.ndarray] = None
    dash: str = "solid"
    shape: str = "linear"
    width: float = 2.2
    hover_fmt: str = ".1%"
    hover_unit: str = ""
    extra: Dict = field(default_factory=dict)


def curve_figure(
    series: Sequence[CurveSeries],
    theme: str,
    *,
    height: int = 440,
    x_title: str = "",
    y_title: str = "",
    y_percent: bool = True,
    y_range: Optional[Sequence[float]] = None,
    x_range: Optional[Sequence[float]] = None,
    legend: str = "top",
    x_unit: str = "mån",
) -> go.Figure:
    """Line or step curves with optional CI bands."""
    theme = normalize_theme(theme)
    alpha = 0.16 if theme == "dark" else 0.12
    fig = go.Figure()
    for s in series:
        x = np.asarray(s.x, dtype=float)
        if s.lower is not None and s.upper is not None:
            lo = np.asarray(s.lower, dtype=float)
            hi = np.asarray(s.upper, dtype=float)
            if s.shape == "hv":
                bx, bhi = step_xy(x, hi)
                _, blo = step_xy(x, lo)
            else:
                bx, bhi, blo = x, hi, lo
            fig.add_trace(
                go.Scatter(
                    x=np.concatenate([bx, bx[::-1]]), y=np.concatenate([bhi, blo[::-1]]), fill="toself",
                    fillcolor=hex_to_rgba(s.color, alpha), line={"width": 0}, mode="lines",
                    hoverinfo="skip", showlegend=False, legendgroup=s.label, name=f"{s.label} 95 % KI",
                )
            )
            custom = np.stack([lo, hi], axis=1)
            ci_txt = f"<br>95 % KI [%{{customdata[0]:{s.hover_fmt}}}; %{{customdata[1]:{s.hover_fmt}}}]"
        else:
            custom = None
            ci_txt = ""
        unit = f" {s.hover_unit}" if s.hover_unit else ""
        fig.add_trace(
            go.Scatter(
                x=x, y=np.asarray(s.y, dtype=float), mode="lines", name=s.label, legendgroup=s.label,
                line={"color": s.color, "width": s.width, "dash": s.dash, "shape": s.shape},
                customdata=custom,
                hovertemplate=f"<b>{s.label}</b><br>t = %{{x:.0f}} {x_unit}<br>%{{y:{s.hover_fmt}}}{unit}{ci_txt}<extra></extra>",
            )
        )
    apply_chart_theme(fig, theme, height=height, x_title=x_title, y_title=y_title, legend=legend)
    if y_percent:
        fig.update_yaxes(tickformat=".0%")
    if y_range is not None:
        fig.update_yaxes(range=list(y_range))
    if x_range is not None:
        fig.update_xaxes(range=list(x_range))
    return fig


def add_point_markers(fig: go.Figure, x: Sequence[float], y: Sequence[float], color: str, theme: str,
                      label: str, text: Optional[Sequence[str]] = None) -> None:
    """Emphasised reference points (for example selected horizons)."""
    fig.add_trace(
        go.Scatter(
            x=list(x), y=list(y), mode="markers+text" if text is not None else "markers",
            text=list(text) if text is not None else None, textposition="top center",
            textfont={"family": FONT_SANS, "size": 11, "color": get_color("text_primary", theme)},
            marker={"size": 9, "color": color, "line": {"width": 2, "color": get_color("bg_elevated", theme)}},
            name=label, showlegend=False, hovertemplate=f"{label}<br>t = %{{x:.0f}} mån<br>%{{y:.1%}}<extra></extra>",
        )
    )


def empty_figure(theme: str, message: str, height: int = 300) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=message, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False,
                       font={"size": 14, "color": get_color("text_secondary", theme)})
    apply_chart_theme(fig, theme, height=height, legend="none")
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig
