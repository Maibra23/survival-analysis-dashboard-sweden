import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from config.ui_constants import DOMAIN_CONFIG, get_data_currency_date
from dashboard.components.layout import render_plotly_chart_box
from dashboard.components.security import safe_error
from dashboard.components.theme import get_color, get_plotly_template, hex_to_rgba

from models.survival_models import _prepare_domain_df, fit_kaplan_meier
from scripts.loader import load_all_domains

_ROOT = Path(__file__).resolve().parents[2]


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
    data_date = get_data_currency_date(_ROOT)

    st.markdown("## Översikt")
    st.caption(
        f"Analysera hur länge relationer håller i Sverige — gruppstatistik kalibrerad mot SCB. "
        f"Data uppdaterad: **{data_date}**."
    )

    try:
        stats = _fit_km_all_domains()
    except Exception as e:
        safe_error(
            "Kunde inte ladda översikten just nu.",
            e,
            context="overview.render",
        )
        st.stop()

    # KPI tiles
    st.markdown("### Nyckeltal per domän")
    cols = st.columns(3)
    for i, domain in enumerate(["romantisk", "arbetsplats", "vanskap"]):
        d = stats.get(domain, {})
        label = DOMAIN_CONFIG[domain]["label"]
        accent = get_color(DOMAIN_CONFIG[domain]["token"], theme)
        n = d.get("n", 0)
        median = d.get("median", np.nan)
        event_rate = d.get("event_rate", np.nan)
        ev = "—" if (event_rate is None or np.isnan(event_rate)) else f"{event_rate * 100:.1f}%"
        med = _fmt_median_months(median)
        safe_label = html.escape(label)
        with cols[i]:
            st.markdown(
                f"""
                <div class="kpi-tile" style="border-top-color:{accent};" aria-label="Nyckeltal {safe_label}">
                  <div class="kpi-tile-title">{safe_label}</div>
                  <div class="kpi-tile-metrics">
                    <div><div class="kpi-metric-label">Observationer</div>
                    <div class="kpi-metric-value">{n:,}</div></div>
                    <div><div class="kpi-metric-label">Median (mån)</div>
                    <div class="kpi-metric-value">{med}</div></div>
                    <div><div class="kpi-metric-label">Händelsefrekvens</div>
                    <div class="kpi-metric-value">{ev}</div></div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with st.expander("Vad betyder N, median och händelsefrekvens?"):
        st.markdown("""
**N (stickprovsstorlek)**  
Antal simulerade relationer i domänen som Kaplan–Meier-kurvan bygger på. Just nu: **5 000** för romantiska och arbetsplatsrelationer, **3 000** för vänskap (standard i `scripts/simulate_swedish.py`, funktionen `generate_all_datasets`). Större N ger oftast smalare konfidensintervall och stabilare skattningar, men längre körtid när du regenererar data.

**Median (mån)**  
Tid i månader när **50 %** av kohorten upplevt en **händelse** (relation avslutad) enligt KM-kurvan.

**Händelsefrekvens**  
Andel observationer där `event_observed = 1`, dvs. relationen **avslutats** med en konkret händelse i simuleringen (resten kan vara **censurerade**).

**Ändra stickprovsstorlek**  
I `generate_all_datasets()` kan du t.ex. sätta `simulate_romantic(n=10_000, ...)` — kör sedan `python scripts/simulate_swedish.py` och ladda om appen.
        """)

    # Hero chart
    fig = go.Figure()
    for domain in ["romantisk", "arbetsplats", "vanskap"]:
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
        **get_plotly_template(theme),
        title="Överlevnadskurvor (översikt)",
        height=420,
        margin=dict(l=20, r=20, t=50, b=20),
        xaxis_title="Månader",
        yaxis_title="Överlevnad",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0.0),
    )
    fig.update_yaxes(range=[0, 1], gridcolor=hex_to_rgba(get_color("border", theme), 0.6))
    render_plotly_chart_box(
        fig,
        caption="Överlevnad för tre domäner. Gå till Överlevnadskurvor för konfidensband och detaljer.",
        filename="oversikt_kurvor",
        theme=theme,
    )

    with st.expander("Vad visar diagrammet?"):
        st.markdown("""
**Hur länge håller relationerna?**

Kurvorna visar hur stor andel av relationerna som fortfarande pågår vid varje tidpunkt.

- **Y-axeln:** Andel som inte avslutats (1,0 = alla pågår).
- **X-axeln:** Månader sedan start.
- **Brant nedgång:** Många avslut under perioden.
- **Plan kurva:** Stabilare relationer över tid.
        """)

    total_n = len(_load_all())
    st.markdown(
        f"Baserat på **{total_n:,}** simulerade relationer kalibrerade mot SCB:s officiella statistik."
    )

    # Quick actions
    st.markdown("### Snabbval")
    q1, q2, q3 = st.columns(3)
    with q1:
        st.markdown(
            '<div class="action-card"><h4>Min relation</h4><p>Personlig sannolikhet</p></div>',
            unsafe_allow_html=True,
        )
        if st.button("Öppna Min Relation", key="qa_min_rel", use_container_width=True):
            st.switch_page("dashboard/streamlit_pages/pg_min_relation.py")
    with q2:
        st.markdown(
            '<div class="action-card"><h4>Överlevnadskurvor</h4><p>KM med konfidensintervall</p></div>',
            unsafe_allow_html=True,
        )
        if st.button("Öppna kurvor", key="qa_curves", use_container_width=True):
            st.switch_page("dashboard/streamlit_pages/pg_survival_curves.py")
    with q3:
        st.markdown(
            '<div class="action-card"><h4>Undergrupper</h4><p>Jämför grupper</p></div>',
            unsafe_allow_html=True,
        )
        if st.button("Öppna undergrupper", key="qa_sub", use_container_width=True):
            st.switch_page("dashboard/streamlit_pages/pg_subgroup_comparison.py")

    with st.expander("📖 Om projektet", expanded=False):
        st.markdown("""
**Vad är detta?**

Verktyg för att utforska mönster i svenska relationer med modeller kalibrerade mot SCB:s data.

**Tre relationstyper:** romantiska, arbetsplats, vänskap.

**Metod:** Kaplan–Meier, Cox m.m. Data är simulerad men kalibrerad mot svenska mönster.

**Viktigt:** Resultat på gruppnivå — inte individuella förutsägelser.
        """)
