import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config.constants import SUBGROUP_VARS, SWEDISH_LABELS
from config.ui_constants import APP_VERSION
from dashboard.components.layout import (
    render_alert_card,
    render_card_header,
    render_empty_state,
    render_error_card,
    render_footer_note,
    render_page_header,
    render_plotly_chart_box,
)
from dashboard.components.security import safe_error, safe_warning
from dashboard.components.theme import get_color, get_plotly_base_layout, hex_to_rgba
from models.survival_models import _prepare_domain_df, fit_kaplan_meier_by_group, run_log_rank_test
from scripts.loader import load_all_domains

DOMAIN_OPTIONS = ["romantisk", "arbetsplats", "vanskap"]


def _filter_domain_raw(df_all: pd.DataFrame, domain: str) -> pd.DataFrame:
    if domain == "romantisk":
        mask = df_all["relationship_type"].astype(str).str.startswith("romantisk_")
    elif domain == "arbetsplats":
        mask = df_all["relationship_type"] == "arbetsplats"
    elif domain == "vanskap":
        mask = df_all["relationship_type"] == "vanskap"
    else:
        raise ValueError(f"Okänd domän: {domain}")
    return df_all.loc[mask].copy()


@st.cache_data(show_spinner="Laddar data...")
def _load_all() -> pd.DataFrame:
    return load_all_domains()


@st.cache_data(show_spinner="Förbereder undergrupper...")
def _prepare_subgroup_df(domain: str, group_col: str) -> pd.DataFrame:
    df_all = _load_all()
    df_raw = _filter_domain_raw(df_all, domain).reset_index(drop=True)

    if len(df_raw) == 0:
        raise ValueError(f"Inga rader hittades för domän '{domain}'")
    if group_col not in df_raw.columns:
        raise ValueError(f"Kolumnen '{group_col}' saknas i datan för vald domän.")

    # Canonical survival/covariate frame (stable across dashboard)
    _, _, cox_df = _prepare_domain_df(df_all, domain)
    cox_df = cox_df.reset_index(drop=True)

    if len(cox_df) != len(df_raw):
        raise ValueError(
            "Datafel: antal rader matchar inte mellan förberedd modell-data och rådatan. "
            f"(cox_df={len(cox_df)}, raw={len(df_raw)})"
        )

    merged = cox_df.copy()
    merged[group_col] = df_raw[group_col].astype(str)

    merged = merged.replace([np.inf, -np.inf], np.nan).dropna(
        subset=["duration_months", "event_observed", group_col]
    )
    merged = merged[merged["duration_months"] >= 0]

    return merged.reset_index(drop=True)


def _palette(theme: str) -> list[str]:
    return [
        get_color("romantic", theme),
        get_color("workplace", theme),
        get_color("friendship", theme),
        get_color("accent", theme),
        get_color("success_text", theme),
        get_color("info_text", theme),
        get_color("danger_text", theme),
        get_color("text_secondary", theme),
    ]


def _first_time_at_or_below(values: np.ndarray, times: np.ndarray, threshold: float) -> float:
    if len(values) == 0:
        return float("nan")
    idx = np.where(values <= threshold)[0]
    if len(idx) == 0:
        return float("nan")
    return float(times[int(idx[0])])


def _median_and_ci_months(kmf) -> tuple[float, float, float]:
    median = float(kmf.median_survival_time_) if np.isfinite(kmf.median_survival_time_) else float("nan")

    ci = getattr(kmf, "confidence_interval_survival_function_", None)
    if ci is None or len(ci) == 0:
        return median, float("nan"), float("nan")

    times = ci.index.values.astype(float)
    lower = ci.iloc[:, 0].values.astype(float)
    upper = ci.iloc[:, 1].values.astype(float)

    median_lower = _first_time_at_or_below(upper, times, 0.5)
    median_upper = _first_time_at_or_below(lower, times, 0.5)
    return median, median_lower, median_upper


