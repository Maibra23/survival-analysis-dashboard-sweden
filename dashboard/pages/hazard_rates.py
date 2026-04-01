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

from dashboard.components.theme import get_color, get_plotly_template, hex_to_rgba
from models.survival_models import _prepare_domain_df
from scripts.loader import load_all_domains


# ---------------------------------------------------------------------------
# Domain display config
# ---------------------------------------------------------------------------

DOMAIN_CONFIG = {
    "romantisk": {"label": "Romantisk", "token": "romantic"},
    "arbetsplats": {"label": "Arbetsplats", "token": "workplace"},
    "vanskap": {"label": "Vänskap", "token": "friendship"},
}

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

    st.title("Riskfunktioner")

    try:
        _ = _load_data()
    except (FileNotFoundError, ValueError):
        st.error("Simulerad data saknas. Kör först: python scripts/simulate_swedish.py")
        st.stop()

    # Visual 4: Interpretation caption
    st.caption(
        "Riskfunktionen visar den omedelbara risken för upplösning vid varje "
        "tidpunkt. En hög topp innebär att många relationer avslutas just då. "
        "En sjunkande kurva innebär att relationen blir stabilare över tid."
    )

    # Domain selector
    domain_options = list(DOMAIN_CONFIG.keys())
    domain_labels = [DOMAIN_CONFIG[d]["label"] for d in domain_options]
    selected_labels = st.multiselect(
        "Välj domäner",
        domain_labels,
        default=domain_labels,
        key="hz_domains",
    )
    selected_domains = [
        d for d, lbl in zip(domain_options, domain_labels) if lbl in selected_labels
    ]

    if not selected_domains:
        st.info("Välj minst en domän.")
        st.stop()

    # Bandwidth slider
    bandwidth = st.slider("Bandbredd (kärnutjämning)", 1.0, 20.0, 5.0, key="hz_bw")

    # Fit models
    domain_data = {}
    for domain in selected_domains:
        naf, T, E = _fit_nelson_aalen(domain)
        domain_data[domain] = {"naf": naf, "T": T, "E": E}

    # --- Build hazard rate chart ---
    template = get_plotly_template(theme)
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
                name=f"{cfg['label']} (slät)",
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
                    name="Stegfunktion (simulering)",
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
            text="Vanligaste skilsmässoperioden",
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
                    text="Provanställningsperiod",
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
            text="Stegfunktion = simuleringsmodell, slät kurva = skattad",
            showarrow=False,
            font={"size": 9, "color": get_color("text_tertiary", theme)},
            xanchor="left",
            yanchor="top",
        )

    fig.update_layout(
        **template,
        xaxis_title="Tid (månader)",
        yaxis_title="Riskfunktion h(t)",
        height=450,
        margin={"l": 50, "r": 20, "t": 30, "b": 50},
        legend={"x": 0.65, "y": 0.95},
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "toImageButtonOptions": {
                "format": "png",
                "filename": "riskfunktion",
                "height": 600,
                "width": 1000,
                "scale": 2,
            }
        },
    )

    with st.expander("Hur tolkar jag riskfunktionen?"):
        st.markdown("""
**Vad visar riskfunktionen?**

Riskfunktionen visar hur stor risken är att en relation avslutas vid varje tidpunkt,
givet att den har hållit fram till dess.

**Så tolkar du kurvans form:**
- **Hög topp:** Många relationer avslutas just då (t.ex. provanställningsperiod vid 0-12 månader)
- **Sjunkande kurva:** Relationer som överlever blir mer stabila över tid
- **Platt kurva:** Konstant risk oavsett hur länge relationen varat
- **Stigande kurva:** Ökad risk över tid (ovanligt för relationer)

**Praktiska tolkningsexempel:**

| Tid | Risk (h) | Tolkning |
|-----|----------|----------|
| 6 mån | 0.012 | Hög risk — 1.2% av pågående relationer avslutas per månad |
| 24 mån | 0.005 | Lägre risk — 0.5% avslutas per månad |
| 120 mån | 0.002 | Stabil — endast 0.2% avslutas per månad |

**Kritiska perioder per domän:**

- **Romantiska relationer:**
  - År 3-5: "Seven-year itch" — den klassiska skilsmässoperioden
  - År 0-2: Anpassningsperioden med förhöjd risk

- **Arbetsplatsrelationer:**
  - Månad 0-6: Provanställning — högsta risken
  - Månad 6-12: Fortfarande instabil period
  - Efter 24 mån: Betydligt stabilare

- **Vänskapsrelationer:**
  - Första året: Avgörande om kontakten upprätthålls
  - Geografiska förändringar skapar riskspikar

**Stegfunktionen (för romantisk):**
Den streckade linjen visar den förenklade modell som används i simuleringen.
Den släta kurvan visar den verkliga skattningen från data. Om de matchar väl
har simuleringen fångat verkliga mönster.

**Skillnad mot överlevnadskurvan:**
- Överlevnadskurvan visar *andelen* relationer som fortfarande pågår
- Riskfunktionen visar *hastigheten* på avslutningar vid varje tidpunkt

**Bandbreddskontrollen:**
Flytta reglaget för att se mer eller mindre utjämnad kurva:
- Lägre bandbredd = mer detaljerad men brusigare kurva
- Högre bandbredd = jämnare men kan missa lokala toppar
        """)
