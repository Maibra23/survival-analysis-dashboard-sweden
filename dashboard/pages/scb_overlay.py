"""SCB Aggregatdata: observed Swedish aggregate statistics and calibration checks.

Every figure states source, period, population, unit and whether the data
are observed (SCB) or simulated. Aggregate agreement supports the plausibility
of the simulation's levels; it is not validation of individual predictions.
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
from config.ui_constants import SCB_SOURCE_NOTE
from dashboard.components.charts import apply_chart_theme
from dashboard.components.formatting import fmt_int, fmt_num, fmt_pct
from dashboard.components.layout import (
    provenance_chips_html,
    render_chart,
    render_methodology_panel,
    render_notice,
    render_page_footer,
    render_page_header,
    render_section_heading,
    render_table,
)
from dashboard.components.security import safe_error, safe_warning
from dashboard.components.theme import current_theme, get_color, hex_to_rgba
from scripts.loader import load_all_domains

_RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
MONTHS_SV = ["jan", "feb", "mar", "apr", "maj", "jun", "jul", "aug", "sep", "okt", "nov", "dec"]
EDU_CATEGORIES = ["Grundskola", "Gymnasium", "Högskola kort", "Högskola lång"]
AGE_ORDER = ["-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54", "55-59", "60-64"]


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


def _meta(kinds, source: str, period: str, population: str, unit: str) -> None:
    """Metadata block for a figure: provenance chips and a definition list."""
    st.markdown(
        provenance_chips_html(kinds)
        + '<dl class="sa-stat-grid" style="grid-template-columns:repeat(auto-fit,minmax(170px,1fr));margin-top:8px;border-top:none;padding-top:4px">'
        f"<div><dt>Källa</dt><dd style='font-family:var(--sa-font-sans)'>{source}</dd></div>"
        f"<div><dt>Period</dt><dd style='font-family:var(--sa-font-sans)'>{period}</dd></div>"
        f"<div><dt>Population</dt><dd style='font-family:var(--sa-font-sans)'>{population}</dd></div>"
        f"<div><dt>Enhet</dt><dd style='font-family:var(--sa-font-sans)'>{unit}</dd></div></dl>",
        unsafe_allow_html=True,
    )


def _years(series: pd.Series) -> str:
    y = pd.to_numeric(series, errors="coerce").dropna().astype(int)
    if len(y) == 0:
        return "saknas"
    return f"{y.min()}" if y.min() == y.max() else f"{y.min()} till och med {y.max()}"


def _section_education(theme: str, sim: pd.DataFrame) -> None:
    render_section_heading(
        "Utbildningsnivå: SCB jämfört med simuleringen",
        "Har den simulerade populationen en rimlig fördelning av utbildningsnivåer?",
        eyebrow="Kalibreringskontroll 1",
    )
    try:
        edu = _load_education()
    except Exception as e:
        safe_warning("Datafilen för utbildningsnivå saknas.", e, context="scb_overlay.load_education")
        return
    code_map = {1: "Grundskola", 2: "Grundskola", 3: "Gymnasium", 4: "Gymnasium", 5: "Högskola kort", 6: "Högskola lång"}
    edu = edu.copy()
    edu["utbildningsnivå"] = pd.to_numeric(edu["utbildningsnivå"], errors="coerce")
    edu["Antal"] = pd.to_numeric(edu["Antal"], errors="coerce")
    edu = edu.dropna(subset=["utbildningsnivå", "Antal"])
    edu["Niva"] = edu["utbildningsnivå"].astype(int).map(code_map)
    edu = edu.dropna(subset=["Niva"])
    scb_counts = edu.groupby("Niva")["Antal"].sum()
    scb_prop = (scb_counts / scb_counts.sum()).to_dict()
    if "education_level" not in sim.columns:
        render_notice("warning", "Simulerad data saknar kolumnen education_level.")
        return
    sim_map = {"grundskola": "Grundskola", "gymnasium": "Gymnasium", "hogskola_kort": "Högskola kort", "hogskola_lang": "Högskola lång"}
    sim_counts = sim["education_level"].dropna().astype(str).value_counts(normalize=True).to_dict()
    sim_prop: dict = {}
    for k, v in sim_counts.items():
        if k in sim_map:
            sim_prop[sim_map[k]] = sim_prop.get(sim_map[k], 0.0) + float(v)
    n_sim = int(sim["education_level"].notna().sum())
    scb_vals = [float(scb_prop.get(c, 0.0)) for c in EDU_CATEGORIES]
    sim_vals = [float(sim_prop.get(c, 0.0)) for c in EDU_CATEGORIES]

    fig = go.Figure()
    fig.add_trace(go.Bar(y=EDU_CATEGORIES, x=scb_vals, orientation="h", name="SCB, observerad",
                         marker_color=get_color("prov_observed", theme), hovertemplate="SCB: %{x:.1%}<extra>%{y}</extra>"))
    fig.add_trace(go.Bar(y=EDU_CATEGORIES, x=sim_vals, orientation="h", name="Simulerad",
                         marker_color=hex_to_rgba(get_color("prov_simulated", theme), 0.85),
                         marker_pattern_shape="/", hovertemplate="Simulerad: %{x:.1%}<extra>%{y}</extra>"))
    apply_chart_theme(fig, theme, height=340, x_title="Andel av populationen")
    fig.update_layout(barmode="group", bargap=0.25)
    fig.update_xaxes(tickformat=".0%", rangemode="tozero")
    fig.update_yaxes(autorange="reversed", showgrid=False)
    c1, c2 = st.columns([1, 1], gap="large")
    with c1:
        render_chart(fig, filename="scb_utbildning", key=f"scb_edu_{theme}",
                     note="Simulerade staplar är mönstrade så att serierna skiljs åt även utan färg.")
    with c2:
        tbl = pd.DataFrame({
            "Nivå": EDU_CATEGORIES,
            "SCB": [fmt_pct(v, 1) for v in scb_vals],
            "Simulerad": [fmt_pct(v, 1) for v in sim_vals],
            "Skillnad": [f"{fmt_num((b - a) * 100, 1)} p.e." for a, b in zip(scb_vals, sim_vals)],
        })
        render_table(tbl, numeric_cols=["SCB", "Simulerad", "Skillnad"], caption="Andel per utbildningsnivå",
                     download_name="scb_utbildning_jamforelse.csv")
    _meta(("observed", "simulated"),
          "SCB UF0506 (Utbildning), egen simulering",
          f"SCB {_years(edu['år'])}; simulerade kohorter med startår mellan 2010 och 2019",
          f"SCB: folkmängd i åldrarna 25, 30, 35, 40, 45 och 50 år, båda könen. Simulerad: {fmt_int(n_sim)} personer i romantisk och arbetsplatsdomän",
          "Andel (procent)")
    st.caption("SUN-nivåerna 1 och 2 slås ihop till grundskola och 3 och 4 till gymnasium. Populationerna har olika åldersstruktur, så skillnaden är en grov kontroll.")


def _section_divorce_age(theme: str) -> None:
    render_section_heading(
        "Nyskilda personer efter ålder och år",
        "Vid vilka åldrar skiljer sig flest, och har mönstret förändrats?",
        eyebrow="Observerad statistik",
    )
    try:
        div = _load_divorce_age()
    except Exception as e:
        safe_warning("Datafilen för skilsmässor efter ålder saknas.", e, context="scb_overlay.load_divorce_age")
        return
    div = div.copy()
    div["år"] = pd.to_numeric(div["år"], errors="coerce")
    div["Antal"] = pd.to_numeric(div["Antal"], errors="coerce")
    div = div.dropna(subset=["ålder", "år", "Antal"])
    sex = st.segmented_control("Kön", ["Båda", "Män", "Kvinnor"], default="Båda", key="scb_sex") or "Båda"
    if sex != "Båda" and "kön" in div.columns:
        div = div[pd.to_numeric(div["kön"], errors="coerce") == (1 if sex == "Män" else 2)]
    agg = div.groupby(["ålder", "år"])["Antal"].sum().reset_index()
    pivot = agg.pivot(index="ålder", columns="år", values="Antal").reindex(AGE_ORDER).fillna(0)
    ylabels = [a.replace("-", " till ") if a != "-19" else "under 20" for a in pivot.index]
    ylabels = [f"{a} år" for a in ylabels]
    fig = go.Figure(
        go.Heatmap(
            z=pivot.values, x=[str(int(c)) for c in pivot.columns], y=ylabels,
            colorscale=[[0.0, get_color("bg_tertiary", theme)], [1.0, get_color("accent", theme)]],
            colorbar={"title": {"text": "Personer", "side": "right"}, "thickness": 12, "outlinewidth": 0},
            text=[[fmt_int(v) for v in row] for row in pivot.values], texttemplate="%{text}",
            textfont={"size": 11}, hovertemplate="Ålder: %{y}<br>År: %{x}<br>Nyskilda: %{text}<extra></extra>",
        )
    )
    apply_chart_theme(fig, theme, height=460, legend="none", x_title="År", y_title="Åldersgrupp",
                      margin={"l": 16, "r": 16, "t": 16, "b": 56})
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showgrid=False)
    render_chart(fig, filename="scb_nyskilda_alder", key=f"scb_hm_{theme}_{sex}",
                 note="Varje cell anger antalet. Mörkare cell betyder fler personer.")
    _meta(("observed",),
          "SCB BE0101 (tabell CivilstandTypPar), civilstånd skild",
          _years(div["år"]),
          f"Hela riket, {sex.lower() if sex != 'Båda' else 'män och kvinnor'}, åldersgrupper upp till 64 år",
          "Antal personer")


def _section_monthly(theme: str) -> None:
    render_section_heading(
        "Giftermål och skilsmässor per månad",
        "Säsongsmönster och förändringar över tid, till exempel under pandemiåren.",
        eyebrow="Observerad statistik",
    )
    try:
        m = _load_monthly()
    except Exception as e:
        safe_warning("Datafilen för månadsstatistik saknas.", e, context="scb_overlay.load_monthly")
        return
    m = m.copy()
    for c in ("år", "månad", "giftermål", "skilsmässor"):
        m[c] = pd.to_numeric(m[c], errors="coerce")
    m = m.dropna(subset=["år", "månad", "giftermål", "skilsmässor"])
    m["datum"] = pd.to_datetime(dict(year=m["år"].astype(int), month=m["månad"].astype(int), day=1))
    m = m.sort_values("datum")
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.12,
                        subplot_titles=["Giftermål per månad", "Skilsmässor per månad"])
    series = [("giftermål", get_color("prov_observed", theme), "solid"), ("skilsmässor", get_color("friendship", theme), "dash")]
    for i, (col, c, dash) in enumerate(series, start=1):
        fig.add_trace(go.Scatter(x=m["datum"], y=m[col], mode="lines+markers", line={"color": c, "width": 2, "dash": dash},
                                 marker={"size": 4}, name=col.capitalize(),
                                 hovertemplate=f"%{{x|%Y-%m}}<br>{col.capitalize()}: %{{y:,.0f}}<extra></extra>"), row=i, col=1)
    apply_chart_theme(fig, theme, height=520, legend="none", margin={"l": 64, "r": 16, "t": 40, "b": 48})
    fig.update_yaxes(title_text="Antal", rangemode="tozero")
    fig.update_xaxes(dtick="M6", tickformat="%Y-%m", row=2, col=1, title_text="Månad")
    for ann in fig.layout.annotations:
        ann.font = {"size": 13, "color": get_color("text_primary", theme)}
    render_chart(fig, filename="scb_manadsstatistik", key=f"scb_month_{theme}",
                 note="Giftermål är tydligt säsongsberoende med toppar på sommaren. Lägre nivåer 2020 och 2021 sammanfaller med pandemin.")
    yearly = m.groupby(m["år"].astype(int))[["giftermål", "skilsmässor"]].sum().reset_index()
    tbl = pd.DataFrame({"År": yearly["år"].astype(str), "Giftermål": [fmt_int(v) for v in yearly["giftermål"]],
                        "Skilsmässor": [fmt_int(v) for v in yearly["skilsmässor"]],
                        "Skilsmässor per 100 giftermål": [fmt_num(100 * s / g, 1) for s, g in zip(yearly["skilsmässor"], yearly["giftermål"])]})
    with st.expander("Årssummor"):
        render_table(tbl, numeric_cols=["Giftermål", "Skilsmässor", "Skilsmässor per 100 giftermål"],
                     note="Kvoten jämför flöden samma år och är inte en andel av äktenskapen som slutar i skilsmässa.",
                     download_name="scb_giftermal_skilsmassor_ar.csv", download_df=yearly)
    _meta(("observed",), "SCB BE0101 (tabell ManadGiftSkilsm)", _years(m["år"]), "Hela riket", "Antal giftermål respektive skilsmässor per månad")


def _section_duration(theme: str) -> None:
    render_section_heading(
        "Äktenskapets medelvaraktighet",
        "Genomsnittlig varaktighet för äktenskap som upplöses, enligt SCB:s tabell.",
        eyebrow="Observerad statistik",
    )
    try:
        dur = _load_duration()
    except Exception as e:
        safe_warning("Datafilen för medelvaraktighet saknas.", e, context="scb_overlay.load_duration")
        return
    d = dur.copy()
    col = "Äktenskapets medelvaraktighet i antal år"
    if col not in d.columns:
        render_notice("warning", "scb_marriage_duration.csv har oväntad kolumnstruktur.")
        return
    d["år"] = pd.to_numeric(d["år"], errors="coerce")
    d[col] = pd.to_numeric(d[col], errors="coerce")
    d = d.dropna(subset=["år", col]).sort_values("år")
    fig = go.Figure(go.Scatter(x=d["år"].astype(int), y=d[col], mode="lines+markers",
                               line={"color": get_color("prov_observed", theme), "width": 2.2}, marker={"size": 7},
                               hovertemplate="År %{x}<br>Medelvaraktighet: %{y:.1f} år<extra></extra>"))
    apply_chart_theme(fig, theme, height=340, legend="none", x_title="År", y_title="Medelvaraktighet (år)")
    fig.update_xaxes(dtick=1)
    lo, hi = float(d[col].min()), float(d[col].max())
    fig.update_yaxes(range=[max(0, lo - 2), hi + 2])
    render_chart(fig, filename="scb_medelvaraktighet", key=f"scb_dur_{theme}",
                 note="Y-axeln börjar inte på noll för att visa förändringen; variationen mellan åren är liten.")
    _meta(("observed",), "SCB BE0101 (tabell AktenskapVaraktighet)", _years(d["år"]),
          "Hela riket, äktenskap som upplösts genom skilsmässa eller dödsfall", "År")
    st.caption(
        "Måttet avser upplösta äktenskap oavsett orsak och är därför betydligt längre än den typiska tiden till skilsmässa. "
        "Det kan inte jämföras direkt med simuleringens Kaplan-Meier-median, som också påverkas av censurering."
    )


def render() -> None:
    theme = current_theme()
    render_page_header(
        "Validering · SCB Aggregatdata",
        SWEDISH_LABELS["nav_scb_overlay"],
        "Observerad statistik från SCB som simuleringen kalibrerats mot, och en jämförelse av utbildningsfördelningen. "
        "Statistiken beskriver hela befolkningen på aggregatnivå.",
        provenance=("observed", "simulated"),
        meta_chips=("SCB Statistikdatabasen", "Hela riket"),
    )
    render_notice(
        "info",
        "God överensstämmelse på aggregatnivå visar att simuleringens nivåer är rimliga. Den visar inte att modellen "
        "förutsäger enskilda relationer korrekt, och skillnader i populationsdefinition gör jämförelserna ungefärliga.",
        title="Aggregat är inte individvalidering",
    )
    try:
        sim = _load_simulated()
    except Exception as e:
        safe_error(SWEDISH_LABELS["scb_error_simulated"], e, context="scb_overlay.load_simulated")
        render_page_footer([SCB_SOURCE_NOTE])
        st.stop()

    _section_education(theme, sim)
    _section_divorce_age(theme)
    _section_monthly(theme)
    _section_duration(theme)

    render_methodology_panel(
        "Om datakällorna",
        """
**Hämtning.** Tabellerna hämtas från SCB Statistikdatabasen via pxweb-API:t med skriptet
scripts/scb_api.py och cachas som CSV-filer under data/raw. Sidan läser endast de cachade filerna.

**Tabeller.** Utbildning: UF0506. Månadsstatistik över giftermål och skilsmässor: BE0101, ManadGiftSkilsm.
Nyskilda efter ålder: BE0101, CivilstandTypPar. Medelvaraktighet: BE0101, AktenskapVaraktighet.

**Användning i projektet.** Aggregaten används för att sätta basnivåer i simuleringen av romantiska
relationer. Ingen individdata från SCB används, och arbetsplats- och vänskapsdomänerna har ingen
motsvarande kalibreringskälla.
""",
    )
    render_page_footer([SCB_SOURCE_NOTE, "Simulerad individdata för jämförelsen av utbildningsnivå"],
                       period="Se varje diagram", model="Ingen modell; beskrivande statistik", confidence="Ej tillämpligt (totalräknad statistik)")


if __name__ == "__main__":
    render()
