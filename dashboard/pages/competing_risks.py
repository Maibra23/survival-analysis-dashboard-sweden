"""Konkurrerande risker: Aalen-Johansen cumulative incidence per cause of ending.

Each cause's CIF is the probability of ending by that cause before time t,
accounting for the fact that other causes can end the relationship first.
The probability of remaining event free is 1 minus the sum of all CIFs.
Cause-specific Cox hazard ratios are shown as a forest plot.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config.constants import SWEDISH_LABELS
from config.ui_constants import COVARIATE_LABELS, DOMAIN_CONFIG, MODEL_LABELS, SIMULATED_PERIOD_NOTE
from dashboard.components.charts import DASH_CYCLE, CurveSeries, apply_chart_theme, curve_figure, forest_figure
from dashboard.components.formatting import fmt_hr, fmt_int, fmt_interval, fmt_num, fmt_p, fmt_pct
from dashboard.components.layout import (
    render_chart,
    render_empty_state,
    render_filter_bar,
    render_methodology_panel,
    render_notice,
    render_page_footer,
    render_page_header,
    render_section_heading,
    render_table,
)
from dashboard.components.security import safe_error, safe_warning
from dashboard.components.theme import current_theme, get_color, hex_to_rgba
from models.competing_risks import compute_all_cifs, fit_cause_specific_cox
from models.derived_metrics import cif_at, event_free_curve
from models.survival_models import get_domain_covariates
from scripts.features import engineer_features
from scripts.loader import load_all_domains

DOMAIN_OPTIONS = ["romantisk", "arbetsplats", "vanskap"]

DOMAIN_CONTEXT_PHRASE = {
    "romantisk": "romantiska relationer",
    "arbetsplats": "anställningar",
    "vanskap": "vänskaper",
}

# Human-readable Swedish labels for simulated event_type codes (legend, tables, hover).
CAUSE_LABELS: dict[str, str] = {
    "skilsmassa": "Skilsmässa",
    "dodsfall": "Dödsfall",
    "emigration": "Emigration",
    "separation": "Separation",
    "converted_to_marriage": "Övergång till äktenskap",
    "egen_uppsagning": "Egen uppsägning",
    "arbetsgivare_uppsagning": "Arbetsgivarens uppsägning",
    "pension": "Pension",
    "sjukskrivning": "Sjukskrivning",
    "foraldraledighet": "Föräldraledighet",
    "visstid_utgang": "Visstidsanställning upphör",
    "distance_drift": "Geografisk distansering",
    "conflict": "Konflikt",
    "life_transition": "Livssituationsförändring",
    "censored": "Censurerad",
}

CAUSE_DEFINITIONS: dict[str, str] = {
    "skilsmassa": "Äktenskapet upplöses genom skilsmässa.",
    "dodsfall": "Relationen upphör genom att en partner avlider.",
    "emigration": "En partner flyttar från Sverige och relationen upphör i registret.",
    "separation": "Samboförhållandet upphör genom separation.",
    "converted_to_marriage": "Samboparet gifter sig. Samboskapet slutar, men relationen fortsätter som äktenskap.",
    "egen_uppsagning": "Den anställda säger själv upp sig.",
    "arbetsgivare_uppsagning": "Arbetsgivaren avslutar anställningen.",
    "pension": "Anställningen avslutas vid pensionering.",
    "sjukskrivning": "Anställningen avslutas efter långvarig sjukfrånvaro.",
    "foraldraledighet": "Anställningen avslutas i samband med föräldraledighet.",
    "visstid_utgang": "En tidsbegränsad anställning når sitt slutdatum.",
    "distance_drift": "Kontakten upphör efter att vännerna flyttat isär.",
    "conflict": "Vänskapen upphör efter en konflikt.",
    "life_transition": "Vänskapen upphör vid en förändrad livssituation, till exempel nytt jobb eller familj.",
}


def _filter_domain_raw(df_all: pd.DataFrame, domain: str) -> pd.DataFrame:
    if domain == "romantisk":
        mask = df_all["relationship_type"].astype(str).str.startswith("romantisk_")
    elif domain == "arbetsplats":
        mask = df_all["relationship_type"] == "arbetsplats"
    elif domain == "vanskap":
        mask = df_all["relationship_type"] == "vanskap"
    else:
        raise ValueError(f"Okänd domän: {domain}")
    return df_all.loc[mask].copy()


@st.cache_data(show_spinner="Laddar data...")
def _load_all() -> pd.DataFrame:
    return load_all_domains()


def _map_to_canonical_covariates(enriched_df: pd.DataFrame, domain: str) -> pd.DataFrame:
    """Map engineered feature columns to canonical covariate names.

    Mirrors survival_models._prepare_domain_df so the competing risks analysis
    uses the same canonical column names.
    """
    result = pd.DataFrame()
    result["duration_months"] = enriched_df["duration_months"]
    result["event_type"] = enriched_df["event_type"]

    if domain == "romantisk":
        result["age_at_marriage"] = enriched_df["age_at_marriage"]
        if "education_mismatch" in enriched_df.columns:
            result["education_mismatch"] = enriched_df["education_mismatch"].astype(int)
        else:
            result["education_mismatch"] = (enriched_df["income_ratio"] < 0.67).astype(int)
        result["has_children"] = enriched_df["has_children"]
        result["same_sex_couple"] = enriched_df["same_sex_couple"]
        result["foreign_born_either"] = enriched_df["foreign_born_either"]
        if "region_type_storstadsomrade" in enriched_df.columns:
            result["region_storstadsomrade"] = enriched_df["region_type_storstadsomrade"]
        else:
            result["region_storstadsomrade"] = 0
        result["marriage_order_2plus"] = (enriched_df["marriage_order"] >= 2).astype(int)

    elif domain == "arbetsplats":
        if "sector_privat" in enriched_df.columns:
            result["sector_privat"] = enriched_df["sector_privat"]
        else:
            result["sector_privat"] = 0
        result["age_at_start"] = enriched_df["age_at_start"]
        hogskola_kort = enriched_df.get("education_level_hogskola_kort", 0)
        hogskola_lang = enriched_df.get("education_level_hogskola_lang", 0)
        if isinstance(hogskola_kort, int):
            hogskola_kort = pd.Series([hogskola_kort] * len(enriched_df))
        if isinstance(hogskola_lang, int):
            hogskola_lang = pd.Series([hogskola_lang] * len(enriched_df))
        result["education_hogskola"] = ((hogskola_kort == 1) | (hogskola_lang == 1)).astype(int)
        if "company_size_storforetag" in enriched_df.columns:
            result["company_storforetag"] = enriched_df["company_size_storforetag"]
        else:
            result["company_storforetag"] = 0
        result["foreign_born"] = enriched_df["foreign_born"]
        if "contract_type_visstid" in enriched_df.columns:
            result["contract_visstid"] = enriched_df["contract_type_visstid"]
        else:
            result["contract_visstid"] = 0

    elif domain == "vanskap":
        samma_kommun = enriched_df.get("geographic_proximity_samma_kommun", 0)
        samma_lan = enriched_df.get("geographic_proximity_samma_lan", 0)
        if isinstance(samma_kommun, int):
            samma_kommun = pd.Series([samma_kommun] * len(enriched_df))
        if isinstance(samma_lan, int):
            samma_lan = pd.Series([samma_lan] * len(enriched_df))
        result["geographic_annat_lan"] = (1 - samma_kommun - samma_lan).clip(lower=0).astype(int)
        result["contact_frequency"] = enriched_df["contact_frequency"]
        if "friendship_origin_foreningsliv" in enriched_df.columns:
            result["origin_foreningsliv"] = enriched_df["friendship_origin_foreningsliv"]
        else:
            result["origin_foreningsliv"] = 0
        result["age_at_formation"] = enriched_df["age_at_formation"]

    return result.reset_index(drop=True)


@st.cache_data(show_spinner="Förbereder data för konkurrerande risker...")
def _prepare_competing_risks_df(domain: str) -> pd.DataFrame:
    df_all = _load_all()
    df_raw = _filter_domain_raw(df_all, domain).reset_index(drop=True)
    if len(df_raw) == 0:
        raise ValueError(f"Inga rader hittades för domän '{domain}'")
    if "event_type" not in df_raw.columns:
        raise ValueError("Kolumnen 'event_type' saknas i datan")
    covariates = get_domain_covariates(domain)
    enriched_df, _ = engineer_features(df_raw)
    result = _map_to_canonical_covariates(enriched_df, domain)
    needed = ["duration_months", "event_type"] + list(covariates)
    missing = [c for c in needed if c not in result.columns]
    if missing:
        raise ValueError(f"Saknade kolumner efter feature engineering: {missing}")
    result = result[needed].copy()
    result = result.replace([np.inf, -np.inf], np.nan).dropna(subset=["duration_months", "event_type"])
    result = result[result["duration_months"] >= 0]
    if len(result) == 0:
        raise ValueError("Data saknar giltiga varaktigheter efter rensning.")
    return result.reset_index(drop=True)


@st.cache_data(show_spinner="Beräknar kumulativa incidenser...")
def _cifs(domain: str) -> dict:
    return compute_all_cifs(_prepare_competing_risks_df(domain), "duration_months", "event_type")


@st.cache_resource(show_spinner="Anpassar orsaksspecifik modell...")
def _cause_cox(domain: str, cause: str):
    return fit_cause_specific_cox(
        df=_prepare_competing_risks_df(domain), duration_col="duration_months", event_type_col="event_type",
        covariate_cols=get_domain_covariates(domain), cause=cause,
    )


def _cif_at_months(cif_df: pd.DataFrame, months: float) -> float:
    if cif_df is None or len(cif_df) == 0:
        return float("nan")
    return cif_at(cif_df, months)["cumulative_incidence"]


def _cause_display_name(cause: str) -> str:
    key = str(cause).strip()
    if key in CAUSE_LABELS:
        return CAUSE_LABELS[key]
    return key.replace("_", " ")


def _cause_palette(theme: str) -> list[str]:
    tokens = ["romantic", "series_extra_1", "workplace", "series_extra_2", "friendship", "series_extra_3", "series_neutral"]
    return [get_color(t, theme) for t in tokens]


def _composition_bar(values: list, labels: list, colors: list, theme: str, months: int) -> go.Figure:
    fig = go.Figure()
    for i, (v, lbl, c) in enumerate(zip(values, labels, colors)):
        last = i == len(values) - 1
        fig.add_trace(
            go.Bar(x=[v], y=[""], orientation="h", name=lbl, marker_color=c, hovertemplate=f"{lbl}: %{{x:.1%}}<extra></extra>",
                   text=[fmt_pct(v)] if v >= 0.06 else None, textposition="inside", insidetextanchor="middle",
                   textfont={"color": get_color("text_primary", theme) if last else "white", "size": 12})
        )
    apply_chart_theme(fig, theme, height=170, legend="top", margin={"l": 8, "r": 8, "t": 56, "b": 36},
                      x_title=f"Fördelning vid {months} månader")
    fig.update_layout(barmode="stack", bargap=0.2, legend_traceorder="normal")
    fig.update_xaxes(range=[0, 1], tickformat=".0%")
    fig.update_yaxes(showticklabels=False, showline=False, ticks="")
    return fig


def render() -> None:
    theme = current_theme()
    render_page_header(
        eyebrow="Analys · Konkurrerande risker",
        title=SWEDISH_LABELS["nav_competing_risks"],
        subtitle=(
            "En relation kan avslutas på flera sätt, och det som inträffar först utesluter de andra. "
            "Kumulativ incidens anger sannolikheten att ha avslutats av en viss orsak före en given tid."
        ),
        provenance=("simulated", "model"),
        meta_chips=("Aalen-Johansen", "Orsaksspecifik Cox", "95 % KI"),
    )

    c1, c2 = render_filter_bar([2, 3])
    with c1:
        domain = st.selectbox(SWEDISH_LABELS["select_domain"], DOMAIN_OPTIONS,
                              format_func=lambda d: DOMAIN_CONFIG[d]["label"], key="cr_domain")
    with c2:
        time_point = st.slider(
            "Vald tidpunkt (månader)", min_value=6, max_value=240, value=60, step=6, key="cr_time_point",
            help="Styr sammanfattningen och fördelningen nedan.",
        )

    try:
        df = _prepare_competing_risks_df(domain)
        cifs = _cifs(domain)
    except Exception as e:
        safe_error(SWEDISH_LABELS["error_competing_prepare"], e, context="competing_risks.prepare_data")
        render_page_footer([SWEDISH_LABELS["data_source"]])
        st.stop()

    if not cifs:
        render_empty_state(SWEDISH_LABELS["competing_empty_causes_title"], SWEDISH_LABELS["competing_empty_causes_guidance"])
        render_page_footer([SWEDISH_LABELS["data_source"]])
        st.stop()

    causes = sorted(list(cifs.keys()), key=str)
    palette = _cause_palette(theme)
    color_of = {c: palette[i % len(palette)] for i, c in enumerate(causes)}
    dash_of = {c: DASH_CYCLE[i % len(DASH_CYCLE)] for i, c in enumerate(causes)}

    # --- Event definitions -------------------------------------------------
    counts = df["event_type"].value_counts()
    n_total = len(df)
    n_events = int((df["event_type"] != "censored").sum())
    def_rows = [
        {
            "Orsak": _cause_display_name(c),
            "Definition": CAUSE_DEFINITIONS.get(c, "Händelsetyp i den simulerade datan."),
            "Händelser": fmt_int(counts.get(c, 0)),
            "Andel av händelser": fmt_pct(counts.get(c, 0) / n_events if n_events else np.nan, 1),
        }
        for c in causes
    ]
    with st.expander(f"Händelsedefinitioner ({len(causes)} orsaker, {fmt_int(n_events)} händelser, {fmt_int(n_total - n_events)} censurerade)"):
        render_table(pd.DataFrame(def_rows), numeric_cols=["Händelser", "Andel av händelser"],
                     swatches={_cause_display_name(c): color_of[c] for c in causes}, swatch_col="Orsak")

    # --- Main CIF figure ---------------------------------------------------
    show_free = st.toggle("Visa sannolikhet att vara händelsefri", value=False, key="cr_show_free")
    series = [
        CurveSeries(
            _cause_display_name(c), cifs[c]["time"].values, cifs[c]["cumulative_incidence"].values, color_of[c],
            lower=cifs[c]["ci_lower"].values, upper=cifs[c]["ci_upper"].values, dash=dash_of[c], shape="hv",
        )
        for c in causes
    ]
    grid = np.linspace(0, 240, 241)
    free = event_free_curve(cifs, grid)
    if show_free:
        series.append(CurveSeries("Händelsefri (ingen orsak)", free["time"].values, free["event_free"].values,
                                  get_color("text_primary", theme), dash="solid", width=1.6))
    fig = curve_figure(series, theme, height=480, x_title="Tid sedan relationens start (månader)",
                       y_title="Kumulativ incidens", y_range=[0, 1.02 if show_free else None] if show_free else None,
                       x_range=[0, 240])
    if not show_free:
        fig.update_yaxes(rangemode="tozero")
    fig.add_vline(x=time_point, line_dash="dot", line_color=get_color("text_tertiary", theme), line_width=1)
    render_chart(
        fig,
        title=f"Kumulativ incidens per orsak, {DOMAIN_CONFIG[domain]['label'].lower()}",
        subtitle="Varje kurva är sannolikheten att ha avslutats av just den orsaken före tiden t. Skuggat band: 95 % KI.",
        note="Summan av alla kurvor plus sannolikheten att vara händelsefri är 1 vid varje tidpunkt.",
        source="simulerad individdata, egna beräkningar",
        filename="kumulativ_incidens",
        key=f"cr_cif_{theme}_{domain}_{show_free}_{time_point}",
    )

    render_notice(
        "info",
        "En Kaplan-Meier-kurva per orsak, där övriga orsaker behandlas som censurering, överskattar sannolikheten "
        "för orsaken, eftersom den räknar som om de andra orsakerna inte kunde inträffa. Kumulativ incidens undviker det.",
        title="Skillnad mot orsaksspecifik Kaplan-Meier",
    )

    # --- Selected time summary --------------------------------------------
    render_section_heading(
        f"Läget efter {time_point} månader ({fmt_num(time_point / 12, 1)} år)",
        "Sannolikhet för varje orsak och för att relationen fortfarande pågår.",
        eyebrow="Vald tidpunkt",
    )
    at_rows, values, labels, colors = [], [], [], []
    for c in causes:
        r = cif_at(cifs[c], float(time_point))
        at_rows.append({"cause": c, **r})
        values.append(r["cumulative_incidence"])
        labels.append(_cause_display_name(c))
        colors.append(color_of[c])
    free_t = float(1.0 - sum(values))
    values.append(max(free_t, 0.0))
    labels.append("Händelsefri")
    colors.append(hex_to_rgba(get_color("text_tertiary", theme), 0.35))
    render_chart(_composition_bar(values, labels, colors, theme, time_point), filename="fordelning_vald_tidpunkt",
                 key=f"cr_bar_{theme}_{domain}_{time_point}")
    tbl = pd.DataFrame(
        {
            SWEDISH_LABELS["col_cause"]: [_cause_display_name(r["cause"]) for r in at_rows] + ["Händelsefri"],
            "Sannolikhet": [fmt_pct(r["cumulative_incidence"], 1) for r in at_rows] + [fmt_pct(free_t, 1)],
            "95 % KI": [fmt_interval(r["ci_lower"], r["ci_upper"], kind="pct", decimals=1) for r in at_rows] + ["ej beräknat"],
        }
    )
    export = pd.DataFrame(at_rows).assign(time_months=time_point)
    render_table(
        tbl, numeric_cols=["Sannolikhet", "95 % KI"], caption=f"Kumulativ incidens vid {time_point} månader",
        note="Händelsefri beräknas som 1 minus summan av orsakernas kumulativa incidens. Intervallen är punktvisa och linjära (normalapproximation).",
        swatches={**{_cause_display_name(c): color_of[c] for c in causes}}, swatch_col=SWEDISH_LABELS["col_cause"],
        download_name=SWEDISH_LABELS["competing_download_cif"], download_df=export,
    )

    # --- Cause-specific hazard ratios -------------------------------------
    render_section_heading(
        "Riskfaktorer per orsak",
        "Orsaksspecifika riskkvoter från en Cox-modell där övriga orsaker behandlas som censurering.",
        eyebrow="Orsaksspecifik Cox",
    )
    by_freq = sorted(causes, key=lambda c: -int(counts.get(c, 0)))
    selected_cause = st.selectbox(SWEDISH_LABELS["competing_select_cause"], by_freq, format_func=_cause_display_name,
                                  key=f"cr_cause_{domain}", help="Sorterat efter antal händelser.")
    try:
        cox = _cause_cox(domain, selected_cause)
    except Exception as e:
        safe_warning(SWEDISH_LABELS["warning_cox_cause"], e, context="competing_risks.fit_cause_specific_cox")
        render_page_footer([SWEDISH_LABELS["data_source"]])
        st.stop()

    summary = cox.summary.copy()
    if "exp(coef)" not in summary.columns:
        render_notice("danger", SWEDISH_LABELS["error_cox_column"])
        render_page_footer([SWEDISH_LABELS["data_source"]])
        st.stop()
    hr_df = pd.DataFrame(
        {
            "covariate": summary.index.astype(str),
            "hr": summary["exp(coef)"].astype(float).values,
            "lo": summary["exp(coef) lower 95%"].astype(float).values,
            "hi": summary["exp(coef) upper 95%"].astype(float).values,
            "p": summary["p"].astype(float).values,
        }
    ).replace([np.inf, -np.inf], np.nan).dropna(subset=["hr"])
    hr_df["label"] = hr_df["covariate"].map(lambda c: COVARIATE_LABELS.get(c, c))
    # Degenerate estimates (a covariate that never co-occurs with the cause) have no usable interval.
    hr_df["estimable"] = (hr_df["hr"] > 1e-3) & (hr_df["hr"] < 1e3) & np.isfinite(hr_df["lo"]) & np.isfinite(hr_df["hi"]) & (hr_df["hi"] / hr_df["lo"].clip(lower=1e-12) < 1e4)
    hr_df = hr_df.assign(_abs=np.abs(np.log(hr_df["hr"].clip(lower=1e-12)))).sort_values("_abs", ascending=False).drop(columns="_abs")

    fl, fr = st.columns([1, 1], gap="large")
    with fl:
        plot_df = hr_df[hr_df["estimable"]]
        fig_hr = forest_figure(plot_df["label"], plot_df["hr"], plot_df["lo"], plot_df["hi"], theme,
                               x_title="Orsaksspecifik riskkvot (log-skala)", color=color_of[selected_cause])
        render_chart(
            fig_hr, title=f"Riskkvoter för {_cause_display_name(selected_cause).lower()}",
            note="Riskkvot över 1: högre risk för just denna orsak. Under 1: lägre. Linjen vid 1 betyder ingen skillnad.",
            filename="orsaksspecifik_hr", key=f"cr_hr_{theme}_{domain}_{selected_cause}",
        )
    with fr:
        tbl = pd.DataFrame(
            {
                "Faktor": hr_df["label"],
                "Riskkvot": [fmt_hr(v) if ok else "ej skattbar" for v, ok in zip(hr_df["hr"], hr_df["estimable"])],
                "95 % KI": [fmt_interval(a, b) if ok else "ej skattbar" for a, b, ok in zip(hr_df["lo"], hr_df["hi"], hr_df["estimable"])],
                "p": [fmt_p(v) for v in hr_df["p"]],
            }
        )
        n_bad = int((~hr_df["estimable"]).sum())
        render_table(tbl, numeric_cols=["Riskkvot", "95 % KI", "p"], caption="Orsaksspecifika riskkvoter",
                     note=("Ej skattbar: kovariaten förekommer i praktiken inte tillsammans med orsaken, så riskkvoten saknar "
                           "meningsfullt intervall och visas inte i diagrammet.") if n_bad else "",
                     download_name=f"orsaksspecifik_hr_{selected_cause}.csv", download_df=hr_df)
    st.caption(
        f"En orsaksspecifik riskkvot beskriver effekten på risken för {_cause_display_name(selected_cause).lower()} bland "
        f"{DOMAIN_CONTEXT_PHRASE[domain]} som ännu inte avslutats. Den kan inte direkt översättas till kumulativ incidens, "
        "eftersom faktorn också kan påverka de konkurrerande orsakerna."
    )

    render_methodology_panel(
        "Metod och tolkning",
        """
