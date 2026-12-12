"""Riskfunktioner: smoothed hazard rates and cumulative hazard per domain.

The hazard h(t) is the instantaneous rate of ending at time t among
relationships that have lasted until t. It is estimated with the Nelson-Aalen
estimator and kernel smoothing (lifelines); the cumulative hazard H(t) is the
unsmoothed Nelson-Aalen estimate.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from lifelines import NelsonAalenFitter

from config.constants import SWEDISH_LABELS
from config.ui_constants import DOMAIN_CONFIG, MODEL_LABELS, SIMULATED_PERIOD_NOTE
from dashboard.components.charts import DOMAIN_DASH, CurveSeries, curve_figure, domain_color
from dashboard.components.formatting import fmt_interval, fmt_num, fmt_pct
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
)
from dashboard.components.theme import current_theme, get_color
from models.survival_models import _prepare_domain_df
from scripts.loader import load_all_domains

# Baseline hazard of the simulator for marriages (aktenskap) at the reference
# level of every covariate, per month. Mirrors ``aktenskap_breakpoints`` and
# ``aktenskap_hazards`` in scripts/simulate_swedish.py; tests/test_ui_design_system.py
# fails if the two drift apart.
ROMANTIC_PIECEWISE_BREAKPOINTS = [0, 12, 36, 84, 180, 240]
ROMANTIC_PIECEWISE_HAZARDS = [0.003, 0.005, 0.004, 0.002, 0.001]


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


@st.cache_data(show_spinner=False)
def _smoothed(domain: str, bandwidth: float) -> pd.DataFrame:
    naf, _, _ = _fit_nelson_aalen(domain)
    h = naf.smoothed_hazard_(bandwidth)
    ci = naf.smoothed_hazard_confidence_intervals_(bandwidth)
    a, b = ci.iloc[:, 0].values, ci.iloc[:, 1].values
    return pd.DataFrame(
        {"time": h.index.values.astype(float), "hazard": h.values.ravel(), "lower": np.minimum(a, b), "upper": np.maximum(a, b)}
    )


def _hazard_figure(domains, bandwidth, theme, show_baseline, x_max):
    series = []
    for d in domains:
        sm = _smoothed(d, bandwidth)
        sm = sm[sm["time"] <= x_max]
        series.append(
            CurveSeries(DOMAIN_CONFIG[d]["label"], sm["time"].values, sm["hazard"].values, domain_color(d, theme),
                        lower=sm["lower"].values, upper=sm["upper"].values, dash=DOMAIN_DASH[d], hover_fmt=".2%",
                        hover_unit="per månad")
        )
    fig = curve_figure(series, theme, height=460, x_title="Tid sedan relationens start (månader)",
                       y_title="Risk per månad, h(t)", y_percent=False, x_range=[0, x_max])
    fig.update_yaxes(tickformat=".1%", rangemode="tozero")
    if show_baseline and "romantisk" in domains:
        xs, ys = [], []
        for i, h in enumerate(ROMANTIC_PIECEWISE_HAZARDS):
            xs.extend([ROMANTIC_PIECEWISE_BREAKPOINTS[i], ROMANTIC_PIECEWISE_BREAKPOINTS[i + 1]])
            ys.extend([h, h])
        fig.add_trace(
            go.Scatter(x=xs, y=ys, mode="lines", name="Simulatorns baslinje (äktenskap, referensprofil)",
                       line={"color": get_color("series_neutral", theme), "width": 1.6, "dash": "dashdot"},
                       hovertemplate="Simulatorns baslinje<br>%{y:.2%} per månad<extra></extra>")
        )
    # Peak annotations, computed from the plotted estimate
    for d in domains:
        sm = _smoothed(d, bandwidth)
        sm = sm[(sm["time"] >= bandwidth) & (sm["time"] <= min(x_max - 2 * bandwidth, sm["time"].max() - bandwidth))]
        if len(sm) == 0:
            continue
        r = sm.loc[sm["hazard"].idxmax()]
        fig.add_annotation(
            x=r["time"], y=r["hazard"], text=f"Högst: {fmt_num(r['time'], 0)} mån", showarrow=True, arrowhead=0,
            ax=0, ay=-26, font={"size": 11, "color": domain_color(d, theme)},
            bgcolor=get_color("bg_elevated", theme), bordercolor=domain_color(d, theme), borderwidth=1, borderpad=3,
        )
    return fig


def _cumulative_figure(domains, theme, x_max):
    series = []
    for d in domains:
        naf, _, _ = _fit_nelson_aalen(d)
        ch = naf.cumulative_hazard_
        ci = naf.confidence_interval_
        t = ch.index.values.astype(float)
        keep = t <= x_max
        series.append(
            CurveSeries(DOMAIN_CONFIG[d]["label"], t[keep], ch.values.ravel()[keep], domain_color(d, theme),
                        lower=ci.iloc[:, 0].values[keep], upper=ci.iloc[:, 1].values[keep], dash=DOMAIN_DASH[d],
                        shape="hv", hover_fmt=".3f")
        )
    fig = curve_figure(series, theme, height=440, x_title="Tid sedan relationens start (månader)",
                       y_title="Kumulativ risk, H(t)", y_percent=False, x_range=[0, x_max])
    fig.update_yaxes(tickformat=".2f", rangemode="tozero")
    return fig


def render() -> None:
    """Render the Riskfunktioner page."""
    theme = current_theme()

    render_page_header(
        eyebrow="Analys · Riskfunktioner",
        title=SWEDISH_LABELS["nav_hazard_rates"],
        subtitle=(
            "Hur stor är risken att en relation avslutas vid en viss tidpunkt, givet att den har pågått dit? "
            "Riskfunktionen visar när avsluten koncentreras, vilket överlevnadskurvan bara visar indirekt."
        ),
        provenance=("simulated", "model"),
        meta_chips=("Nelson-Aalen", "Kärnutjämning", "95 % KI"),
    )

    try:
        _ = _load_data()
    except (FileNotFoundError, ValueError):
        render_error_card(SWEDISH_LABELS["error_load_failed"])
        render_page_footer([SWEDISH_LABELS["data_source"]])
        st.stop()

    domain_options = list(DOMAIN_CONFIG.keys())
    domain_labels = [DOMAIN_CONFIG[d]["label"] for d in domain_options]
    c1, c2, c3 = render_filter_bar([2, 2, 1.4])
    with c1:
        selected_labels = st.multiselect(SWEDISH_LABELS["select_domains"], domain_labels, default=domain_labels, key="hz_domains")
    with c2:
        bandwidth = st.slider(
            "Utjämningsbandbredd (månader)", 1.0, 20.0, 5.0, step=0.5, key="hz_bw",
            help="Kärnans halva bredd i månader. Liten bandbredd: detaljrik men brusig kurva. Stor bandbredd: jämn kurva som kan sudda ut toppar.",
        )
    with c3:
        show_baseline = st.toggle("Simulatorns baslinje", value=False, key="hz_baseline",
                                  help="Visar simulatorns inprogrammerade baslinjerisk för äktenskap som referens.")
    selected = [d for d, lbl in zip(domain_options, domain_labels) if lbl in selected_labels]
    if not selected:
        render_empty_state(SWEDISH_LABELS["empty_no_domain_title"], SWEDISH_LABELS["empty_no_domain_guidance"])
        render_page_footer([SWEDISH_LABELS["data_source"]])
        st.stop()

    render_notice(
        "info",
        "h(t) är risken per månad att avslutas just vid tiden t bland relationer som fortfarande pågår. "
        "Ett värde på 0,5 % betyder att ungefär 5 av 1 000 pågående relationer avslutas den månaden.",
        title="Så läser du riskfunktionen",
    )

    x_max = 216.0
    tab_h, tab_c = st.tabs(["Momentan risk h(t)", "Kumulativ risk H(t)"])
    with tab_h:
        render_chart(
            _hazard_figure(selected, bandwidth, theme, show_baseline, x_max),
            title="Utjämnad riskfunktion med 95 % konfidensband",
            subtitle=f"Epanechnikov-kärna med bandbredd {fmt_num(bandwidth, 1)} månader.",
            note=(
                "Kurvan visas till 216 månader eftersom utjämningen blir opålitlig nära uppföljningens slut, där få relationer återstår. "
                + ("Simulatorns baslinje gäller äktenskap med alla kovariater på referensnivån; den skattade kurvan omfattar även samboskap "
                   "och kovariateffekter, så nivåerna ska inte sammanfalla." if show_baseline else "")
            ),
            source="simulerad individdata, egna beräkningar",
            filename="riskfunktion",
            key=f"hz_h_{theme}_{bandwidth}_{show_baseline}",
        )
        rows, export = [], []
        times = (6, 12, 36, 60, 120)
        for d in selected:
            sm = _smoothed(d, bandwidth)
            row = {"Domän": DOMAIN_CONFIG[d]["label"]}
            for t in times:
                r = sm.iloc[(sm["time"] - t).abs().argmin()]
                row[f"{t} mån"] = f"{fmt_pct(r['hazard'], 2)} {fmt_interval(r['lower'], r['upper'], kind='pct', decimals=2)}"
                export.append({"domain": d, "time": t, "hazard": r["hazard"], "ci_lower": r["lower"], "ci_upper": r["upper"]})
            rows.append(row)
        render_table(pd.DataFrame(rows), numeric_cols=[f"{t} mån" for t in times], download_df=pd.DataFrame(export),
                     note="Risk per månad med 95 % KI inom hakparentes.",
                     caption=f"Utjämnad risk vid utvalda tidpunkter (bandbredd {fmt_num(bandwidth, 1)} mån)",
                     download_name="riskfunktion_tidpunkter.csv")

    with tab_c:
        render_chart(
            _cumulative_figure(selected, theme, x_max),
            title="Kumulativ risk (Nelson-Aalen) med 95 % konfidensband",
            subtitle="H(t) summerar riskerna fram till t. Lutningen är riskfunktionen; en brantare kurva betyder högre risk.",
            note="H(t) kräver ingen utjämning. Sambandet med överlevnadskurvan är ungefär S(t) = exp(-H(t)).",
            source="simulerad individdata, egna beräkningar",
            filename="kumulativ_risk",
            key=f"hz_c_{theme}",
        )

    with st.expander("Känslighet för bandbredd"):
        sens_d = st.selectbox("Domän", selected, format_func=lambda d: DOMAIN_CONFIG[d]["label"], key="hz_sens_domain")
        bws = [2.0, 5.0, 10.0, 20.0]
        cols = [get_color(t, theme) for t in ("series_extra_3", "romantic", "series_extra_2", "series_extra_1")]
        dashes = ["dot", "solid", "dash", "dashdot"]
        series = []
        for bw, c, dsh in zip(bws, cols, dashes):
            sm = _smoothed(sens_d, bw)
            sm = sm[sm["time"] <= x_max]
            series.append(CurveSeries(f"{fmt_num(bw, 0)} mån", sm["time"].values, sm["hazard"].values, c, dash=dsh,
                                      hover_fmt=".2%", hover_unit="per månad"))
        fig = curve_figure(series, theme, height=360, x_title="Tid sedan start (månader)", y_title="Risk per månad, h(t)",
                           y_percent=False, x_range=[0, x_max])
        fig.update_yaxes(tickformat=".1%", rangemode="tozero")
        render_chart(fig, filename="riskfunktion_bandbredd", key=f"hz_sens_{theme}_{sens_d}",
                     note="Former som finns kvar vid alla bandbredder är robusta. Toppar som bara syns vid liten bandbredd kan vara brus.")

    render_methodology_panel(
        "Metod och tolkning",
        """
**Nelson-Aalen** skattar den kumulativa risken H(t) som summan av andelen avslut vid varje händelsetid
bland dem som fortfarande är i risk. Konfidensbandet bygger på estimatorns variansskattning.

**Riskfunktionen** h(t) är derivatan av H(t). Den skattas genom kärnutjämning av Nelson-Aalen-ökningarna
med en Epanechnikov-kärna (lifelines). Bandbredden är kärnans halva bredd i månader och styr avvägningen
mellan brus och utsläckning av lokala toppar. Det finns ingen universellt rätt bandbredd; jämför flera.

**Villkorad tolkning.** h(t) gäller bara relationer som har pågått till t. En sjunkande riskfunktion
betyder att de relationer som finns kvar blir stabilare, vilket också kan bero på selektion: de mest
sårbara relationerna har redan avslutats.

**Randproblem.** Nära uppföljningens slut är riskmängden liten och utjämningen asymmetrisk, därför visas
kurvorna till 216 månader. Data är simulerade.
""",
    )

    render_page_footer(
        [SWEDISH_LABELS["data_source"]],
        period=SIMULATED_PERIOD_NOTE,
        observations="10 000 per domän",
        model=MODEL_LABELS["na"],
    )
