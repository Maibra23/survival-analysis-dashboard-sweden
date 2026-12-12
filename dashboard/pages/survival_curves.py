"""Överlevnadskurvor: Kaplan-Meier survival curves for all three domains.

Main figure: KM step curves with 95 % CI, censoring marks, medians and a
number-at-risk table. Supporting: fixed-time comparison, summary table and
proportional hazards diagnostics.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config.constants import SWEDISH_LABELS
from config.ui_constants import COVARIATE_LABELS, DOMAIN_CONFIG, MODEL_LABELS, SIMULATED_PERIOD_NOTE
from dashboard.components.charts import (
    DOMAIN_DASH,
    DOMAIN_SYMBOL,
    KMSeries,
    apply_chart_theme,
    domain_color,
    km_figure,
)
from dashboard.components.formatting import fmt_int, fmt_interval, fmt_months, fmt_p, fmt_pct
from dashboard.components.layout import (
    render_chart,
    render_empty_state,
    render_error_card,
    render_filter_bar,
    render_methodology_panel,
    render_notice,
    render_page_footer,
    render_page_header,
    render_section_heading,
    render_table,
    status_badge_html,
)
from dashboard.components.theme import current_theme
from models.derived_metrics import km_at_times, km_summary, number_at_risk, risk_table_times
from models.survival_models import (
    _prepare_domain_df,
    check_and_handle_ph_violation,
    fit_cox_ph,
    fit_kaplan_meier,
    get_domain_covariates,
)
from scripts.loader import load_all_domains

FIXED_TIMES = {12: "1 år", 24: "2 år", 60: "5 år", 120: "10 år", 180: "15 år", 240: "20 år"}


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


@st.cache_data(show_spinner="Testar proportionella risker...")
def _ph_results(domain: str) -> pd.DataFrame:
    kmf, cox, T, E, cox_df = _fit_km_and_cox(domain)
    ph = check_and_handle_ph_violation(cox, cox_df, "duration_months", "event_observed", get_domain_covariates(domain))
    return ph["ph_test_results"][["covariate", "p_value", "violated"]].copy()


def _fixed_time_figure(rows: pd.DataFrame, domains: list, theme: str) -> go.Figure:
    fig = go.Figure()
    times = sorted(rows["time"].unique())
    cats = [FIXED_TIMES[int(t)] for t in times]
    n = len(domains)
    for i, d in enumerate(domains):
        sub = rows[rows["domain"] == d].set_index("time").reindex(times)
        offset = (i - (n - 1) / 2) * 0.22
        x = np.arange(len(times)) + offset
        fig.add_trace(
            go.Scatter(
                x=x, y=sub["survival"], mode="markers", name=DOMAIN_CONFIG[d]["label"],
                marker={"symbol": DOMAIN_SYMBOL[d], "size": 10, "color": domain_color(d, theme)},
                error_y={"type": "data", "symmetric": False, "array": (sub["ci_upper"] - sub["survival"]).values,
                         "arrayminus": (sub["survival"] - sub["ci_lower"]).values, "thickness": 1.5, "width": 5,
                         "color": domain_color(d, theme)},
                customdata=np.stack([cats, sub["ci_lower"], sub["ci_upper"]], axis=1),
                hovertemplate=f"<b>{DOMAIN_CONFIG[d]['label']}</b><br>%{{customdata[0]}}<br>S(t) = %{{y:.1%}}"
                "<br>95 % KI [%{customdata[1]:.1%}; %{customdata[2]:.1%}]<extra></extra>",
            )
        )
    apply_chart_theme(fig, theme, height=380, y_title="Andel pågående relationer, S(t)", x_title="Tid sedan start")
    fig.update_xaxes(tickvals=list(range(len(times))), ticktext=cats, range=[-0.6, len(times) - 0.4], showgrid=False)
    fig.update_yaxes(tickformat=".0%", range=[0, 1.02])
    return fig


def render() -> None:
    """Render the Överlevnadskurvor page."""
    theme = current_theme()

    render_page_header(
        eyebrow="Analys · Kaplan-Meier",
        title=SWEDISH_LABELS["nav_survival_curves"],
        subtitle=(
            "Andelen relationer som fortfarande pågår över tid, skattad icke-parametriskt med Kaplan-Meier. "
            "Censurerade relationer, som fortfarande pågår när uppföljningen slutar, bidrar med information fram "
            "till censureringstidpunkten."
        ),
        provenance=("simulated", "model"),
        meta_chips=("Kaplan-Meier", "95 % KI, Greenwood"),
    )

    try:
        _ = _load_data()
    except (FileNotFoundError, ValueError):
        render_error_card(SWEDISH_LABELS["error_load_failed"])
        render_page_footer([SWEDISH_LABELS["data_source"]])
        st.stop()

    domain_options = list(DOMAIN_CONFIG.keys())
    domain_labels = [DOMAIN_CONFIG[d]["label"] for d in domain_options]
    c1, c2, c3 = render_filter_bar([2, 2, 1.2])
    with c1:
        selected_labels = st.multiselect(SWEDISH_LABELS["select_domains"], domain_labels, default=domain_labels, key="sv_domains")
    with c2:
        time_max = st.slider(
            "Visad tidsperiod (månader)", min_value=12, max_value=360, value=240, step=12,
            help="Begränsar x-axeln. Skattningarna påverkas inte.", key="sv_time_max",
        )
    with c3:
        show_ci = st.toggle("Konfidensband", value=True, key="sv_ci")
        show_cens = st.toggle("Censurering", value=True, key="sv_cens")
    selected_domains = [d for d, lbl in zip(domain_options, domain_labels) if lbl in selected_labels]

    if not selected_domains:
        render_empty_state(SWEDISH_LABELS["empty_no_domain_title"], SWEDISH_LABELS["empty_no_domain_guidance"])
        render_page_footer([SWEDISH_LABELS["data_source"]])
        st.stop()

    data = {}
    for d in selected_domains:
        kmf, cox_model, T, E, cox_df = _fit_km_and_cox(d)
        data[d] = {"kmf": kmf, "cox": cox_model, "T": np.asarray(T), "E": np.asarray(E), "cox_df": cox_df}

    # --- Main figure -------------------------------------------------------
    series = [
        KMSeries(DOMAIN_CONFIG[d]["label"], data[d]["kmf"], data[d]["T"], data[d]["E"], domain_color(d, theme),
                 DOMAIN_DASH[d], DOMAIN_SYMBOL[d])
        for d in selected_domains
    ]
    fig = km_figure(series, theme, x_max=float(time_max), risk_times=risk_table_times(float(time_max)),
                    show_ci=show_ci, show_censoring=show_cens, height=600)
    render_chart(
        fig,
        title="Kaplan-Meier-kurvor per domän",
        subtitle="Prickade lodlinjer markerar medianen. Små streck markerar censurering (grupperad per två månader).",
        note="Tabellen under diagrammet anger antal relationer som fortfarande följs vid varje tidpunkt. Kurvan slutar vid längsta uppföljning.",
        source="simulerad individdata, egna beräkningar",
        filename="overlevnadskurvor_km",
        key=f"sv_km_{theme}",
        zoom_reset=True,
    )

    # --- Fixed-time comparison --------------------------------------------
    render_section_heading(
        "Jämförelse vid fasta tidpunkter",
        "Skattad andel pågående relationer med 95 % konfidensintervall vid valda tidpunkter.",
        eyebrow="Fast tidshorisont",
    )
    picked = st.pills(
        "Tidpunkter", list(FIXED_TIMES.keys()), format_func=lambda t: FIXED_TIMES[t],
        selection_mode="multi", default=[12, 60, 120], key="sv_fixed_times",
    )
    picked = sorted(picked or [60])
    rows = []
    for d in selected_domains:
        at = km_at_times(data[d]["kmf"], picked)
        risk = number_at_risk(data[d]["T"], picked)
        for (_, r), nr in zip(at.iterrows(), risk):
            rows.append({"domain": d, "time": r["time"], "survival": r["survival"], "ci_lower": r["ci_lower"],
                         "ci_upper": r["ci_upper"], "at_risk": int(nr)})
    fixed = pd.DataFrame(rows)
    fl, fr = st.columns([1, 1], gap="large")
    with fl:
        render_chart(_fixed_time_figure(fixed, selected_domains, theme), filename="overlevnad_fasta_tidpunkter",
                     note="Ett saknat värde betyder att tidpunkten ligger efter domänens längsta uppföljning.",
                     key=f"sv_fixed_{theme}")
    with fr:
        tbl = pd.DataFrame(
            {
                "Domän": [DOMAIN_CONFIG[d]["label"] for d in fixed["domain"]],
                "Tid": [FIXED_TIMES[int(t)] for t in fixed["time"]],
                "S(t)": [fmt_pct(v, 1) for v in fixed["survival"]],
                "95 % KI": [fmt_interval(a, b, kind="pct", decimals=1) for a, b in zip(fixed["ci_lower"], fixed["ci_upper"])],
                "I risk": [fmt_int(v) for v in fixed["at_risk"]],
            }
        )
        render_table(tbl, numeric_cols=["S(t)", "95 % KI", "I risk"], caption="Skattning per tidpunkt",
                     download_name="overlevnad_fasta_tidpunkter.csv", download_df=fixed, key="sv_dl_fixed")

    # --- Summary table -----------------------------------------------------
    render_section_heading("Sammanfattning per domän", eyebrow="Tabell")
    summ_rows, export_rows = [], []
    for d in selected_domains:
        s = km_summary(data[d]["kmf"], data[d]["T"], data[d]["E"])
        at = km_at_times(data[d]["kmf"], [12, 60])
        summ_rows.append(
            {
                SWEDISH_LABELS["col_domain"]: DOMAIN_CONFIG[d]["label"],
                "N": fmt_int(s["n"]),
                "Händelser": fmt_int(s["events"]),
                "Censurerade": fmt_int(s["censored"]),
                "Median": fmt_months(s["median"]),
                "Median 95 % KI": fmt_interval(s["median_ci_lower"], s["median_ci_upper"], kind="num", decimals=0),
                "S(1 år)": fmt_pct(at.iloc[0]["survival"]),
                "S(5 år)": fmt_pct(at.iloc[1]["survival"]),
            }
        )
        export_rows.append({"domain": d, **s, "S_12": at.iloc[0]["survival"], "S_60": at.iloc[1]["survival"]})
    render_table(
        pd.DataFrame(summ_rows),
        numeric_cols=["N", "Händelser", "Censurerade", "Median", "Median 95 % KI", "S(1 år)", "S(5 år)"],
        swatches={DOMAIN_CONFIG[d]["label"]: domain_color(d, theme) for d in selected_domains},
        swatch_col=SWEDISH_LABELS["col_domain"],
        note="Median i månader. S(t) är skattad andel pågående relationer vid tiden t.",
        download_name=SWEDISH_LABELS["survival_download_filename"],
        download_df=pd.DataFrame(export_rows),
        key="sv_dl_summary",
    )

    # --- PH diagnostics ----------------------------------------------------
    with st.expander("Diagnostik: antagandet om proportionella risker (Cox)"):
        st.markdown(
            "Cox-modellen, som används på andra sidor, antar att varje faktors effekt på risken är konstant över tid. "
            "Testet bygger på Schoenfeld-residualer (rangtransformerad tid). Ett lågt p-värde tyder på att effekten "
            "förändras över tid. Med 10 000 observationer blir även små avvikelser statistiskt signifikanta."
        )
        for d in selected_domains:
            ph = _ph_results(d)
            st.markdown(f"**{DOMAIN_CONFIG[d]['label']}**")
            tbl = pd.DataFrame(
                {
                    SWEDISH_LABELS["col_covariate"]: [COVARIATE_LABELS.get(c, c) for c in ph["covariate"]],
                    "p-värde": [fmt_p(p) for p in ph["p_value"]],
                    "Bedömning": [
                        status_badge_html("Avvikelse (p < 0,05)", "warning") if v else status_badge_html("Ingen tydlig avvikelse", "neutral")
                        for v in ph["violated"]
                    ],
                }
            )
            render_table(tbl, numeric_cols=["p-värde"], html_cols=["Bedömning"])

    render_methodology_panel(
        "Metod och tolkning",
        """
**Kaplan-Meier** skattar S(t), sannolikheten att en relation fortfarande pågår vid tiden t, som en produkt
av andelen som överlever varje händelsetidpunkt. Censurerade relationer räknas som pågående fram till
censureringen och lämnar sedan riskmängden.

**Konfidensband** är punktvisa 95 % intervall med Greenwoods variansformel på log(-log)-skala
(standard i lifelines). De gäller en tidpunkt i taget och är inte ett simultant band för hela kurvan.

**Medianen** är den första tid då S(t) understiger 0,5. Dess konfidensintervall läses av där bandets
gränser korsar 0,5. Om kurvan aldrig når 0,5 är medianen inte skattbar.

**Antal i risk** visar hur många relationer som skattningen bygger på vid varje tid. När antalet är litet
blir kurvan osäker, vilket syns som ett bredare band i kurvans högra del.

**Tolkning.** Domänerna beskriver olika slags avslut. En brantare kurva betyder fler avslut tidigt,
inte att en domän är bättre eller sämre. Data är simulerade.
""",
    )

    render_page_footer(
        [SWEDISH_LABELS["data_source"]],
        period=SIMULATED_PERIOD_NOTE,
        observations="10 000 per domän",
        model=MODEL_LABELS["km"],
    )