**Aalen-Johansen.** Kumulativ incidens för orsak k vid tiden t är summan över händelsetider av
sannolikheten att fortfarande vara händelsefri strax före tiden, multiplicerad med den orsaksspecifika
risken vid tiden. Den totala överlevnaden skattas med Kaplan-Meier där alla orsaker räknas som händelser.

**Konfidensintervall** bygger på en variansapproximation och linjära gränser (normalapproximation),
avgränsade till värden mellan 0 och 1.

**Orsaksspecifik Cox** skattar effekten på risken för en orsak bland dem som fortfarande är i risk.
Det är rätt mått för etiologiska frågor (vad driver orsaken), medan kumulativ incidens svarar på frågor
om sannolikhet (hur många avslutas av orsaken).

**Händelsedefinitioner** kommer från simuleringen. Övergång från samboskap till äktenskap räknas som ett
avslut av samboskapet trots att relationen fortsätter. Data är simulerade.
""",
    )

    render_page_footer(
        [SWEDISH_LABELS["data_source"]],
        period=SIMULATED_PERIOD_NOTE,
        observations=f"{fmt_int(n_total)} relationer, {fmt_int(n_events)} händelser",
        model=f"{MODEL_LABELS['aj']}; {MODEL_LABELS['cs_cox']}",
    )
