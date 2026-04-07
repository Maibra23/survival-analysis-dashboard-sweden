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

from config.ui_constants import DOMAIN_CONFIG
from dashboard.components.layout import render_alert_card, render_empty_state, render_plotly_chart_box
from dashboard.components.theme import get_color, get_plotly_template, hex_to_rgba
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

    st.markdown("## Överlevnadskurvor")
    st.caption("Kaplan–Meier med konfidensband, median och valfri tidszoom.")

    try:
        _ = _load_data()
    except (FileNotFoundError, ValueError):
        render_alert_card(
            "danger",
            "Data saknas",
            "Simulerad data saknas. Kör först: python scripts/simulate_swedish.py",
        )
        st.stop()

    # Domain selector
    domain_options = list(DOMAIN_CONFIG.keys())
    domain_labels = [DOMAIN_CONFIG[d]["label"] for d in domain_options]
    selected_labels = st.multiselect(
        "Välj domäner",
        domain_labels,
        default=domain_labels,
        key="sv_domains",
    )
    selected_domains = [
        d for d, lbl in zip(domain_options, domain_labels) if lbl in selected_labels
    ]

    if not selected_domains:
        render_empty_state(
            "Ingen domän vald",
            "Välj minst en domän i listan ovan för att visa kurvor.",
        )
        st.stop()

    # Time horizon slider
    time_max = st.slider(
        "Tidshorisont (månader)",
        min_value=12,
        max_value=360,
        value=240,
        step=12,
        help="Dra för att zooma in på en kortare tidsperiod",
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
    template = get_plotly_template(theme)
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
                text=f"Median: {median:.0f} mån",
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
        **template,
        title="Överlevnadskurvor (Kaplan–Meier)",
        xaxis_title="Tid (månader)",
        yaxis_title="Överlevnadssannolikhet",
        yaxis_range=[0, 1.05],
        height=480,
        margin={"l": 50, "r": 20, "t": 50, "b": 50},
        legend={"x": 0.7, "y": 0.95},
    )
    fig.update_xaxes(range=[0, time_max])

    render_plotly_chart_box(
        fig,
        caption="Skuggade band = osäkerhetsmarginal. Streck vid median där tillämpligt.",
        filename="overlevnadskurva",
        theme=theme,
    )

    # --- Visual 2: Summary table with N and D ---
    st.subheader("Sammanfattning")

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
            "Domän": cfg["label"],
            "N": f"{n:,}",
            "Händelser (D)": f"{d:,}",
            "Median (mån)": f"{median:.0f}" if np.isfinite(median) else "—",
            "1 år (%)": f"{sf_12:.0%}" if not np.isnan(sf_12) else "—",
            "5 år (%)": f"{sf_60:.0%}" if not np.isnan(sf_60) else "—",
            "Händelserat (%)": f"{event_rate:.0%}",
        })

    df_sum = pd.DataFrame(table_rows)
    st.dataframe(df_sum, use_container_width=True, hide_index=True)

    # CSV download
    csv_data = pd.DataFrame(table_rows).to_csv(index=False).encode("utf-8")
    st.download_button(
        "Ladda ner som CSV",
        csv_data,
        file_name="overlevnadskurvor_sammanfattning.csv",
        mime="text/csv",
    )

    # --- PH diagnostics ---
    with st.expander("Diagnostik"):
        st.markdown("""
**Vad är PH-diagnostik (Proportional Hazards)?**

Cox-modellen antar att effekten av varje riskfaktor är konstant över tid.
Till exempel: om "har barn" minskar skilsmässorisken med 20%, antar modellen
att denna minskning gäller lika mycket efter 1 år som efter 10 år.

**Så tolkar du tabellen:**
- **p-värde < 0.05** = Antagandet kan vara brutet (varning visas)
- **p-värde ≥ 0.05** = Antagandet verkar hålla

**Vad betyder det om antagandet är brutet?**
Det betyder att faktorns effekt förändras över tid. Till exempel kanske
barn har störst skyddande effekt under de första åren, men mindre effekt senare.

**Exempel:**
Om "Ålder vid giftermål" visar p-värde 0.02 och "Brutet? Ja", betyder det att
åldereffekten varierar över äktenskapets längd — kanske har ålder större betydelse
tidigt i äktenskapet än senare.
        """)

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
                    "PH-antagande",
                    f"Proportional hazards-antagandet är brutet för {', '.join(violated_covs)}.",
                )
            else:
                render_alert_card(
                    "success",
                    "PH-antagande",
                    "PH-antagandet uppfyllt för alla kovariater.",
                )

            ph_view = ph["ph_test_results"][["covariate", "p_value", "violated"]].rename(
                columns={
                    "covariate": "Kovariat",
                    "p_value": "p-värde",
                    "violated": "Brutet?",
                }
            )
            st.dataframe(ph_view, use_container_width=True, hide_index=True)

    # --- Visual 3: Explanation expander ---
    with st.expander("Vad visar detta?"):
        st.markdown(
            """**Överlevnadskurvan** visar hur stor andel av relationerna som fortfarande
pågår vid varje tidpunkt.

- **När kurvan sjunker snabbt:** Många relationer avslutas under den perioden.
- **När kurvan planar ut:** Relationerna som finns kvar blir mer stabila.
- **Det skuggade området:** Visar osäkerhetsmarginalen i beräkningen. Tänk på det som
  "vi är ganska säkra på att det verkliga värdet ligger någonstans inom detta område."
- **Bredare band = större osäkerhet:** Ju bredare bandet är, desto mindre säkra är vi
  på den exakta sannolikheten.

---

**Praktiska tolkningsexempel:**

| Observation | Tolkning |
|-------------|----------|
| Kurvan vid 0.85 efter 24 mån | 85% av relationerna pågår efter 2 år |
| Brant fall 0-12 månader | Kritisk period — många relationer avslutas tidigt |
| Median = 72 månader | Hälften av relationerna varar minst 6 år |
| Platt kurva efter 120 mån | Relationer som varat 10 år är mycket stabila |

**Jämförelse mellan domäner:**
- *Romantiska relationer* har ofta högre överlevnad långsiktigt (färre avslutas)
- *Arbetsplatsrelationer* visar ofta brant fall tidigt (provanställning, korttidskontrakt)
- *Vänskapsrelationer* varierar kraftigt beroende på definition och mätmetod

**Exempel på användning:**
> "Om jag vill veta chansen att mitt äktenskap håller i 5 år, tittar jag på
> den romantiska kurvan vid 60 månader. Om värdet är 0.75 betyder det att
> 75% av liknande äktenskap fortfarande pågår efter 5 år."
"""
        )
