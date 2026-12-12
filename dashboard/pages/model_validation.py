"""Modellvalidering: what can and cannot be validated with simulated data.

A. Recovery of known simulation parameters (true versus estimated log HR).
B. Internal diagnostics: apparent calibration, discrimination, PH tests.
C. Stability across simulation seeds.
D. External validation against real individual-level data: not possible here.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from config.constants import SWEDISH_LABELS
from config.ui_constants import COVARIATE_LABELS, DOMAIN_CONFIG, MODEL_LABELS, SIMULATED_PERIOD_NOTE
from dashboard.components.charts import DOMAIN_SYMBOL, apply_chart_theme, domain_color
from dashboard.components.formatting import fmt_int, fmt_interval, fmt_num, fmt_p, fmt_pct
from dashboard.components.layout import (
    render_chart,
    render_empty_state,
    render_filter_bar,
    render_kpi_card,
    render_methodology_panel,
    render_notice,
    render_page_footer,
    render_page_header,
    render_section_heading,
    render_table,
    status_badge_html,
)
from dashboard.components.security import safe_error, safe_warning
from dashboard.components.theme import current_theme, get_color, hex_to_rgba
from models.derived_metrics import calibration_by_risk_group
from models.survival_models import fit_all_domains, validate_against_truth
from scripts.loader import load_all_domains

DOMAINS = ["romantisk", "arbetsplats", "vanskap"]
DOMAIN_LABELS = {d: DOMAIN_CONFIG[d]["label"] for d in DOMAINS}
DOMAIN_TOKENS = {"romantisk": "romantic", "arbetsplats": "workplace", "vanskap": "friendship"}


@st.cache_resource(show_spinner="Anpassar modeller för alla domäner...")
def _fit_all():
    df_all = load_all_domains()
    return fit_all_domains(df_all)


@st.cache_data(show_spinner="Laddar sensitivitetsdata...")
def _load_sensitivity() -> pd.DataFrame:
    p = Path(__file__).resolve().parents[2] / "data" / "simulated" / "sensitivity_summary.csv"
    return pd.read_csv(p)


@st.cache_data(show_spinner="Beräknar kalibrering...")
def _calibration(domain: str, horizon: int) -> pd.DataFrame:
    res = _fit_all()[domain]
    cox = res["cox"]
    return calibration_by_risk_group(cox, res["cox_df"], list(cox.params_.index), float(horizon), n_groups=10)


def _evidence_card(title: str, status_html: str, body: str) -> str:
    return (
        f'<div class="sa-card"><div class="sa-card-head"><h3>{title}</h3>{status_html}</div><p>{body}</p></div>'
    )


def _recovery_scatter(vdf: pd.DataFrame, theme: str) -> go.Figure:
    fig = go.Figure()
    allv = np.concatenate([vdf["true_log_hr"].values, vdf["estimated_ci_lower"].values, vdf["estimated_ci_upper"].values])
    allv = allv[np.isfinite(allv)]
    lo, hi = float(allv.min()), float(allv.max())
    pad = 0.08 * max(hi - lo, 1e-6)
    lo, hi = lo - pad, hi + pad
    fig.add_trace(go.Scatter(x=[lo, hi], y=[lo, hi], mode="lines", name="Perfekt återfinning",
                             line={"color": get_color("text_tertiary", theme), "dash": "dash", "width": 1}, hoverinfo="skip"))
    for d in DOMAINS:
        sub = vdf[vdf["domain"] == d]
        if len(sub) == 0:
            continue
        c = domain_color(d, theme)
        fig.add_trace(
            go.Scatter(
                x=sub["true_log_hr"], y=sub["estimated_log_hr"], mode="markers", name=DOMAIN_LABELS[d],
                marker={"size": 10, "color": c, "symbol": DOMAIN_SYMBOL[d], "line": {"width": 1, "color": get_color("bg_elevated", theme)}},
                error_y={"type": "data", "symmetric": False, "array": (sub["estimated_ci_upper"] - sub["estimated_log_hr"]).clip(lower=0).values,
                         "arrayminus": (sub["estimated_log_hr"] - sub["estimated_ci_lower"]).clip(lower=0).values,
                         "thickness": 1.2, "width": 0, "color": hex_to_rgba(c, 0.7)},
                customdata=np.stack([[COVARIATE_LABELS.get(c_, c_) for c_ in sub["covariate"]], sub["estimated_ci_lower"], sub["estimated_ci_upper"]], axis=1),
                hovertemplate="<b>%{customdata[0]}</b><br>Sant: %{x:.3f}<br>Skattat: %{y:.3f}<br>95 % KI [%{customdata[1]:.3f}; %{customdata[2]:.3f}]<extra></extra>",
            )
        )
    apply_chart_theme(fig, theme, height=440, x_title="Sant log(RK) i simuleringen", y_title="Skattat log(RK) med 95 % KI")
    fig.update_xaxes(range=[lo, hi])
    fig.update_yaxes(range=[lo, hi], scaleanchor="x", scaleratio=1)
    return fig


def _error_plot(vdf: pd.DataFrame, theme: str) -> go.Figure:
    d = vdf.copy()
    d["err"] = d["estimated_log_hr"] - d["true_log_hr"]
    d["elo"] = d["estimated_ci_lower"] - d["true_log_hr"]
    d["ehi"] = d["estimated_ci_upper"] - d["true_log_hr"]
    d["label"] = [f"{DOMAIN_LABELS[a]}: {COVARIATE_LABELS.get(b, b)}" for a, b in zip(d["domain"], d["covariate"])]
    fig = go.Figure()
    for dom in DOMAINS:
        sub = d[d["domain"] == dom]
        if len(sub) == 0:
            continue
        c = domain_color(dom, theme)
        fig.add_trace(
            go.Scatter(
                x=sub["err"], y=sub["label"], mode="markers", name=DOMAIN_LABELS[dom],
                marker={"size": 8, "color": c, "symbol": DOMAIN_SYMBOL[dom]},
                error_x={"type": "data", "symmetric": False, "array": (sub["ehi"] - sub["err"]).values,
                         "arrayminus": (sub["err"] - sub["elo"]).values, "thickness": 1.2, "width": 3, "color": c},
                hovertemplate="<b>%{y}</b><br>Skattat minus sant: %{x:.3f}<extra></extra>",
            )
        )
    fig.add_vline(x=0, line_dash="dash", line_color=get_color("text_tertiary", theme), line_width=1)
    apply_chart_theme(fig, theme, height=max(320, 26 * len(d) + 120), x_title="Skattat minus sant log(RK)",
                      margin={"l": 16, "r": 16, "t": 48, "b": 56})
    fig.update_yaxes(autorange="reversed", showgrid=False, ticks="")
    return fig


def _calibration_figure(cal: pd.DataFrame, theme: str, domain: str, horizon: int) -> go.Figure:
    c = domain_color(domain, theme)
    lo = float(min(cal["predicted"].min(), cal["observed_ci_lower"].min(), 1.0)) - 0.02
    lo = max(0.0, lo)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[lo, 1], y=[lo, 1], mode="lines", name="Perfekt kalibrering",
                             line={"color": get_color("text_tertiary", theme), "dash": "dash", "width": 1}, hoverinfo="skip"))
    fig.add_trace(
        go.Scatter(
            x=cal["predicted"], y=cal["observed"], mode="lines+markers", name="Riskgrupper (deciler)",
            line={"color": c, "width": 1.5}, marker={"size": 9, "color": c},
            error_y={"type": "data", "symmetric": False, "array": (cal["observed_ci_upper"] - cal["observed"]).values,
                     "arrayminus": (cal["observed"] - cal["observed_ci_lower"]).values, "thickness": 1.2, "width": 4, "color": c},
            customdata=np.stack([cal["group"], cal["n"]], axis=1),
            hovertemplate="Riskgrupp %{customdata[0]} (n = %{customdata[1]})<br>Predikterat: %{x:.1%}<br>Observerat (KM): %{y:.1%}<extra></extra>",
        )
    )
    apply_chart_theme(fig, theme, height=420, x_title=f"Predikterad överlevnad vid {horizon} mån (Cox)",
                      y_title=f"Observerad överlevnad vid {horizon} mån (Kaplan-Meier)")
    fig.update_xaxes(range=[lo, 1.0], tickformat=".0%")
    fig.update_yaxes(range=[lo, 1.0], tickformat=".0%")
    return fig


def _seed_figure(sens: pd.DataFrame, theme: str) -> go.Figure:
    fig = make_subplots(rows=2, cols=3, shared_xaxes=False, vertical_spacing=0.2, horizontal_spacing=0.08,
                        subplot_titles=[DOMAIN_LABELS[d] for d in DOMAINS] + ["", "", ""])
    for i, d in enumerate(DOMAINS, start=1):
        sub = sens[sens["domain"] == d].sort_values("seed")
        if len(sub) == 0:
            continue
        c = domain_color(d, theme)
        x = sub["seed"].astype(int).astype(str)
        for row, col_name, fmt in ((1, "median_duration", ".1f"), (2, "event_rate", ".1%")):
            vals = sub[col_name].astype(float)
            fig.add_trace(go.Scatter(x=x, y=vals, mode="markers", marker={"size": 9, "color": c, "symbol": DOMAIN_SYMBOL[d]},
                                     showlegend=False, hovertemplate=f"Frö %{{x}}<br>%{{y:{fmt}}}<extra></extra>"), row=row, col=i)
            m = float(vals.mean())
            fig.add_hline(y=m, line_dash="dot", line_color=hex_to_rgba(c, 0.6), row=row, col=i)
    apply_chart_theme(fig, theme, height=520, legend="none", margin={"l": 64, "r": 16, "t": 40, "b": 48})
    fig.update_yaxes(title_text="Median observerad tid (mån)", row=1, col=1)
    fig.update_yaxes(title_text="Andel med händelse", row=2, col=1)
    fig.update_yaxes(tickformat=".1%", row=2)
    fig.update_xaxes(type="category")
    fig.update_xaxes(title_text="Simuleringsfrö", row=2)
    for ann in fig.layout.annotations:
        ann.font = {"size": 13, "color": get_color("text_primary", theme)}
    return fig


def render() -> None:
    theme = current_theme()
    render_page_header(
        "Validering · Modellvalidering",
        SWEDISH_LABELS["nav_model_validation"],
        "Hur väl fungerar modellerna? Med simulerad data kan vi kontrollera om modellen återfinner de parametrar "
        "som simuleringen byggde in och hur den beter sig internt. Om den fungerar på verkliga relationer går inte att "
        "avgöra här.",
        provenance=("simulated", "model"),
        meta_chips=("Sanna parametrar: config/true_parameters.json", "95 % KI"),
    )

    try:
        domain_results = _fit_all()
        cox_models = {d: domain_results[d]["cox"] for d in domain_results}
        validation_df = validate_against_truth(cox_models)
    except Exception as e:
        safe_error(SWEDISH_LABELS["mv_error_fit"], e, context="model_validation.render")
        render_page_footer([SWEDISH_LABELS["data_source"]])
        st.stop()

    if validation_df is None or len(validation_df) == 0:
        render_empty_state(SWEDISH_LABELS["mv_empty_validation"], SWEDISH_LABELS["empty_select_filters"])
        render_page_footer([SWEDISH_LABELS["data_source"]])
        st.stop()

    # --- Evidence overview -------------------------------------------------
    e1, e2, e3 = st.columns(3, gap="medium")
    with e1:
        st.markdown(_evidence_card("Återfinning av parametrar", status_badge_html("Genomförd", "success"),
                                   "Jämför skattade log-riskkvoter med de värden simuleringen använde. Visar att skattningen fungerar när modellen är rätt specificerad."),
                    unsafe_allow_html=True)
    with e2:
        st.markdown(_evidence_card("Intern diagnostik", status_badge_html("Genomförd", "success"),
                                   "Kalibrering, diskriminering och test av proportionella risker på samma data som modellen anpassades till. Ger optimistiska värden."),
                    unsafe_allow_html=True)
    with e3:
        st.markdown(_evidence_card("Extern validering", status_badge_html("Inte möjlig", "warning"),
                                   "Kräver verklig individdata om svenska relationer, som inte används i projektet. Inget resultat på sidan ska läsas som extern validering."),
                    unsafe_allow_html=True)

    # --- A. Parameter recovery --------------------------------------------
    render_section_heading(
        "A. Återfinning av kända parametrar",
        "Varje punkt är en kovariat. Nära diagonalen betyder att modellen skattar det värde simuleringen byggde in.",
        eyebrow="Simuleringskontroll",
    )
    domain_filter = st.segmented_control(
        SWEDISH_LABELS["mv_radio_show_domain"], ["Alla"] + [DOMAIN_LABELS[d] for d in DOMAINS], default="Alla",
        key="mv_domain_filter",
    ) or "Alla"
    vdf = validation_df.copy()
    if domain_filter != "Alla":
        rev = {v: k for k, v in DOMAIN_LABELS.items()}
        vdf = vdf[vdf["domain"] == rev[domain_filter]].copy()
    for col in ["true_log_hr", "estimated_log_hr", "estimated_ci_lower", "estimated_ci_upper"]:
        vdf[col] = pd.to_numeric(vdf[col], errors="coerce")
    vdf = vdf.replace([np.inf, -np.inf], np.nan).dropna(subset=["true_log_hr", "estimated_log_hr"])
    if len(vdf) == 0:
        render_empty_state(SWEDISH_LABELS["mv_empty_domain"], SWEDISH_LABELS["empty_select_filters"])
    else:
        total = int(len(vdf))
        covered = int(vdf["truth_in_ci"].sum())
        k1, k2, k3 = st.columns(3, gap="medium")
        with k1:
            render_kpi_card("Sant värde inom 95 % KI", f"{covered} av {total}", footnote=f"Täckning {fmt_pct(covered / total)}. Förväntat omkring 95 % om skattningen är väntevärdesriktig.")
        with k2:
            render_kpi_card("Medelabsolutfel", fmt_num(vdf["abs_error"].mean(), 3), unit="log(RK)", footnote="Genomsnittligt avstånd mellan skattat och sant värde.")
        with k3:
            render_kpi_card("Största fel", fmt_num(vdf["abs_error"].max(), 3), unit="log(RK)",
                            footnote=COVARIATE_LABELS.get(vdf.loc[vdf["abs_error"].idxmax(), "covariate"], ""))
        ca, cb = st.columns([1, 1], gap="large")
        with ca:
            render_chart(_recovery_scatter(vdf, theme), title="Sant mot skattat",
                         note="Lodräta streck: 95 % KI för skattningen.", filename="validering_sant_mot_skattat",
                         key=f"mv_scatter_{theme}_{domain_filter}")
        with cb:
            render_chart(_error_plot(vdf, theme), title="Skattningsfel per kovariat",
                         note="Ett intervall som korsar nollinjen innehåller det sanna värdet.", filename="validering_fel",
                         key=f"mv_err_{theme}_{domain_filter}")
        tbl = pd.DataFrame(
            {
                "Domän": [DOMAIN_LABELS[d] for d in vdf["domain"]],
                "Kovariat": [COVARIATE_LABELS.get(c, c) for c in vdf["covariate"]],
                "Sant log(RK)": [fmt_num(v, 3) for v in vdf["true_log_hr"]],
                "Skattat log(RK)": [fmt_num(v, 3) for v in vdf["estimated_log_hr"]],
                "95 % KI": [fmt_interval(a, b, decimals=3) for a, b in zip(vdf["estimated_ci_lower"], vdf["estimated_ci_upper"])],
                "Absolut fel": [fmt_num(v, 3) for v in vdf["abs_error"]],
                "Inom KI": [status_badge_html("Ja", "success") if b else status_badge_html("Nej", "danger") for b in vdf["truth_in_ci"]],
            }
        )
        with st.expander("Tabell över alla parametrar"):
            render_table(tbl, numeric_cols=["Sant log(RK)", "Skattat log(RK)", "95 % KI", "Absolut fel"], html_cols=["Inom KI"],
                         download_name="modellvalidering.csv", download_df=vdf)

    # --- B. Internal diagnostics ------------------------------------------
    render_section_heading(
        "B. Intern diagnostik",
        "Utvärdering på samma simulerade data som modellen anpassades till. Värdena är därför optimistiska.",
        eyebrow="Kalibrering och diskriminering",
    )
    tab_cal, tab_c, tab_ph = st.tabs(["Kalibrering", "Diskriminering (C-index)", "Proportionella risker"])
    with tab_cal:
        f1, f2 = render_filter_bar([1, 1])
        with f1:
            cal_domain = st.selectbox("Domän", DOMAINS, format_func=lambda d: DOMAIN_LABELS[d], key="mv_cal_domain")
        with f2:
            cal_h = st.selectbox("Tidshorisont", [12, 36, 60, 120], index=2,
                                 format_func=lambda h: {12: "1 år", 36: "3 år", 60: "5 år", 120: "10 år"}[h], key="mv_cal_h")
        try:
            cal = _calibration(cal_domain, cal_h)
            render_chart(
                _calibration_figure(cal, theme, cal_domain, cal_h),
                title="Predikterad mot observerad överlevnad per riskdecil",
                subtitle="Relationerna delas i tio lika stora grupper efter modellens predikterade överlevnad.",
                note="Punkter på diagonalen betyder att modellens sannolikheter stämmer med Kaplan-Meier i gruppen. Lodräta streck: 95 % KI.",
                source="simulerad individdata, apparent (intern) kalibrering",
                filename="kalibrering", key=f"mv_cal_{theme}_{cal_domain}_{cal_h}",
            )
            cal_tbl = pd.DataFrame(
                {
                    "Riskgrupp": cal["group"].astype(str),
                    "N": [fmt_int(v) for v in cal["n"]],
                    "Predikterad": [fmt_pct(v, 1) for v in cal["predicted"]],
                    "Observerad": [fmt_pct(v, 1) for v in cal["observed"]],
                    "95 % KI": [fmt_interval(a, b, kind="pct", decimals=1) for a, b in zip(cal["observed_ci_lower"], cal["observed_ci_upper"])],
                    "Skillnad": [f"{fmt_num((o - p) * 100, 1)} p.e." for o, p in zip(cal["observed"], cal["predicted"])],
                }
            )
            with st.expander("Kalibreringstabell"):
                render_table(cal_tbl, numeric_cols=["N", "Predikterad", "Observerad", "95 % KI", "Skillnad"],
                             download_name=f"kalibrering_{cal_domain}_{cal_h}.csv", download_df=cal)
        except Exception as e:
            safe_warning("Kalibreringen kunde inte beräknas för valt urval.", e, context="model_validation.calibration")
    with tab_c:
        rows = []
        for d in DOMAINS:
            cox = domain_results[d]["cox"]
            rows.append({"Domän": DOMAIN_LABELS[d], "C-index": fmt_num(cox.concordance_index_, 3),
                         "Observationer": fmt_int(cox._n_examples), "Händelser": fmt_int(cox.event_observed.sum()),
                         "Kovariater": str(len(cox.params_))})
        render_table(pd.DataFrame(rows), numeric_cols=["C-index", "Observationer", "Händelser", "Kovariater"],
                     caption="Harrells konkordansindex (apparent)",
                     note="C-index är andelen jämförbara par där modellen rangordnar risken rätt. 0,5 motsvarar slump och 1 perfekt rangordning. "
                          "Romantisk modell innehåller även kontrollvariabeln äktenskap eller samboskap.")
    with tab_ph:
        rows = []
        for d in DOMAINS:
            ph = domain_results[d]["ph"]["ph_test_results"]
            for _, r in ph.iterrows():
                rows.append({"Domän": DOMAIN_LABELS[d], "Kovariat": COVARIATE_LABELS.get(r["covariate"], r["covariate"]),
                             "p-värde": fmt_p(r["p_value"]),
                             "Bedömning": status_badge_html("Avvikelse (p < 0,05)", "warning") if r["violated"] else status_badge_html("Ingen tydlig avvikelse", "neutral")})
        render_table(pd.DataFrame(rows), numeric_cols=["p-värde"], html_cols=["Bedömning"],
                     caption="Schoenfeld-baserat test (rangtransformerad tid)",
                     note="Med 10 000 observationer blir små avvikelser signifikanta. En avvikelse betyder att riskkvoten varierar över tid.")

    # --- C. Seeds -----------------------------------------------------------
    render_section_heading(
        "C. Stabilitet över simuleringsfrön",
        "Simuleringen kördes med fem slumpfrön. Små skillnader mellan frön betyder att resultaten inte hänger på ett enskilt utfall av slumpen.",
        eyebrow="Sensitivitetsanalys",
    )
    try:
        sens = _load_sensitivity()
    except Exception as e:
        safe_warning("Sensitivitetsfil saknas eller kunde inte läsas.", e, context="model_validation.load_sensitivity")
        sens = None
    if sens is not None and {"seed", "domain", "median_duration", "event_rate"}.issubset(sens.columns):
        sens = sens.copy()
        for c in ("seed", "median_duration", "event_rate"):
            sens[c] = pd.to_numeric(sens[c], errors="coerce")
        sens = sens.dropna(subset=["seed", "domain", "median_duration"])
        render_chart(
            _seed_figure(sens, theme), title="Utfall per simuleringsfrö",
            note="Median observerad tid är medianen av registrerad tid inklusive censurerade relationer, inte Kaplan-Meier-medianen. "
                 "Prickad linje: medelvärde över frön. C-index per frö sparas inte av simuleringen och kan därför inte visas.",
            source="data/simulated/sensitivity_summary.csv", filename="sensitivitet_fron", key=f"mv_seed_{theme}",
        )
        srows = []
        for d in DOMAINS:
            sub = sens[sens["domain"] == d]
            m = sub["median_duration"]
            srows.append({"Domän": DOMAIN_LABELS[d], "Frön": str(len(sub)),
                          "Median observerad tid": f"lägst {fmt_num(m.min(), 1)}, högst {fmt_num(m.max(), 1)} mån",
                          "Relativ spridning": fmt_pct((m.max() - m.min()) / m.mean(), 1),
                          "Andel med händelse": f"lägst {fmt_pct(sub['event_rate'].min(), 1)}, högst {fmt_pct(sub['event_rate'].max(), 1)}"})
        render_table(pd.DataFrame(srows), numeric_cols=["Frön", "Relativ spridning"], caption="Spridning mellan frön (lägsta och högsta värde)")
    else:
        render_empty_state("Sensitivitetsdata saknas", "Kör python scripts/simulate_swedish.py för att skapa sensitivity_summary.csv.")

    # --- D. External -------------------------------------------------------
    render_section_heading("D. Extern validering", eyebrow="Inte genomförd")
    render_notice(
        "warning",
        "Simulerade data uppfyller modellernas antaganden per konstruktion. Verklig individdata skulle sannolikt ge bredare "
        "konfidensintervall, sämre kalibrering och lägre C-index. Jämförelserna mot SCB:s aggregat på sidan SCB Aggregatdata "
        "visar att simuleringens nivåer är rimliga, men de är inte en validering av individuella prediktioner.",
        title="Varför extern validering saknas",
    )

    render_methodology_panel(
        "Metod och tolkning",
        """
**Återfinning.** Sanna log-riskkvoter lagras i config/true_parameters.json och hålls åtskilda från
skattningen. Täckningen är andelen parametrar där det sanna värdet ligger inom skattningens 95 % intervall;
med få parametrar varierar den slumpmässigt kring 95 %.

**Kalibrering** jämför modellens predikterade överlevnad vid en horisont med Kaplan-Meier i tio
riskgrupper. Eftersom samma data används för anpassning och utvärdering är detta apparent kalibrering.

**C-index** (Harrell) mäter rangordning, inte kalibrering. En modell kan rangordna bra men ge fel nivåer.

**Frön.** Sensitivitetsfilen innehåller median observerad tid och andel med händelse per frö. De beskriver
datans stabilitet, inte modellens prestanda.
""",
    )

    render_page_footer(
        [SWEDISH_LABELS["data_source"], "Sanna parametrar: config/true_parameters.json"],
        period=SIMULATED_PERIOD_NOTE,
        observations="10 000 per domän, 5 simuleringsfrön",
        model=MODEL_LABELS["cox"],
    )
