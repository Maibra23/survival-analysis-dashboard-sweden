import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import streamlit as st
import plotly.graph_objects as go
from dashboard.components.layout import render_alert_card, render_empty_state, render_plotly_chart_box
from dashboard.components.security import safe_error, safe_warning
from dashboard.components.theme import get_color, get_plotly_template, hex_to_rgba
from scripts.loader import load_all_domains
from models.survival_models import _prepare_domain_df, get_domain_covariates

import numpy as np
import pandas as pd

from models.survival_models import fit_kaplan_meier_by_group, run_log_rank_test


SUBGROUP_VARS = {
    "romantisk": {
        "Regiontyp": "region_type",
        "Samkönat par": "same_sex_couple",
        "Giftesordning": "marriage_order",
        "Utrikes född": "foreign_born_either",
    },
    "arbetsplats": {
        "Sektor": "sector",
        "Företagsstorlek": "company_size",
        "Anställningsform": "contract_type",
    },
    "vanskap": {
        "Geografisk närhet": "geographic_proximity",
        "Hur ni blev vänner": "friendship_origin",
    },
}


DOMAIN_OPTIONS = ["romantisk", "arbetsplats", "vanskap"]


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


@st.cache_data(show_spinner="Förbereder undergrupper...")
def _prepare_subgroup_df(domain: str, group_col: str) -> pd.DataFrame:
    df_all = _load_all()
    df_raw = _filter_domain_raw(df_all, domain).reset_index(drop=True)

    if len(df_raw) == 0:
        raise ValueError(f"Inga rader hittades för domän '{domain}'")
    if group_col not in df_raw.columns:
        raise ValueError(f"Kolumnen '{group_col}' saknas i datan för vald domän.")

    # Canonical survival/covariate frame (stable across dashboard)
    _, _, cox_df = _prepare_domain_df(df_all, domain)
    cox_df = cox_df.reset_index(drop=True)

    if len(cox_df) != len(df_raw):
        raise ValueError(
            "Datafel: antal rader matchar inte mellan förberedd modell-data och rådatan. "
            f"(cox_df={len(cox_df)}, raw={len(df_raw)})"
        )

    merged = cox_df.copy()
    merged[group_col] = df_raw[group_col].astype(str)

    merged = merged.replace([np.inf, -np.inf], np.nan).dropna(
        subset=["duration_months", "event_observed", group_col]
    )
    merged = merged[merged["duration_months"] >= 0]

    return merged.reset_index(drop=True)


def _palette(theme: str) -> list[str]:
    return [
        get_color("romantic", theme),
        get_color("workplace", theme),
        get_color("friendship", theme),
        get_color("accent", theme),
        get_color("success_text", theme),
        get_color("info_text", theme),
        get_color("danger_text", theme),
        get_color("text_secondary", theme),
    ]


def _first_time_at_or_below(values: np.ndarray, times: np.ndarray, threshold: float) -> float:
    if len(values) == 0:
        return float("nan")
    idx = np.where(values <= threshold)[0]
    if len(idx) == 0:
        return float("nan")
    return float(times[int(idx[0])])


def _median_and_ci_months(kmf) -> tuple[float, float, float]:
    median = float(kmf.median_survival_time_) if np.isfinite(kmf.median_survival_time_) else float("nan")

    ci = getattr(kmf, "confidence_interval_survival_function_", None)
    if ci is None or len(ci) == 0:
        return median, float("nan"), float("nan")

    # lifelines returns a DataFrame indexed by time; take first/second column defensively
    times = ci.index.values.astype(float)
    lower = ci.iloc[:, 0].values.astype(float)
    upper = ci.iloc[:, 1].values.astype(float)

    # Median CI approximation:
    # - lower bound of median time: when the UPPER survival crosses 0.5
    # - upper bound of median time: when the LOWER survival crosses 0.5
    median_lower = _first_time_at_or_below(upper, times, 0.5)
    median_upper = _first_time_at_or_below(lower, times, 0.5)
    return median, median_lower, median_upper


