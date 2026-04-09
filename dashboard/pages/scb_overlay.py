import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from config.constants import SWEDISH_LABELS
from config.ui_constants import APP_VERSION
from dashboard.components.layout import (
    render_alert_card,
    render_card_header,
    render_error_card,
    render_footer_note,
    render_page_header,
    render_plotly_chart_box,
)
from dashboard.components.security import safe_error, safe_warning
from dashboard.components.theme import get_color, get_plotly_base_layout, hex_to_rgba, normalize_theme

import numpy as np
from pathlib import Path as _Path

from scripts.loader import load_all_domains


_RAW = _Path(__file__).resolve().parents[2] / "data" / "raw"


@st.cache_data(show_spinner="Laddar SCB-data...")
def _load_education() -> pd.DataFrame:
    return pd.read_csv(_RAW / "scb_education_levels.csv")


@st.cache_data(show_spinner="Laddar SCB-data...")
def _load_divorce_age() -> pd.DataFrame:
    return pd.read_csv(_RAW / "scb_divorce_by_age.csv")


@st.cache_data(show_spinner="Laddar SCB-data...")
def _load_monthly() -> pd.DataFrame:
    return pd.read_csv(_RAW / "scb_marriage_divorce_monthly.csv")


@st.cache_data(show_spinner="Laddar SCB-data...")
def _load_duration() -> pd.DataFrame:
    return pd.read_csv(_RAW / "scb_marriage_duration.csv")


@st.cache_data
def _load_simulated() -> pd.DataFrame:
    return load_all_domains()


