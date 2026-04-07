import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import streamlit as st
import plotly.graph_objects as go
from dashboard.components.security import safe_error
from dashboard.components.theme import get_color, get_plotly_template, hex_to_rgba

import numpy as np

from scripts.loader import load_all_domains
from models.survival_models import _prepare_domain_df, fit_kaplan_meier


DOMAIN_CONFIG = {
    "romantisk": {"label": "Romantisk", "token": "romantic"},
    "arbetsplats": {"label": "Arbetsplats", "token": "workplace"},
    "vanskap": {"label": "Vänskap", "token": "friendship"},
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
    st.title("Översikt")

    # Project introduction
    st.markdown("""
    Välkommen till **Svensk Relationsanalys** — en interaktiv dashboard som analyserar
    hur länge olika typer av relationer håller i Sverige med hjälp av överlevnadsanalys.
    """)

    with st.expander("📖 Om projektet och hur det hjälper dig", expanded=False):
        st.markdown("""
**Vad är detta?**

Detta är ett verktyg för att utforska mönster i svenska relationer baserat på
statistiska modeller kalibrerade mot SCB:s (Statistiska centralbyråns) officiella data.

**Tre relationstyper analyseras:**
- **Romantiska relationer** — Äktenskap och samboskap
- **Arbetsplatsrelationer** — Anställningsförhållanden
- **Vänskapsrelationer** — Sociala band utanför familj och arbete

**Vad kan du göra här?**

| Sida | Beskrivning |
|------|-------------|
| **Min Relation** | Beräkna överlevnadssannolikhet för din specifika situation |
| **Överlevnadskurvor** | Se hur relationerna förändras över tid |
| **Riskfunktioner** | Identifiera kritiska perioder med hög risk |
| **Konkurrerande risker** | Analysera olika orsaker till relationsavslut |
| **Modellvalidering** | Kontrollera modellens tillförlitlighet |
| **SCB Aggregatdata** | Jämför med officiell svensk statistik |
| **Avancerad Analys** | Fördjupad analys med egna parametrar |

**Exempel på användning:**
- *"Hur påverkar barn sannolikheten att ett äktenskap håller?"*
- *"Vilken period är mest kritisk för nyanställda?"*
- *"Hur skiljer sig skilsmässorisken mellan storstäder och landsbygd?"*

**Metodologi:**
Dashboarden använder etablerade statistiska metoder (Kaplan-Meier, Cox-regression)
som är standard inom epidemiologi och demografi. Data är simulerad men kalibrerad
mot verkliga svenska mönster från SCB.

**Viktigt att veta:**
- Resultaten visar statistiska mönster på gruppnivå, inte individuella förutsägelser
- Modellerna är förenklade representationer av verkligheten
- Använd insikterna som ett komplement till, inte ersättning för, eget omdöme
        """)

    try:
        stats = _fit_km_all_domains()
    except Exception as e:
        safe_error(
            "Kunde inte ladda översikten just nu.",
            e,
            context="overview.render",
        )
        st.stop()

    # Metric cards
    cols = st.columns(3)
    for i, domain in enumerate(["romantisk", "arbetsplats", "vanskap"]):
        d = stats.get(domain, {})
        label = DOMAIN_CONFIG[domain]["label"]
        n = d.get("n", 0)
        median = d.get("median", np.nan)
        event_rate = d.get("event_rate", np.nan)

        with cols[i]:
            st.markdown(f"### {label}")
            st.metric("N", f"{n:,}")
            st.metric("Median (mån)", _fmt_median_months(median))
            st.metric(
                "Eventfrekvens",
                "—" if (event_rate is None or np.isnan(event_rate)) else f"{event_rate*100:.1f}%",
            )

    with st.expander("Vad betyder N, median och eventfrekvens?"):
        st.markdown("""
**N (stickprovsstorlek)**  
Antal simulerade relationer i domänen som Kaplan–Meier-kurvan bygger på. Just nu: **5 000** för romantiska och arbetsplatsrelationer, **3 000** för vänskap (standard i `scripts/simulate_swedish.py`, funktionen `generate_all_datasets`). Större N ger oftast smalare konfidensintervall och stabilare skattningar, men längre körtid när du regenererar data.

**Median (mån)**  
Tid i månader när **50 %** av kohorten upplevt en **händelse** (relation avslutad) enligt KM-kurvan. Exempel: median **138,9 mån** betyder ungefär att hälften av relationerna avslutats inom ca **11,6 år**; hälften varat längre eller censurerats senare (beroende på hur stor andel som är censurerade).

**Eventfrekvens**  
Andel observationer där `event_observed = 1`, dvs. relationen **avslutats** med en konkret händelse i simuleringen (resten kan vara **censurerade**: fortfarande pågående eller avklippta vid uppföljningstiden). Exempel: **47,5 %** innebär att ungefär hälften fått en händelse och hälften inte (censur), i linje med hur simuleringen är kalibrerad.

**Ändra stickprovsstorlek**  
I `generate_all_datasets()` kan du t.ex. sätta `simulate_romantic(n=10_000, ...)`, `simulate_workplace(n=10_000, ...)` och `simulate_friendships(n=5_000, ...)` — kör sedan `python scripts/simulate_swedish.py` och ladda om appen.
        """)

    # Hero chart (Visual 15): 3 clean KM curves, no CI bands.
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
        height=300,
        margin=dict(l=20, r=20, t=10, b=20),
        xaxis_title="Månader",
        yaxis_title="Överlevnad",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0.0),
    )
    fig.update_yaxes(range=[0, 1], gridcolor=hex_to_rgba(get_color("border", theme), 0.6))
    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "toImageButtonOptions": {
                "format": "png",
                "filename": "oversikt_kurvor",
                "height": 600,
                "width": 1000,
                "scale": 2,
            }
        },
    )
    st.caption(
        "Överlevnadskurvor för tre svenska relationsdomäner. Klicka på 'Överlevnadskurvor' i menyn för detaljerad analys."
    )

    with st.expander("Vad visar detta?"):
        st.markdown("""
**Hur länge håller relationerna?**

Kurvorna visar hur stor andel av relationerna som fortfarande pågår vid varje tidpunkt:

- **Höjden (Y-axeln):** Andelen relationer som inte har avslutats. 1.0 betyder att alla fortfarande pågår.
- **Tiden (X-axeln):** Antal månader sedan relationen startade.
- **Brant nedgång:** Många relationer avslutas under den perioden.
- **Plan kurva:** Relationerna som finns kvar blir mer stabila över tid.

**Vad betyder "median"?**
Medianen är tidpunkten då hälften av relationerna har avslutats. Om medianen är 60 månader betyder det att efter 5 år har hälften av relationerna tagit slut.

**Skillnader mellan områden:**
- **Romantiska relationer** tenderar att vara längre (högre median).
- **Arbetsplatsrelationer** har ofta högre omsättning i början (provanställningar).
- **Vänskapsrelationer** varierar beroende på hur de definieras.

**Exempel:** Om kurvan visar 0.8 vid 60 månader betyder det att 80% av relationerna fortfarande pågår efter 5 år.
        """)

    # Data scale summary (Visual 16)
    total_n = len(_load_all())
    st.markdown(
        f"Baserat på **{total_n:,}** simulerade relationer kalibrerade mot SCB:s officiella statistik."
    )

    # CTA
    if st.button("Testa din relation", type="primary"):
        # The app uses a sidebar radio without an explicit key; Streamlit typically keys it by label.
        # Setting this session value makes the navigation jump in most Streamlit versions.
        st.session_state["Navigation"] = "Min Relation"