def render() -> None:
    theme = st.session_state.get("theme", "light")
    render_page_header(
        eyebrow=SWEDISH_LABELS["eyebrow_subgroup"],
        title=SWEDISH_LABELS["nav_subgroup"],
        subtitle=SWEDISH_LABELS["subgroup_lead"],
    )

    domain = st.selectbox(SWEDISH_LABELS["select_domain"], DOMAIN_OPTIONS)
    group_label = st.selectbox(SWEDISH_LABELS["compare_by"], list(SUBGROUP_VARS[domain].keys()))
    group_col = SUBGROUP_VARS[domain][group_label]

    time_max = st.slider(
        SWEDISH_LABELS["time_horizon_months"],
        min_value=12,
        max_value=360,
        value=240,
        step=12,
        help=SWEDISH_LABELS["time_horizon_help"],
        key="subgroup_time_max",
    )

    try:
        df = _prepare_subgroup_df(domain, group_col)
    except Exception as e:
        safe_error(
            SWEDISH_LABELS["error_subgroup_prepare"],
            e,
            context="subgroup_comparison.prepare_subgroup_df",
        )
        render_error_card(SWEDISH_LABELS["error_load_failed"], str(e))
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    groups = df[group_col].unique().tolist()
    if len(groups) < 2:
        render_empty_state(
            SWEDISH_LABELS["empty_few_groups_title"],
            SWEDISH_LABELS["empty_few_groups_guidance"],
        )
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    try:
        with st.spinner("Anpassar överlevnadsmodell..."):
            km_by_group = fit_kaplan_meier_by_group(
                df=df,
                duration_col="duration_months",
                event_col="event_observed",
                group_col=group_col,
            )
    except Exception as e:
        safe_error(
            SWEDISH_LABELS["error_subgroup_km"],
            e,
            context="subgroup_comparison.fit_km_by_group",
        )
        render_error_card(SWEDISH_LABELS["error_load_failed"], str(e))
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    render_card_header(
        SWEDISH_LABELS["subgroup_chart_card_title"],
        SWEDISH_LABELS["subgroup_chart_card_sub"],
        SWEDISH_LABELS["subgroup_chart_tag"],
    )
    fig = go.Figure()
    palette = _palette(theme)
    ci_opacity = 0.12 if theme == "dark" else 0.08

    group_names = list(km_by_group.keys())

    for i, g in enumerate(group_names):
        kmf = km_by_group[g]
        color = palette[i % len(palette)]

        timeline = kmf.timeline
        sf = kmf.survival_function_at_times(timeline).values
        ci = kmf.confidence_interval_survival_function_
        ci_lower = ci.iloc[:, 0].values
        ci_upper = ci.iloc[:, 1].values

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

        fig.add_trace(
            go.Scatter(
                x=timeline,
                y=sf,
                mode="lines",
                name=str(g),
                line={"color": color, "width": 2},
                hovertemplate="Grupp: %{fullData.name}<br>Tid: %{x:.0f} mån<br>S(t): %{y:.3f}<extra></extra>",
            )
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
        caption=SWEDISH_LABELS["subgroup_chart_caption"],
        filename="undergrupp_km",
        theme=theme,
    )

    st.subheader(SWEDISH_LABELS["summary_heading"])
    table_rows = []

    for g in group_names:
        kmf = km_by_group[g]
        n = int((df[group_col] == g).sum())
        median, med_lo, med_hi = _median_and_ci_months(kmf)

        ki = "—"
        if np.isfinite(med_lo) and np.isfinite(med_hi):
            ki = f"{med_lo:.0f}–{med_hi:.0f}"

        table_rows.append(
            {
                SWEDISH_LABELS["col_group"]: str(g),
                SWEDISH_LABELS["col_n"]: f"{n:,}",
                SWEDISH_LABELS["col_median_m"]: f"{median:.0f}" if np.isfinite(median) else "—",
                SWEDISH_LABELS["col_ci95"]: ki,
            }
        )

    st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

    csv_data = pd.DataFrame(table_rows).to_csv(index=False).encode("utf-8")
    st.download_button(
        SWEDISH_LABELS["download_csv"],
        csv_data,
        file_name=SWEDISH_LABELS["subgroup_download_filename"],
        mime="text/csv",
    )

    try:
        with st.spinner("Beräknar log-rank test..."):
            lr = run_log_rank_test(
                df=df,
                duration_col="duration_months",
                event_col="event_observed",
                group_col=group_col,
            )
            p_value = float(lr["p_value"])
    except Exception as e:
        safe_warning(
            SWEDISH_LABELS["warning_logrank"],
            e,
            context="subgroup_comparison.log_rank",
        )
        render_error_card(SWEDISH_LABELS["error_load_failed"], str(e))
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    st.markdown(SWEDISH_LABELS["subgroup_logrank_line"].format(p=p_value))

    raw_unique = df[group_col].unique().tolist()
    g1 = str(raw_unique[0])
    g2 = str(raw_unique[1])
    m1 = km_by_group.get(g1).median_survival_time_ if g1 in km_by_group else float("nan")
    m2 = km_by_group.get(g2).median_survival_time_ if g2 in km_by_group else float("nan")
    if np.isfinite(m1) and np.isfinite(m2):
        st.markdown(SWEDISH_LABELS["subgroup_median_diff"].format(v=abs(m2 - m1)))
    else:
        st.markdown(SWEDISH_LABELS["subgroup_median_diff_na"])

    if p_value < 0.05:
        render_alert_card("success", SWEDISH_LABELS["alert_sig_title"], SWEDISH_LABELS["alert_sig_ok"])
    else:
        render_alert_card("info", SWEDISH_LABELS["alert_sig_title"], SWEDISH_LABELS["alert_sig_no"])

    with st.expander(SWEDISH_LABELS["expander_logrank_title"]):
        st.markdown(SWEDISH_LABELS["subgroup_expander_logrank_md"])

    render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
