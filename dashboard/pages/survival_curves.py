"""Overlevnadskurvor — Kaplan-Meier survival curves for all 3 domains.

Displays KM curves with CI bands, median markers, summary table with N/D,
PH diagnostics, and explanation expander.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config.constants import SWEDISH_LABELS
from config.ui_constants import APP_VERSION, DOMAIN_CONFIG
from dashboard.components.layout import (
    render_alert_card,
    render_card_header,
    render_empty_state,
    render_error_card,
    render_footer_note,
    render_page_header,
    render_plotly_chart_box,
)
from dashboard.components.theme import get_color, get_plotly_base_layout, hex_to_rgba
from models.survival_models import (
    _prepare_domain_df,
    check_and_handle_ph_violation,
    fit_cox_ph,
    fit_kaplan_meier,
    get_domain_covariates,
)
from scripts.loader import load_all_domains


# ---------------------------------------------------------------------------
# Cached data and model loading
# ---------------------------------------------------------------------------


@st.cache_data(show_spinner="Laddar data...")
def _load_data():
    return load_all_domains()


@st.cache_resource(show_spinner="Anpassar överlevnadsmodell...")
def _fit_km_and_cox(domain: str):
    """Fit KM and Cox models for a domain, return (kmf, cox, T, E, cox_df)."""
    df_all = _load_data()
    T, E, cox_df = _prepare_domain_df(df_all, domain)
    kmf = fit_kaplan_meier(T, E, label=domain)
    covariates = get_domain_covariates(domain)
    cox_model = fit_cox_ph(cox_df, "duration_months", "event_observed", covariates)
    return kmf, cox_model, T, E, cox_df


# ---------------------------------------------------------------------------
# render()
# ---------------------------------------------------------------------------


def render() -> None:
    """Render the Överlevnadskurvor page."""
    theme = st.session_state.get("theme", "light")

    render_page_header(
        eyebrow=SWEDISH_LABELS["eyebrow_survival_curves"],
        title=SWEDISH_LABELS["nav_survival_curves"],
        subtitle=SWEDISH_LABELS["survival_curves_lead"],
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
        key="sv_domains",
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

    # Time horizon slider
    time_max = st.slider(
        SWEDISH_LABELS["time_horizon_months"],
        min_value=12,
        max_value=360,
        value=240,
        step=12,
        help=SWEDISH_LABELS["time_horizon_help"],
        key="sv_time_max",
    )

    # Fit models for selected domains
    domain_data = {}
    for domain in selected_domains:
        kmf, cox_model, T, E, cox_df = _fit_km_and_cox(domain)
        domain_data[domain] = {
            "kmf": kmf,
            "cox": cox_model,
            "T": T,
            "E": E,
            "cox_df": cox_df,
            "n": len(T),
            "d": int(E.sum()),
        }

    # --- Build Plotly figure ---
    render_card_header(
        SWEDISH_LABELS["survival_chart_card_title"],
        SWEDISH_LABELS["survival_chart_card_sub"],
        SWEDISH_LABELS["survival_chart_tag"],
    )
    fig = go.Figure()
    ci_opacity = 0.12 if theme == "dark" else 0.08

    for domain in selected_domains:
        cfg = DOMAIN_CONFIG[domain]
        color = get_color(cfg["token"], theme)
        kmf = domain_data[domain]["kmf"]

        timeline = kmf.timeline
        sf = kmf.survival_function_at_times(timeline).values
        ci = kmf.confidence_interval_survival_function_
        ci_lower = ci.iloc[:, 0].values
        ci_upper = ci.iloc[:, 1].values

        # CI band
        fig.add_trace(
            go.Scatter(
                x=list(timeline) + list(timeline[::-1]),
                y=list(ci_upper) + list(ci_lower[::-1]),
                fill="toself",
                fillcolor=hex_to_rgba(color, ci_opacity),
                line={"width": 0},
                showlegend=False,
                hoverinfo="skip",
            )
        )

        # KM curve
        fig.add_trace(
            go.Scatter(
                x=timeline,
                y=sf,
                mode="lines",
                name=cfg["label"],
                line={"color": color, "width": 2},
                hovertemplate="Tid: %{x:.0f} mån<br>Överlevnad: %{y:.1%}<extra></extra>",
            )
        )

    # Visual 1: Median survival markers
    fig.add_hline(
        y=0.5,
        line_dash="dot",
        line_color=get_color("text_tertiary", theme),
        opacity=0.5,
    )

    for domain in selected_domains:
        cfg = DOMAIN_CONFIG[domain]
        color = get_color(cfg["token"], theme)
        kmf = domain_data[domain]["kmf"]
        median = kmf.median_survival_time_

        if np.isfinite(median):
            fig.add_vline(
                x=median,
                line_dash="dot",
                line_color=color,
                line_width=1,
                opacity=0.7,
            )
            fig.add_annotation(
                x=median,
                y=0.5,
                text=SWEDISH_LABELS["survival_median_fmt"].format(m=median),
                showarrow=True,
                arrowhead=0,
                ax=0,
                ay=-30,
                font={"size": 10, "color": color},
                bordercolor=color,
                borderwidth=1,
                borderpad=3,
                bgcolor=get_color("bg_primary", theme),
                opacity=0.9,
            )

    fig.update_layout(
        **get_plotly_base_layout(theme),
        xaxis_title=SWEDISH_LABELS["survival_axis_time"],
        yaxis_title=SWEDISH_LABELS["survival_axis_prob"],
        yaxis_range=[0, 1.05],
        height=480,
        margin={"l": 50, "r": 20, "t": 24, "b": 50},
        legend={"x": 0.7, "y": 0.95, "font": {"size": 11}, "bgcolor": "rgba(0,0,0,0)"},
    )
    fig.update_xaxes(range=[0, time_max])

    render_plotly_chart_box(
        fig,
        caption=SWEDISH_LABELS["survival_chart_caption"],
        filename="overlevnadskurva",
        theme=theme,
    )

    # --- Visual 2: Summary table with N and D ---
    st.subheader(SWEDISH_LABELS["summary_heading"])

    table_rows = []
    for domain in selected_domains:
        cfg = DOMAIN_CONFIG[domain]
        kmf = domain_data[domain]["kmf"]
        n = domain_data[domain]["n"]
        d = domain_data[domain]["d"]
        median = kmf.median_survival_time_

        sf_12 = kmf.predict(12) if 12 <= kmf.timeline.max() else np.nan
        sf_60 = kmf.predict(60) if 60 <= kmf.timeline.max() else np.nan
        event_rate = d / n if n > 0 else 0

        table_rows.append({
            SWEDISH_LABELS["col_domain"]: cfg["label"],
            SWEDISH_LABELS["col_n"]: f"{n:,}",
            SWEDISH_LABELS["col_events_d"]: f"{d:,}",
            SWEDISH_LABELS["col_median_m"]: f"{median:.0f}" if np.isfinite(median) else "—",
            SWEDISH_LABELS["col_1y"]: f"{sf_12:.0%}" if not np.isnan(sf_12) else "—",
            SWEDISH_LABELS["col_5y"]: f"{sf_60:.0%}" if not np.isnan(sf_60) else "—",
            SWEDISH_LABELS["col_event_rate"]: f"{event_rate:.0%}",
        })

    df_sum = pd.DataFrame(table_rows)
    st.dataframe(df_sum, use_container_width=True, hide_index=True)

    # CSV download
    csv_data = pd.DataFrame(table_rows).to_csv(index=False).encode("utf-8")
    st.download_button(
        SWEDISH_LABELS["download_csv"],
        csv_data,
        file_name=SWEDISH_LABELS["survival_download_filename"],
        mime="text/csv",
    )

    # --- PH diagnostics ---
    with st.expander(SWEDISH_LABELS["survival_expander_diag"]):
        st.markdown(SWEDISH_LABELS["survival_expander_diag_md"])

        for domain in selected_domains:
            cfg = DOMAIN_CONFIG[domain]
            cox = domain_data[domain]["cox"]
            cox_df = domain_data[domain]["cox_df"]
            covariates = get_domain_covariates(domain)

            st.markdown(f"**{cfg['label']}**")
            ph = check_and_handle_ph_violation(
                cox, cox_df, "duration_months", "event_observed", covariates
            )

            if ph["any_violation"]:
                violated = ph["ph_test_results"]
                violated_covs = violated[violated["violated"]]["covariate"].tolist()
                render_alert_card(
                    "warning",
                    SWEDISH_LABELS["ph_assumption"],
                    SWEDISH_LABELS["ph_broken_body"].format(covs=", ".join(violated_covs)),
                )
            else:
                render_alert_card(
                    "success",
                    SWEDISH_LABELS["ph_assumption"],
                    SWEDISH_LABELS["ph_ok_body"],
                )

            ph_view = ph["ph_test_results"][["covariate", "p_value", "violated"]].rename(
                columns={
                    "covariate": SWEDISH_LABELS["col_covariate"],
                    "p_value": SWEDISH_LABELS["col_p_value"],
                    "violated": SWEDISH_LABELS["col_broken"],
                }
            )
            st.dataframe(ph_view, use_container_width=True, hide_index=True)

    # --- Visual 3: Explanation expander ---
    with st.expander(SWEDISH_LABELS["survival_expander_what"]):
        st.markdown(SWEDISH_LABELS["survival_expander_what_md"])

    render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
