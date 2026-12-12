"""Översikt: executive overview of the three simulated relationship domains.

Domain figures are reported separately. A cross-domain average of medians or
event proportions has no population meaning and is intentionally not shown.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import pandas as pd
import streamlit as st

from config.constants import SWEDISH_LABELS
from config.ui_constants import DOMAIN_CONFIG, DOMAIN_META, MODEL_LABELS, SIMULATED_PERIOD_NOTE
from dashboard.components.charts import DOMAIN_DASH, DOMAIN_LINE_KEY, DOMAIN_SYMBOL, KMSeries, domain_color, km_figure
from dashboard.components.formatting import fmt_int, fmt_interval, fmt_months, fmt_num, fmt_pct
from dashboard.components.layout import (
    StatItem,
    render_chart,
    render_error_card,
    render_nav_card,
    render_notice,
    render_page_footer,
    render_page_header,
    render_section_heading,
    render_stat_summary_card,
    render_table,
)
from dashboard.components.security import safe_error
from dashboard.components.theme import current_theme
from models.derived_metrics import km_at_times, km_summary, risk_table_times
from models.survival_models import _prepare_domain_df, fit_kaplan_meier
from scripts.loader import load_all_domains

DOMAINS = ["romantisk", "arbetsplats", "vanskap"]

def _pages() -> dict:
    """Page handles for navigation cards (created per run, not at import)."""
    return {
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
    for domain in DOMAINS:
        T, E, _cox_df = _prepare_domain_df(df_all, domain)
        kmf = fit_kaplan_meier(T, E, label=domain)
        n = int(len(T))
        events = int(np.asarray(E).sum())
        median = float(kmf.median_survival_time_) if kmf.median_survival_time_ is not None else np.nan
        results[domain] = {
            "kmf": kmf,
            "T": np.asarray(T),
            "E": np.asarray(E),
            "n": n,
            "events": events,
            "event_rate": (events / n) if n > 0 else np.nan,
            "median": median,
        }
    return results


def _interpretation(stats: dict) -> str:
    rows = []
    for d in DOMAINS:
        s = km_summary(stats[d]["kmf"], stats[d]["T"], stats[d]["E"])
        rows.append((d, s["median"], s["median_ci_lower"], s["median_ci_upper"]))
    est = [r for r in rows if np.isfinite(r[1])]
    if not est:
        return ""
    est.sort(key=lambda r: r[1])
    parts = [
        f"{DOMAIN_CONFIG[d]['label'].lower()} {fmt_months(m)} {fmt_interval(lo, hi, kind='num', decimals=0)}"
        for d, m, lo, hi in est
    ]
    shortest, longest = est[0], est[-1]
    return (
        "Medianen är den tid då hälften av relationerna i en domän har avslutats. I de simulerade kohorterna "
        f"är den kortast för {DOMAIN_CONFIG[shortest[0]]['label'].lower()} och längst för "
        f"{DOMAIN_CONFIG[longest[0]]['label'].lower()} ({', '.join(parts)}; 95 % konfidensintervall inom hakparentes). "
        "Domänerna beskriver olika slags avslut, så kurvorna jämför tidsmönster och inte en gemensam risk. "
        "Skillnaderna speglar simuleringens antaganden och ska inte läsas som fakta om svenska relationer."
    )


def render() -> None:
    theme = current_theme()

    render_page_header(
        eyebrow="Utforska · Översikt",
        title=SWEDISH_LABELS["overview_title"],
        subtitle=(
            "Hur länge varar romantiska relationer, anställningar och vänskaper? Sidan sammanfattar tre "
            "simulerade kohorter med överlevnadsanalys. Varje domän redovisas för sig, eftersom händelserna "
            "som avslutar en relation skiljer sig åt mellan domänerna."
        ),
        provenance=("simulated", "model"),
        meta_chips=("n = 30 000", "3 domäner", "95 % KI"),
    )

    try:
        stats = _fit_km_all_domains()
    except Exception as e:
        safe_error(SWEDISH_LABELS["error_load_failed"], e, context="overview.render")
        render_page_footer([SWEDISH_LABELS["data_source"]])
        st.stop()

    summaries = {d: km_summary(stats[d]["kmf"], stats[d]["T"], stats[d]["E"]) for d in DOMAINS}

    # --- Data coverage -----------------------------------------------------
    render_section_heading(
        "Datatäckning och källor",
        "Individdata är simulerade. Endast romantiska relationer har en direkt kalibreringskälla i SCB:s statistik.",
        eyebrow="Underlag",
    )
    cov_rows = []
    subtypes = {
        "romantisk": "Äktenskap (7 000), samboskap (3 000)",
        "arbetsplats": "Anställning, offentlig och privat sektor",
        "vanskap": "Vänskap",
    }
    for d in DOMAINS:
        s = summaries[d]
        cov_rows.append(
            {
                "Domän": DOMAIN_CONFIG[d]["label"],
                "Relationstyper": subtypes[d],
                "Observationer": fmt_int(s["n"]),
                "Längsta uppföljning": fmt_months(s["max_follow_up"]),
                "Kalibrering": DOMAIN_META[d]["calibration"],
            }
        )
    render_table(
        pd.DataFrame(cov_rows),
        numeric_cols=["Observationer", "Längsta uppföljning"],
        swatches={DOMAIN_CONFIG[d]["label"]: domain_color(d, theme) for d in DOMAINS},
        swatch_col="Domän",
        caption=f"Simulerad individdata. {SIMULATED_PERIOD_NOTE}. Relationer som pågår vid uppföljningens slut är censurerade.",
    )

    # --- Domain summaries --------------------------------------------------
    render_section_heading(
        "Nyckeltal per domän",
        "Median och andel kvar efter fem år skattas med Kaplan-Meier, som tar hänsyn till censurering.",
        eyebrow="Sammanfattning",
    )
    cols = st.columns(3, gap="medium")
    for col, d in zip(cols, DOMAINS):
        s = summaries[d]
        at5 = km_at_times(stats[d]["kmf"], [60]).iloc[0]
        with col:
            render_stat_summary_card(
                title=DOMAIN_CONFIG[d]["label"],
                subtitle=DOMAIN_META[d]["desc"],
                hero_label="Medianöverlevnad",
                hero_value=fmt_num(s["median"], 0) if np.isfinite(s["median"]) else "ej skattbar",
                hero_unit="mån" if np.isfinite(s["median"]) else "",
                hero_ci=f"95 % KI {fmt_interval(s['median_ci_lower'], s['median_ci_upper'], kind='num', decimals=0)}",
                items=[
                    StatItem("Observationer", fmt_int(s["n"])),
                    StatItem("Avslutade (händelser)", f"{fmt_int(s['events'])} ({fmt_pct(s['event_proportion'], 1)})"),
                    StatItem("Censurerade", fmt_int(s["censored"])),
                    StatItem("Kvar efter 5 år", fmt_pct(at5["survival"])),
                    StatItem("95 % KI, 5 år", fmt_interval(at5["ci_lower"], at5["ci_upper"], kind="pct", decimals=0)),
                    StatItem("Längsta uppföljning", fmt_months(s["max_follow_up"])),
                ],
                series_color=domain_color(d, theme),
                line_key_class=DOMAIN_LINE_KEY[d],
            )
    st.caption(
        "Andelen avslutade är andelen observationer med en registrerad händelse. Den är inte en sannolikhet, "
        "eftersom censurerade relationer kan avslutas senare."
    )

    # --- Main KM figure ----------------------------------------------------
    render_section_heading(
        "Överlevnadskurvor per domän",
        "Andel relationer som fortfarande pågår, efter tid sedan start.",
        eyebrow="Kaplan-Meier",
    )
    x_max = 240.0
    series = [
        KMSeries(
            label=DOMAIN_CONFIG[d]["label"], kmf=stats[d]["kmf"], T=stats[d]["T"], E=stats[d]["E"],
            color=domain_color(d, theme), dash=DOMAIN_DASH[d], symbol=DOMAIN_SYMBOL[d],
        )
        for d in DOMAINS
    ]
    fig = km_figure(series, theme, x_max=x_max, risk_times=risk_table_times(x_max), height=580)
    render_chart(
        fig,
        title="Kaplan-Meier-skattning med 95 % konfidensband",
        subtitle="Streckad horisontell linje vid 50 %. Prickade lodlinjer markerar medianen. Små streck på kurvorna markerar censurering.",
        note=(
            "Tabellen under diagrammet visar antal relationer som fortfarande följs vid varje tidpunkt. "
            "Arbetsplatsdomänen följs upp till 360 månader; hela förloppet visas under Överlevnadskurvor."
        ),
        source="simulerad individdata, egna beräkningar",
        filename="oversikt_kaplan_meier",
        key=f"ov_km_{theme}",
    )
    interp = _interpretation(stats)
    if interp:
        st.markdown(f'<p class="sa-interpretation">{interp}</p>', unsafe_allow_html=True)

    # --- Navigation cards --------------------------------------------------
    render_section_heading("Fortsätt analysen", eyebrow="Nästa steg")
    _PAGES = _pages()
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        render_nav_card(
            "Interaktiv beräkning", "Min Relation",
            "Villkorad sannolikhet att en relation varar, givet hur länge den redan pågått, med scenariojämförelse.",
            _PAGES["min_relation"], "Öppna Min Relation",
        )
    with c2:
        render_nav_card(
            "Jämförelse", "Undergrupper",
            "Överlevnad per undergrupp med effektstorlek, konfidensintervall och log-rank-test.",
            _PAGES["subgroup"], "Öppna Undergruppsjämförelse",
        )
    with c3:
        render_nav_card(
            "Orsaker till avslut", "Konkurrerande risker",
            "Sannolikheten för varje typ av avslut över tid, skattad med Aalen-Johansen.",
            _PAGES["competing_risks"], "Öppna Konkurrerande risker",
        )

    # --- Limitations -------------------------------------------------------
    render_section_heading("Metodologiska begränsningar", eyebrow="Läs innan du tolkar")
    st.markdown(
        """
