"""Riskfunktioner — Smoothed hazard rate curves with piecewise overlay.

Displays Nelson-Aalen smoothed hazard estimates per domain, with
piecewise simulation overlay for romantic domain, annotation markers
for peak risk periods, and bandwidth control.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import plotly.graph_objects as go
import streamlit as st
from lifelines import NelsonAalenFitter

from config.constants import SWEDISH_LABELS
from config.ui_constants import APP_VERSION, DOMAIN_CONFIG
from dashboard.components.layout import (
    render_card_header,
    render_empty_state,
    render_error_card,
    render_footer_note,
    render_page_header,
    render_plotly_chart_box,
)
from dashboard.components.theme import get_color, get_plotly_base_layout, hex_to_rgba
from models.survival_models import _prepare_domain_df
from scripts.loader import load_all_domains


# Piecewise exponential breakpoints and hazard rates from simulation (romantic)
ROMANTIC_PIECEWISE_BREAKPOINTS = [0, 12, 36, 84, 180, 360]
ROMANTIC_PIECEWISE_HAZARDS = [0.005, 0.008, 0.006, 0.003, 0.002]


# ---------------------------------------------------------------------------
# Cached data loading
# ---------------------------------------------------------------------------


@st.cache_data(show_spinner="Laddar data...")
def _load_data():
    return load_all_domains()


@st.cache_resource(show_spinner="Anpassar riskfunktion...")
def _fit_nelson_aalen(domain: str):
    """Fit Nelson-Aalen estimator for a domain."""
    df_all = _load_data()
    T, E, _ = _prepare_domain_df(df_all, domain)
    naf = NelsonAalenFitter()
    naf.fit(T, E, label=domain)
    return naf, T, E


# ---------------------------------------------------------------------------
# render()
# ---------------------------------------------------------------------------


def render() -> None:
    """Render the Riskfunktioner page."""
    theme = st.session_state.get("theme", "light")

    render_page_header(
        eyebrow=SWEDISH_LABELS["eyebrow_hazard"],
        title=SWEDISH_LABELS["nav_hazard_rates"],
        subtitle=SWEDISH_LABELS["hazard_rates_lead"],
    )

    try:
        _ = _load_data()
    except (FileNotFoundError, ValueError):
        render_error_card(
            SWEDISH_LABELS["error_load_failed"],
            SWEDISH_LABELS["error_data_missing_body"],
        )
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    # Domain selector
    domain_options = list(DOMAIN_CONFIG.keys())
    domain_labels = [DOMAIN_CONFIG[d]["label"] for d in domain_options]
    selected_labels = st.multiselect(
        SWEDISH_LABELS["select_domains"],
        domain_labels,
        default=domain_labels,
        key="hz_domains",
    )
    selected_domains = [
        d for d, lbl in zip(domain_options, domain_labels) if lbl in selected_labels
    ]

    if not selected_domains:
        render_empty_state(
            SWEDISH_LABELS["empty_no_domain_title"],
            SWEDISH_LABELS["empty_no_domain_guidance"],
        )
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    # Bandwidth slider
    bandwidth = st.slider(SWEDISH_LABELS["hazard_bandwidth"], 1.0, 20.0, 5.0, key="hz_bw")

    # Fit models
    domain_data = {}
    for domain in selected_domains:
        naf, T, E = _fit_nelson_aalen(domain)
        domain_data[domain] = {"naf": naf, "T": T, "E": E}

    # --- Build hazard rate chart ---
    render_card_header(
        SWEDISH_LABELS["hazard_chart_card_title"],
        SWEDISH_LABELS["hazard_chart_card_sub"],
        SWEDISH_LABELS["hazard_chart_tag"],
    )
    fig = go.Figure()

    for domain in selected_domains:
        cfg = DOMAIN_CONFIG[domain]
        color = get_color(cfg["token"], theme)
        naf = domain_data[domain]["naf"]

        # Smoothed hazard via kernel
        smoothed = naf.smoothed_hazard_(bandwidth)
        times = smoothed.index.values
        hazard_vals = smoothed.values.flatten()

        fig.add_trace(
            go.Scatter(
                x=times,
                y=hazard_vals,
                mode="lines",
                name=f"{cfg['label']}{SWEDISH_LABELS['hazard_trace_smooth_suffix']}",
                line={"color": color, "width": 2},
                hovertemplate="Tid: %{x:.0f} mån<br>Risk: %{y:.4f}<extra></extra>",
            )
        )

        # Visual 5: Piecewise overlay for romantic domain
        if domain == "romantisk":
            pw_x = []
            pw_y = []
            for i, h in enumerate(ROMANTIC_PIECEWISE_HAZARDS):
                t_start = ROMANTIC_PIECEWISE_BREAKPOINTS[i]
                t_end = ROMANTIC_PIECEWISE_BREAKPOINTS[i + 1]
                pw_x.extend([t_start, t_end])
                pw_y.extend([h, h])

            fig.add_trace(
                go.Scatter(
                    x=pw_x,
                    y=pw_y,
                    mode="lines",
                    name=SWEDISH_LABELS["hazard_trace_step"],
                    line={
                        "color": hex_to_rgba(color, 0.4),
                        "width": 1.5,
                        "shape": "hv",
                    },
                )
            )

    # Annotation markers for peak risk periods
    if "romantisk" in selected_domains:
        # Find peak of romantic smoothed hazard
        naf_rom = domain_data["romantisk"]["naf"]
        smoothed_rom = naf_rom.smoothed_hazard_(bandwidth)
        peak_idx = smoothed_rom.values.argmax()
        peak_time = smoothed_rom.index[peak_idx]
        peak_val = smoothed_rom.values[peak_idx][0]

        fig.add_annotation(
            x=peak_time,
            y=peak_val,
            text=SWEDISH_LABELS["hazard_ann_divorce_peak"],
            showarrow=True,
            arrowhead=2,
            ax=40,
            ay=-30,
            font={"size": 10, "color": get_color("romantic", theme)},
        )

    if "arbetsplats" in selected_domains:
        # Early workplace peak (0-12 months probation period)
        naf_arb = domain_data["arbetsplats"]["naf"]
        smoothed_arb = naf_arb.smoothed_hazard_(bandwidth)
        early_mask = smoothed_arb.index <= 12
        if early_mask.any():
            early_vals = smoothed_arb[early_mask]
            if len(early_vals) > 0:
                peak_idx = early_vals.values.argmax()
                peak_time = early_vals.index[peak_idx]
                peak_val = early_vals.values[peak_idx][0]

                fig.add_annotation(
                    x=peak_time,
                    y=peak_val,
                    text=SWEDISH_LABELS["hazard_ann_probation"],
                    showarrow=True,
                    arrowhead=2,
                    ax=-40,
                    ay=-25,
                    font={"size": 10, "color": get_color("workplace", theme)},
                )

    # Visual 5 annotation
    if "romantisk" in selected_domains:
        fig.add_annotation(
            x=0.02,
            y=0.98,
            xref="paper",
            yref="paper",
            text=SWEDISH_LABELS["hazard_ann_paper_note"],
            showarrow=False,
            font={"size": 9, "color": get_color("text_tertiary", theme)},
            xanchor="left",
            yanchor="top",
        )

    fig.update_layout(
        **get_plotly_base_layout(theme),
        xaxis_title=SWEDISH_LABELS["survival_axis_time"],
        yaxis_title=SWEDISH_LABELS["hazard_chart_card_title"],
        height=480,
        margin={"l": 50, "r": 20, "t": 24, "b": 50},
        legend={"x": 0.65, "y": 0.95, "font": {"size": 11}, "bgcolor": "rgba(0,0,0,0)"},
    )

    render_plotly_chart_box(
        fig,
        caption=SWEDISH_LABELS["hazard_plot_caption"],
        filename="riskfunktion",
        theme=theme,
    )

    with st.expander(SWEDISH_LABELS["hazard_expander_help"]):
        st.markdown(SWEDISH_LABELS["hazard_expander_help_md"])

    render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
