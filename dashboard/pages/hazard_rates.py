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
    "vanskap": {"label": "Vanskap", "token": "friendship"},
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
        st.error("Simulerad data saknas. Kor forst: python scripts/simulate_swedish.py")
        st.stop()

    # Visual 4: Interpretation caption
    st.caption(
        "Riskfunktionen visar den omedelbara risken for upplosning vid varje "
        "tidpunkt. En hog topp innebar att manga relationer avslutas just da. "
        "En sjunkande kurva innebar att relationen blir stabilare over tid."
    )

    # Domain selector
    domain_options = list(DOMAIN_CONFIG.keys())
    domain_labels = [DOMAIN_CONFIG[d]["label"] for d in domain_options]
    selected_labels = st.multiselect(
        "Valj domaner",
        domain_labels,
        default=domain_labels,
        key="hz_domains",
    )
    selected_domains = [
        d for d, lbl in zip(domain_options, domain_labels) if lbl in selected_labels
    ]

    if not selected_domains:
        st.info("Valj minst en doman.")
        st.stop()

    # Bandwidth slider
    bandwidth = st.slider("Bandbredd (karnutjamning)", 1.0, 20.0, 5.0, key="hz_bw")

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
                name=f"{cfg['label']} (slat)",
                line={"color": color, "width": 2},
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
            text="Vanligaste skilsmassoperioden",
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
                    text="Provanstallningsperiod",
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
            text="Stegfunktion = simuleringsmodell, slat kurva = skattad",
            showarrow=False,
            font={"size": 9, "color": get_color("text_tertiary", theme)},
            xanchor="left",
            yanchor="top",
        )

    fig.update_layout(
        **template,
        xaxis_title="Tid (manader)",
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
**Riskfunktionen h(t) - Hazard Rate**

Riskfunktionen visar den **omedelbara risken** for att en relation avslutas vid tidpunkt t,
givet att den har varat fram till t.

**Tolkning av kurvans form:**
- **Hog topp:** Manga relationer avslutas just da (t.ex. provanstallningsperiod vid 0-12 manader)
- **Sjunkande kurva:** Relationer som overlever blir mer stabila over tid
- **Flat kurva:** Konstant risk oberoende av varaktighet
- **Stigande kurva:** Okad risk over tid (ovanligt for relationer)

**Teknisk detalj:**
- Kurvorna ar utjamnade med Nelson-Aalen-skattaren och karnutjamning (kernel smoothing)
- Stegfunktionen (for romantisk) visar den underliggande simuleringsmodellens
  styckvisa exponentialfordelning

**Exempel:**
Om h(t) = 0.008 vid 24 manader innebar det att ca 0.8% av de relationer som fortfarande
pagar vid 2 ar avslutas under den kommande korta tidsperioden.

**Skillnad mot overlevnadskurvan:**
- Overlevnadskurvan S(t) visar *andelen* som overlever till tid t
- Riskfunktionen h(t) visar *hastigheten* pa avslutningar vid tid t
- Matematiskt: h(t) = -d/dt[log S(t)]
        """)