- **Simulerad individdata.** Varje individ är genererad av en modell. Resultaten visar hur metoderna fungerar, inte hur svenska relationer faktiskt utvecklas.
- **Kalibrering på aggregatnivå.** Romantiska relationer är kalibrerade mot SCB:s aggregat för giftermål och skilsmässor. Arbetsplats bygger på antaganden och vänskap saknar kalibreringskälla.
- **Modellen följer sina egna antaganden.** Data uppfyller per konstruktion modellernas antaganden, vilket ger smalare intervall och bättre träffsäkerhet än verklig data skulle ge.
- **Fasta bakgrundsvariabler.** Kovariater mäts vid start och förändras inte över tid.
"""
    )

    with st.expander(SWEDISH_LABELS["about_project"], expanded=False):
        st.markdown(
            "Projektet demonstrerar tillämpad överlevnadsanalys från simulering till gränssnitt: Kaplan-Meier, "
            "Cox-regression, konkurrerande risker, villkorad överlevnad och validering mot kända parametrar. "
            "Metoden beskrivs i detalj i METHODOLOGY.md i projektets kodförråd."
        )

    render_page_footer(
        [SWEDISH_LABELS["data_source"]],
        period=SIMULATED_PERIOD_NOTE,
        observations="30 000 (10 000 per domän)",
        model=MODEL_LABELS["km"],
    )