def render() -> None:
    theme = st.session_state.get("theme", "light")
    st.markdown("## Undergruppsjämförelse")
    st.caption("Kaplan–Meier per undergrupp med log-rank test.")

    domain = st.selectbox("Välj domän", DOMAIN_OPTIONS)
    group_label = st.selectbox("Jämför efter", list(SUBGROUP_VARS[domain].keys()))
    group_col = SUBGROUP_VARS[domain][group_label]

    # Time horizon slider
    time_max = st.slider(
        "Tidshorisont (månader)",
        min_value=12,
        max_value=360,
        value=240,
        step=12,
        help="Dra för att zooma in på en kortare tidsperiod",
        key="subgroup_time_max",
    )

    try:
        df = _prepare_subgroup_df(domain, group_col)
    except Exception as e:
        safe_error(
            "Kunde inte förbereda undergrupper.",
            e,
            context="subgroup_comparison.prepare_subgroup_df",
        )
        st.stop()

    # Basic edge-case guard: need at least 2 groups
    groups = df[group_col].unique().tolist()
    if len(groups) < 2:
        render_empty_state(
            "För få grupper",
            "Det finns bara en grupp i vald uppdelning — välj en annan jämförelsevariabel.",
        )
        st.stop()

    # Fit KM per group
    try:
        with st.spinner("Anpassar överlevnadsmodell..."):
            km_by_group = fit_kaplan_meier_by_group(
                df=df,
                duration_col="duration_months",
                event_col="event_observed",
                group_col=group_col,
            )
    except Exception as e:
        safe_error(
            "Kunde inte anpassa Kaplan-Meier per grupp.",
            e,
            context="subgroup_comparison.fit_km_by_group",
        )
        st.stop()

    template = get_plotly_template(theme)
    fig = go.Figure()
    palette = _palette(theme)
    ci_opacity = 0.12 if theme == "dark" else 0.08

    # Keep stable ordering (fit_kaplan_meier_by_group uses unique order)
    group_names = list(km_by_group.keys())

    for i, g in enumerate(group_names):
        kmf = km_by_group[g]
        color = palette[i % len(palette)]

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
                name=str(g),
                line={"color": color, "width": 2},
                hovertemplate="Grupp: %{fullData.name}<br>Tid: %{x:.0f} mån<br>S(t): %{y:.3f}<extra></extra>",
            )
        )

    fig.update_layout(
        **template,
        title="Överlevnad per undergrupp",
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
        caption="Skuggade band visar osäkerhetsmarginal per grupp.",
        filename="undergrupp_km",
        theme=theme,
    )

    # Summary table: Grupp | N | Median (man) | 95% KI
    st.subheader("Sammanfattning")
    table_rows = []

    for g in group_names:
        kmf = km_by_group[g]
        n = int((df[group_col] == g).sum())
        median, med_lo, med_hi = _median_and_ci_months(kmf)

        ki = "—"
        if np.isfinite(med_lo) and np.isfinite(med_hi):
            ki = f"{med_lo:.0f}–{med_hi:.0f}"

        table_rows.append(
            {
                "Grupp": str(g),
                "N": f"{n:,}",
                "Median (mån)": f"{median:.0f}" if np.isfinite(median) else "—",
                "95% KI": ki,
            }
        )

    st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

    # CSV download
    csv_data = pd.DataFrame(table_rows).to_csv(index=False).encode("utf-8")
    st.download_button(
        "Ladda ner som CSV",
        csv_data,
        file_name="undergrupp_jamforelse.csv",
        mime="text/csv",
    )

    # Log-rank test and interpretation
    try:
        with st.spinner("Beräknar log-rank test..."):
            lr = run_log_rank_test(
                df=df,
                duration_col="duration_months",
                event_col="event_observed",
                group_col=group_col,
            )
            p_value = float(lr["p_value"])
    except Exception as e:
        safe_warning(
            "Kunde inte beräkna log-rank test.",
            e,
            context="subgroup_comparison.log_rank",
        )
        st.stop()

    st.markdown(f"Log-rank p-värde: {p_value:.4f}")

    # Median difference: align with the two groups that run_log_rank_test uses (first two unique values)
    raw_unique = df[group_col].unique().tolist()
    g1 = str(raw_unique[0])
    g2 = str(raw_unique[1])
    m1 = km_by_group.get(g1).median_survival_time_ if g1 in km_by_group else float("nan")
    m2 = km_by_group.get(g2).median_survival_time_ if g2 in km_by_group else float("nan")
    if np.isfinite(m1) and np.isfinite(m2):
        st.markdown(f"Skillnad i median överlevnad: {abs(m2 - m1):.0f} månader")
    else:
        st.markdown("Skillnad i median överlevnad: —")

    if p_value < 0.05:
        render_alert_card("success", "Signifikans", "p < 0,05 — skillnaden i kurvorna är statistiskt säkerställd (gruppnivå).")
    else:
        render_alert_card("info", "Signifikans", "p ≥ 0,05 — ingen säkerställd skillnad i detta test.")

    with st.expander("Vad är log-rank-testet?"):
        st.markdown("""
**Vad mäter vi?**

Log-rank-testet jämför överlevnadskurvor mellan grupper för att avgöra
om skillnaderna är statistiskt säkerställda eller bara beror på slumpen.

**Så tolkar du p-värdet:**
- **p < 0.05:** Skillnaden är statistiskt signifikant — det är osannolikt att
  den beror på slumpen
- **p >= 0.05:** Vi kan inte säkerställa att det finns en verklig skillnad

**Bra att veta:**
- Ett lågt p-värde betyder inte automatiskt att skillnaden är stor eller viktig
- Stora datamängder kan ge signifikanta skillnader som i praktiken är små
- Titta alltid på kurvorna också, inte bara på p-värdet

**Exempel:**
Om p = 0.01 för jämförelse mellan storstad och landsbygd betyder det att
skillnaden i överlevnadskurvor är osannolik att bero på slumpen (endast 1% chans).
        """)
