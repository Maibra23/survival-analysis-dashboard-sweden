import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from config.constants import SWEDISH_LABELS
from config.ui_constants import APP_VERSION, DOMAIN_CONFIG
from dashboard.components.layout import (
    render_card_header,
    render_error_card,
    render_footer_note,
    render_kpi_card,
    render_page_header,
    render_plotly_chart_box,
)
from dashboard.components.security import safe_error
from dashboard.components.theme import get_color, get_plotly_base_layout, hex_to_rgba

from models.survival_models import _prepare_domain_df, fit_kaplan_meier
from scripts.loader import load_all_domains

_PAGES = {
    "min_relation": st.Page("streamlit_pages/pg_min_relation.py", title=SWEDISH_LABELS["nav_min_relation"]),
    "subgroup": st.Page("streamlit_pages/pg_subgroup_comparison.py", title=SWEDISH_LABELS["nav_subgroup"]),
    "competing_risks": st.Page("streamlit_pages/pg_competing_risks.py", title=SWEDISH_LABELS["nav_competing_risks"]),
}


@st.cache_data(show_spinner="Laddar data...")
def _load_all():
    return load_all_domains()


@st.cache_resource(show_spinner="Anpassar överlevnadskurvor...")
def _fit_km_all_domains():
    df_all = _load_all()
    results = {}
    for domain in ["romantisk", "arbetsplats", "vanskap"]:
        T, E, _cox_df = _prepare_domain_df(df_all, domain)
        kmf = fit_kaplan_meier(T, E, label=domain)
        n = int(len(T))
        events = int(np.asarray(E).sum())
        median = float(kmf.median_survival_time_) if kmf.median_survival_time_ is not None else np.nan
        results[domain] = {
            "kmf": kmf,
            "n": n,
            "events": events,
            "event_rate": (events / n) if n > 0 else np.nan,
            "median": median,
        }
    return results


def _fmt_median_months(x: float) -> str:
    if x is None or (isinstance(x, float) and (np.isnan(x) or np.isinf(x))):
        return "—"
    if float(x) >= 1000:
        return "—"
    if abs(float(x) - round(float(x))) < 1e-9:
        return f"{int(round(float(x)))}"
    return f"{float(x):.1f}"


def render() -> None:
    theme = st.session_state.get("theme", "light")

    render_page_header(
        eyebrow=SWEDISH_LABELS["overview_eyebrow"],
        title=SWEDISH_LABELS["overview_title"],
        subtitle="",
        meta="",
        show_eyebrow=True,
        show_meta=False,
    )

    try:
        stats = _fit_km_all_domains()
    except Exception as e:
        safe_error(
            SWEDISH_LABELS["error_load_failed"],
            e,
            context="overview.render",
        )
        render_error_card(SWEDISH_LABELS["error_load_failed"], str(e))
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    domains = ["romantisk", "arbetsplats", "vanskap"]
    medians = [stats[d]["median"] for d in domains]
    valid_medians = [float(m) for m in medians if m is not None and not (isinstance(m, float) and np.isnan(m))]
    med_str = _fmt_median_months(float(np.nanmean(valid_medians))) if valid_medians else "—"

    total_n = len(_load_all())
    domains_n = len(domains)
    event_rates = [stats[d]["event_rate"] for d in domains]
    mean_dissolution_pct = (
        float(np.nanmean(event_rates) * 100.0) if event_rates else float("nan")
    )
    diss_str = "—" if mean_dissolution_pct is None or np.isnan(mean_dissolution_pct) else f"{mean_dissolution_pct:.1f}%"

    # 2×2 grid: better on tablet/mobile than four squeezed columns
    k1, k2 = st.columns(2)
    with k1:
        render_kpi_card(
            SWEDISH_LABELS["kpi_median_survival"],
            med_str,
            unit="mån",
            variant="primary",
        )
    with k2:
        render_kpi_card(
            SWEDISH_LABELS["kpi_sample_size"],
            f"{total_n:,}".replace(",", " "),
            variant="gold",
        )
    k3, k4 = st.columns(2)
    with k3:
        render_kpi_card(
            SWEDISH_LABELS["kpi_domains_covered"],
            str(domains_n),
            variant="success",
        )
    with k4:
        render_kpi_card(
            SWEDISH_LABELS["kpi_dissolution_rate"],
            diss_str,
            variant="danger",
        )

    with st.expander(SWEDISH_LABELS["expander_kpi_help_title"]):
        st.markdown(SWEDISH_LABELS["overview_expander_kpi_md"])

    render_card_header(
        SWEDISH_LABELS["overview_chart_title"],
        SWEDISH_LABELS["overview_chart_subtitle"],
        SWEDISH_LABELS["overview_chart_tag"],
    )

    fig = go.Figure()
    for domain in domains:
        kmf = stats[domain]["kmf"]
        sf = kmf.survival_function_
        x = sf.index.values
        y = sf.iloc[:, 0].values
        color = get_color(DOMAIN_CONFIG[domain]["token"], theme)
        fig.add_trace(
            go.Scatter(
                x=x,
                y=y,
                mode="lines",
                name=DOMAIN_CONFIG[domain]["label"],
                line=dict(color=color, width=2.5),
                hovertemplate="%{x:.0f} mån<br>%{y:.3f}<extra></extra>",
            )
        )

    fig.update_layout(
        **get_plotly_base_layout(theme),
        height=420,
        margin=dict(l=20, r=20, t=24, b=20),
        xaxis_title=SWEDISH_LABELS["axis_months"],
        yaxis_title=SWEDISH_LABELS["axis_survival"],
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0.0, font=dict(size=11), bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_yaxes(range=[0, 1], gridcolor=hex_to_rgba(get_color("border", theme), 0.6))
    render_plotly_chart_box(
        fig,
        caption=SWEDISH_LABELS["overview_chart_caption"],
        filename="oversikt_kurvor",
        theme=theme,
    )

    with st.expander(SWEDISH_LABELS["expander_chart_help_title"]):
        st.markdown(SWEDISH_LABELS["overview_expander_chart_md"])

    st.markdown(SWEDISH_LABELS["overview_summary_line"].format(n=total_n))

    st.markdown(f"### {SWEDISH_LABELS['snabbval_title']}")
    st.caption(SWEDISH_LABELS["snabbval_caption"])
    # Two columns on first row, full-width third — avoids three cramped columns on narrow viewports
    q1, q2 = st.columns(2)
    with q1:
        with st.container(border=True):
            st.markdown(f"**{SWEDISH_LABELS['nav_min_relation']}**")
            st.caption(SWEDISH_LABELS["quick_action_min_relation_desc"])
            st.page_link(_PAGES["min_relation"], label=SWEDISH_LABELS["nav_min_relation"])
    with q2:
        with st.container(border=True):
            st.markdown(f"**{SWEDISH_LABELS['quick_action_compare_groups']}**")
            st.caption(SWEDISH_LABELS["quick_action_compare_groups_desc"])
            st.page_link(_PAGES["subgroup"], label=SWEDISH_LABELS["nav_subgroup"])
    q3_col = st.columns(1)[0]
    with q3_col:
        with st.container(border=True):
            st.markdown(f"**{SWEDISH_LABELS['quick_action_competing']}**")
            st.caption(SWEDISH_LABELS["quick_action_competing_desc"])
            st.page_link(_PAGES["competing_risks"], label=SWEDISH_LABELS["nav_competing_risks"])

    with st.expander(SWEDISH_LABELS["about_project"], expanded=False):
        st.markdown(SWEDISH_LABELS["about_project_md"])

    render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