def render() -> None:
    theme = normalize_theme(st.session_state.get("theme", "light"))
    render_page_header(
        SWEDISH_LABELS["eyebrow_scb"],
        SWEDISH_LABELS["nav_scb_overlay"],
        SWEDISH_LABELS["scb_page_lead"],
    )

    with st.expander("Hur använder jag denna sida?", expanded=False):
        st.markdown("""
**Syftet med SCB-jämförelsen:**

Vår analysmodell bygger på simulerad data som är kalibrerad mot verkliga svenska
förhållanden. Denna sida låter dig verifiera att simuleringen representerar
verkligheten korrekt.

**De fyra jämförelserna:**

1. **Utbildningsfördelning**
   - *Fråga:* Har simuleringen rätt mix av utbildningsnivåer?
   - *Viktigt eftersom:* Utbildning påverkar både äktenskapsålder och skilsmässorisk
   - *Så tolkar du:* Staplar nära varandra = god kalibrering

2. **Skilsmässor per åldersgrupp**
   - *Fråga:* Matchar simuleringens åldersfördelning verkligheten?
   - *Viktigt eftersom:* Skilsmässomönster varierar kraftigt med ålder
   - *Så tolkar du:* Mörkare färger visar fler skilsmässor

3. **Giftermål och skilsmässor per månad**
   - *Fråga:* Fångar modellen säsongsvariationer?
   - *Viktigt eftersom:* Visar externa faktorer (pandemi, säsong)
   - *Så tolkar du:* Toppar i juni-augusti = sommarbröllop

4. **Äktenskapets medelvaraktighet**
   - *Fråga:* Stämmer simuleringens varaktigheter med verkligheten?
   - *Viktigt eftersom:* Direkt validering av modellens kärnresultat
   - *Så tolkar du:* Trend uppåt = par väntar längre innan skilsmässa

**Praktiska tolkningsexempel:**

| Observation | Tolkning |
|-------------|----------|
| Simuleringen visar 28% högskoleutbildade, SCB visar 30% | Acceptabelt — 2 procentenheters avvikelse |
| Åldersgrupp 35-44 har flest skilsmässor | Matchar kända mönster — modellen fångar verkligheten |
| Dipp i giftermål 2020 | Pandemieffekt synlig i SCB-data |
| Medelvaraktighet ~11.5 år | Jämför med simuleringens medianskattningar |

**Datakällor:**
- SCB Utbildningsregistret (UF0506)
- SCB Befolkningsstatistik (BE0101)
- SCB Statistikdatabasen via pxweb API
        """)

    base_layout = get_plotly_base_layout(theme)

    # --- Visual 13: Education distribution comparison ---
    render_card_header(SWEDISH_LABELS["scb_education_header"], tag="SCB")
    try:
        edu = _load_education()
    except Exception as e:
        safe_warning(
            "Datafil saknas: scb_education_levels.csv.",
            e,
            context="scb_overlay.load_education",
        )
        edu = None

    try:
        sim = _load_simulated()
    except Exception as e:
        safe_error(
            SWEDISH_LABELS["scb_error_simulated"],
            e,
            context="scb_overlay.load_simulated",
        )
        render_error_card(SWEDISH_LABELS["error_load_failed"], str(e))
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    if edu is not None:
        # SCB codes 1-6 -> four buckets matching simulated categories.
        scb_code_map = {
            1: "Grundskola",
            2: "Grundskola",
            3: "Gymnasium",
            4: "Gymnasium",
            5: "Högskola kort",
            6: "Högskola lång",
        }
        edu = edu.copy()
        edu["utbildningsnivå"] = pd.to_numeric(edu["utbildningsnivå"], errors="coerce")
        edu["Antal"] = pd.to_numeric(edu["Antal"], errors="coerce")
        edu = edu.dropna(subset=["utbildningsnivå", "Antal"])
        edu["Niva"] = edu["utbildningsnivå"].astype(int).map(scb_code_map)
        edu = edu.dropna(subset=["Niva"])

        scb_counts = edu.groupby("Niva")["Antal"].sum()
        scb_prop = (scb_counts / scb_counts.sum()).to_dict()

        sim_label_map = {
            "grundskola": "Grundskola",
            "gymnasium": "Gymnasium",
            "hogskola_kort": "Högskola kort",
            "hogskola_lang": "Högskola lång",
        }
        if "education_level" not in sim.columns:
            render_alert_card(
                "warning",
                "Kolumn saknas",
                "Simulerad data saknar kolumnen education_level.",
            )
        else:
            sim_counts = sim["education_level"].astype(str).value_counts(normalize=True).to_dict()
            sim_prop = {}
            for k, v in sim_counts.items():
                lbl = sim_label_map.get(k)
                if lbl:
                    sim_prop[lbl] = sim_prop.get(lbl, 0.0) + float(v)

            categories = ["Grundskola", "Gymnasium", "Högskola kort", "Högskola lång"]
            scb_vals = [float(scb_prop.get(c, 0.0)) for c in categories]
            sim_vals = [float(sim_prop.get(c, 0.0)) for c in categories]

            fig_edu = go.Figure()
            fig_edu.add_trace(
                go.Bar(
                    x=categories,
                    y=scb_vals,
                    name="SCB verklig",
                    marker_color=hex_to_rgba(get_color("text_secondary", theme), 0.55),
                )
            )
            fig_edu.add_trace(
                go.Bar(
                    x=categories,
                    y=sim_vals,
                    name="Simulerad",
                    marker_color=get_color("accent", theme),
                )
            )
            fig_edu.update_layout(
                **base_layout,
                barmode="group",
                yaxis_title="Andel",
                xaxis_title="Utbildningsnivå",
                height=420,
                margin=dict(l=50, r=20, t=24, b=50),
                legend=dict(x=0.02, y=0.98, font=dict(size=11), bgcolor="rgba(0,0,0,0)"),
            )
            fig_edu.update_yaxes(tickformat=".0%")
            render_plotly_chart_box(
                fig_edu,
                caption="Källa: SCB Utbildningsregistret (UF0506). Jämför staplar för kalibrering.",
                filename="utbildning_jamforelse",
                theme=theme,
            )

    # --- Visual 14: Divorce-by-age heatmap ---
    render_card_header(SWEDISH_LABELS["scb_divorce_heatmap_header"], tag="SCB")
    try:
        div = _load_divorce_age()
    except Exception as e:
        safe_warning(
            "Datafil saknas: scb_divorce_by_age.csv.",
            e,
            context="scb_overlay.load_divorce_age",
        )
        div = None

    if div is not None:
        div = div.copy()
        div["år"] = pd.to_numeric(div["år"], errors="coerce")
        div["Antal"] = pd.to_numeric(div["Antal"], errors="coerce")
        div = div.dropna(subset=["ålder", "år", "Antal"])

        agg = div.groupby(["ålder", "år"])["Antal"].sum().reset_index()
        pivot = agg.pivot(index="ålder", columns="år", values="Antal").fillna(0)

        age_order = ["-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54", "55-59", "60-64"]
        pivot = pivot.reindex(age_order)

        fig_hm = go.Figure(
            data=go.Heatmap(
                z=pivot.values,
                x=[str(c) for c in pivot.columns.tolist()],
                y=pivot.index.tolist(),
                colorscale=[
                    [0.0, get_color("bg_secondary", theme)],
                    [1.0, get_color("accent", theme)],
                ],
                hovertemplate="Åldersgrupp: %{y}<br>År: %{x}<br>Antal: %{z}<extra></extra>",
            )
        )
        fig_hm.update_layout(
            **base_layout,
            xaxis_title="År",
            yaxis_title="Åldersgrupp",
            height=480,
            margin=dict(l=70, r=20, t=24, b=50),
        )
        render_plotly_chart_box(
            fig_hm,
            caption="Mörkare cell = fler skilsmässor. Höga värden ofta i åldersgruppen 35–49 år.",
            filename="skilsmassa_heatmap",
            theme=theme,
        )

    # --- Additional SCB charts: monthly marriage/divorce ---
    render_card_header(SWEDISH_LABELS["scb_monthly_header"], tag="SCB")
    try:
        monthly = _load_monthly()
    except Exception as e:
        safe_warning(
            "Datafil saknas: scb_marriage_divorce_monthly.csv.",
            e,
            context="scb_overlay.load_monthly",
        )
        monthly = None

    if monthly is not None:
        m = monthly.copy()
        m["år"] = pd.to_numeric(m["år"], errors="coerce")
        m["månad"] = pd.to_numeric(m["månad"], errors="coerce")
        m["giftermål"] = pd.to_numeric(m["giftermål"], errors="coerce")
        m["skilsmässor"] = pd.to_numeric(m["skilsmässor"], errors="coerce")
        m = m.dropna(subset=["år", "månad", "giftermål", "skilsmässor"])
        m["period"] = m["år"].astype(int).astype(str) + "-" + m["månad"].astype(int).astype(str).str.zfill(2)
        m = m.sort_values(["år", "månad"])

        fig_m = go.Figure()
        fig_m.add_trace(
            go.Scatter(
                x=m["period"],
                y=m["giftermål"],
                mode="lines",
                name="Giftermål",
                line=dict(color=get_color("accent", theme), width=2),
            )
        )
        fig_m.add_trace(
            go.Scatter(
                x=m["period"],
                y=m["skilsmässor"],
                mode="lines",
                name="Skilsmässor",
                line=dict(color=get_color("friendship", theme), width=2),
            )
        )
        fig_m.update_layout(
            **base_layout,
            xaxis_title="Månad",
            yaxis_title="Antal",
            height=420,
            margin=dict(l=50, r=20, t=24, b=60),
            legend=dict(x=0.02, y=0.98, font=dict(size=11), bgcolor="rgba(0,0,0,0)"),
        )
        render_plotly_chart_box(
            fig_m,
            caption="Säsongsvariation och externa chocker (t.ex. pandemi) kan synas i serierna.",
            filename="giftermal_manad",
            theme=theme,
        )

    # --- Additional SCB charts: marriage duration ---
    render_card_header(SWEDISH_LABELS["scb_duration_header"], tag="SCB")
    try:
        dur = _load_duration()
    except Exception as e:
        safe_warning(
            "Datafil saknas: scb_marriage_duration.csv.",
            e,
            context="scb_overlay.load_duration",
        )
        dur = None

    if dur is not None:
        d = dur.copy()
        d["år"] = pd.to_numeric(d["år"], errors="coerce")
        col = "Äktenskapets medelvaraktighet i antal år"
        if col not in d.columns:
            render_alert_card(
                "warning",
                "Felaktig kolumnstruktur",
                "scb_marriage_duration.csv har oväntad kolumnstruktur.",
            )
        else:
            d[col] = pd.to_numeric(d[col], errors="coerce")
            d = d.dropna(subset=["år", col]).sort_values("år")

            fig_d = go.Figure()
            fig_d.add_trace(
                go.Bar(
                    x=d["år"].astype(int).astype(str),
                    y=d[col],
                    marker_color=get_color("accent", theme),
                    hovertemplate="År: %{x}<br>Medelvaraktighet: %{y:.1f} år<extra></extra>",
                )
            )
            fig_d.update_layout(
                **base_layout,
                xaxis_title="År",
                yaxis_title="År",
                height=420,
                margin=dict(l=50, r=20, t=24, b=50),
            )
            render_plotly_chart_box(
                fig_d,
                caption="Medelvaraktighet vid skilsmässa enligt SCB — jämför med simulerade medianer.",
                filename="varaktighet_ar",
                theme=theme,
            )

    with st.expander("Hur tolkar jag SCB-jämförelsen?"):
        st.markdown("""
**Jämförelse med SCB:s officiella statistik**

Denna sida visar hur väl vår simulerade data stämmer överens med verkliga
siffror från Statistiska centralbyrån (SCB).

**Utbildningsfördelning:**
- Visar hur väl simuleringen representerar svenska förhållanden
- Staplar nära varandra = god kalibrering
- Skillnader kan indikera över- eller underrepresentation av vissa grupper

**Skilsmässor per åldersgrupp (heatmap):**
- Mörkare färg = fler skilsmässor i cellen
- Visar vilka åldersgrupper som har högst skilsmässotal
- Trender över tid syns horisontellt

**Giftermål och skilsmässor per månad:**
- Visar säsongsvariationer (t.ex. fler giftermål på sommaren)
- Pandemieffekter kan vara synliga 2020-2021

**Äktenskapets medelvaraktighet:**
- Trend över tid för hur långa äktenskap är vid skilsmässa
- Ökning innebär att par väntar längre innan skilsmässa

**Datakälla:**
SCB Statistikdatabasen via pxweb API.

**Exempel:**
Om simulerade data visar 25% högskoleutbildade men SCB visar 30%,
innebär det att simuleringen underskattar denna grupp något.
        """)

    render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)


if __name__ == "__main__":
    render()
