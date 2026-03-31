import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from dashboard.components.theme import get_color, get_plotly_template, hex_to_rgba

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
    theme = st.session_state.get("theme", "light")
    st.title("SCB Aggregatdata")

    template = get_plotly_template(theme)

    # --- Visual 13: Education distribution comparison ---
    st.subheader("Utbildningsfordelning")
    try:
        edu = _load_education()
    except Exception as e:
        st.warning(f"Datafil saknas: scb_education_levels.csv ({e})")
        edu = None

    try:
        sim = _load_simulated()
    except Exception as e:
        st.error(f"Kunde inte ladda simulerad data: {e}")
        st.stop()

    if edu is not None:
        # SCB codes 1-6 -> four buckets matching simulated categories.
        scb_code_map = {
            1: "Grundskola",
            2: "Grundskola",
            3: "Gymnasium",
            4: "Gymnasium",
            5: "Hogskola kort",
            6: "Hogskola lang",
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
            "hogskola_kort": "Hogskola kort",
            "hogskola_lang": "Hogskola lang",
        }
        if "education_level" not in sim.columns:
            st.warning("Simulerad data saknar kolumnen education_level.")
        else:
            sim_counts = sim["education_level"].astype(str).value_counts(normalize=True).to_dict()
            sim_prop = {}
            for k, v in sim_counts.items():
                lbl = sim_label_map.get(k)
                if lbl:
                    sim_prop[lbl] = sim_prop.get(lbl, 0.0) + float(v)

            categories = ["Grundskola", "Gymnasium", "Hogskola kort", "Hogskola lang"]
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
                **template,
                barmode="group",
                yaxis_title="Andel",
                xaxis_title="Utbildningsniva",
                height=420,
                margin=dict(l=50, r=20, t=30, b=50),
                legend=dict(x=0.02, y=0.98),
            )
            fig_edu.update_yaxes(tickformat=".0%")
            st.plotly_chart(
                fig_edu,
                use_container_width=True,
                config={
                    "toImageButtonOptions": {
                        "format": "png",
                        "filename": "utbildning_jamforelse",
                        "height": 600,
                        "width": 1000,
                        "scale": 2,
                    }
                },
            )
            st.caption(
                "Kalla: SCB Utbildningsregistret (UF0506). Simuleringens utbildningsfordelning kalibrerad mot verkliga svenska proportioner."
            )

    # --- Visual 14: Divorce-by-age heatmap ---
    st.subheader("Skilsmassor per aldersgrupp och ar")
    try:
        div = _load_divorce_age()
    except Exception as e:
        st.warning(f"Datafil saknas: scb_divorce_by_age.csv ({e})")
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
                hovertemplate="Aldersgrupp: %{y}<br>Ar: %{x}<br>Antal: %{z}<extra></extra>",
            )
        )
        fig_hm.update_layout(
            **template,
            title="Skilsmassor per aldersgrupp och ar",
            xaxis_title="Ar",
            yaxis_title="Aldersgrupp",
            height=480,
            margin=dict(l=70, r=20, t=50, b=50),
        )
        st.plotly_chart(
            fig_hm,
            use_container_width=True,
            config={
                "toImageButtonOptions": {
                    "format": "png",
                    "filename": "skilsmassa_heatmap",
                    "height": 600,
                    "width": 1000,
                    "scale": 2,
                }
            },
        )
        st.caption(
            "Morkare farg innebar fler skilsmassor. Aldersgruppen 35-49 ar har konsekvent hogst skilsmassotal."
        )

    # --- Additional SCB charts: monthly marriage/divorce ---
    st.subheader("Giftermal och skilsmassor per manad")
    try:
        monthly = _load_monthly()
    except Exception as e:
        st.warning(f"Datafil saknas: scb_marriage_divorce_monthly.csv ({e})")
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
                name="Giftermal",
                line=dict(color=get_color("accent", theme), width=2),
            )
        )
        fig_m.add_trace(
            go.Scatter(
                x=m["period"],
                y=m["skilsmässor"],
                mode="lines",
                name="Skilsmassor",
                line=dict(color=get_color("friendship", theme), width=2),
            )
        )
        fig_m.update_layout(
            **template,
            title="Giftermal och skilsmassor per manad (2019–)",
            xaxis_title="Manad",
            yaxis_title="Antal",
            height=420,
            margin=dict(l=50, r=20, t=50, b=60),
            legend=dict(x=0.02, y=0.98),
        )
        st.plotly_chart(
            fig_m,
            use_container_width=True,
            config={
                "toImageButtonOptions": {
                    "format": "png",
                    "filename": "giftermal_manad",
                    "height": 600,
                    "width": 1000,
                    "scale": 2,
                }
            },
        )

    # --- Additional SCB charts: marriage duration ---
    st.subheader("Aktenskapets medelvaraktighet")
    try:
        dur = _load_duration()
    except Exception as e:
        st.warning(f"Datafil saknas: scb_marriage_duration.csv ({e})")
        dur = None

    if dur is not None:
        d = dur.copy()
        d["år"] = pd.to_numeric(d["år"], errors="coerce")
        col = "Äktenskapets medelvaraktighet i antal år"
        if col not in d.columns:
            st.warning("scb_marriage_duration.csv har ovantad kolumnstruktur.")
        else:
            d[col] = pd.to_numeric(d[col], errors="coerce")
            d = d.dropna(subset=["år", col]).sort_values("år")

            fig_d = go.Figure()
            fig_d.add_trace(
                go.Bar(
                    x=d["år"].astype(int).astype(str),
                    y=d[col],
                    marker_color=get_color("accent", theme),
                    hovertemplate="Ar: %{x}<br>Medelvaraktighet: %{y:.1f} ar<extra></extra>",
                )
            )
            fig_d.update_layout(
                **template,
                title="Aktenskapets medelvaraktighet per ar",
                xaxis_title="Ar",
                yaxis_title="Ar",
                height=420,
                margin=dict(l=50, r=20, t=50, b=50),
            )
            st.plotly_chart(
                fig_d,
                use_container_width=True,
                config={
                    "toImageButtonOptions": {
                        "format": "png",
                        "filename": "varaktighet_ar",
                        "height": 600,
                        "width": 1000,
                        "scale": 2,
                    }
                },
            )

    with st.expander("Hur tolkar jag SCB-jamforelsen?"):
        st.markdown("""
**Jamforelse med SCB:s officiella statistik**

Denna sida visar hur val var simulerade data stammer overens med verkliga
aggregat fran Statistiska centralbyran (SCB).

**Utbildningsfordelning:**
- Visar representativiteten i simuleringen
- Staplar nara varandra = god kalibrering
- Skillnader kan indikera overrepresentation av vissa grupper

**Skilsmassor per aldersgrupp (heatmap):**
- Morkare farg = fler skilsmassor i cellen
- Visar vilka aldersgrupper som har hogst skilsmassotal
- Trender over tid syns horisontellt

**Giftermal och skilsmassor per manad:**
- Visar sasongsvariationer (t.ex. fler giftermal pa sommaren)
- Pandemic-effekter kan vara synliga 2020-2021

**Aktenskapets medelvaraktighet:**
- Trend over tid for hur langa aktenskap ar vid skilsmassa
- Okning innebar att par vantar langre innan skilsmassa

**Datakalla:**
SCB Statistikdatabasen via pxweb API. Data inkluderar:
- Utbildningsregistret (UF0506)
- Befolkningsstatistik (BE0101)
- Familjestatistik

**Exempel:**
Om simulerade data visar 25% hogskoleutbildade men SCB visar 30%,
innebar det att simuleringen underskattar denna grupp nagot.
        """)
