import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import streamlit as st
import plotly.graph_objects as go
from dashboard.components.theme import get_color, get_plotly_template, hex_to_rgba
from scripts.loader import load_all_domains
from models.survival_models import _prepare_domain_df, get_domain_covariates

import numpy as np
import pandas as pd

from models.competing_risks import compute_all_cifs, fit_cause_specific_cox
from scripts.features import engineer_features


DOMAIN_OPTIONS = ["romantisk", "arbetsplats", "vanskap"]


COVARIATE_LABELS = {
    "age_at_marriage": "Alder vid giftermalet",
    "education_mismatch": "Liknande utbildning",
    "has_children": "Har barn",
    "same_sex_couple": "Samkonat par",
    "foreign_born_either": "Utlandsfod (nagon)",
    "region_storstadsomrade": "Storstadsomrade",
    "marriage_order_2plus": "Gift 2+ ganger",
    "sector_privat": "Privat sektor",
    "age_at_start": "Alder vid start",
    "education_hogskola": "Hogskoleutbildad",
    "company_storforetag": "Storforetag",
    "foreign_born": "Utlandsfod",
    "contract_visstid": "Visstidsanstallning",
    "geographic_annat_lan": "Annat lan",
    "contact_frequency": "Kontaktfrekvens",
    "origin_foreningsliv": "Foreningsliv",
    "age_at_formation": "Alder vid start",
}


def _filter_domain_raw(df_all: pd.DataFrame, domain: str) -> pd.DataFrame:
    if domain == "romantisk":
        mask = df_all["relationship_type"].astype(str).str.startswith("romantisk_")
    elif domain == "arbetsplats":
        mask = df_all["relationship_type"] == "arbetsplats"
    elif domain == "vanskap":
        mask = df_all["relationship_type"] == "vanskap"
    else:
        raise ValueError(f"Okand doman: {domain}")
    return df_all.loc[mask].copy()


@st.cache_data(show_spinner="Laddar data...")
def _load_all() -> pd.DataFrame:
    return load_all_domains()


@st.cache_data(show_spinner="Forbereder data for konkurrerande risker...")
def _prepare_competing_risks_df(domain: str) -> pd.DataFrame:
    df_all = _load_all()
    df_raw = _filter_domain_raw(df_all, domain).reset_index(drop=True)

    if len(df_raw) == 0:
        raise ValueError(f"Inga rader hittades for doman '{domain}'")
    if "event_type" not in df_raw.columns:
        raise ValueError("Kolumnen 'event_type' saknas i datan")

    # Get the canonical covariates as used across the dashboard.
    covariates = get_domain_covariates(domain)

    # Engineer features on the same raw subset to ensure event_type remains available.
    enriched_df, _ = engineer_features(df_raw)

    # Ensure required columns exist
    needed = ["duration_months", "event_type"] + list(covariates)
    missing = [c for c in needed if c not in enriched_df.columns]
    if missing:
        raise ValueError(f"Saknade kolumner efter feature engineering: {missing}")

    result = enriched_df[needed].copy()

    # Basic sanity: durations must be finite and non-negative
    result = result.replace([np.inf, -np.inf], np.nan).dropna(subset=["duration_months", "event_type"])
    result = result[result["duration_months"] >= 0]
    if len(result) == 0:
        raise ValueError("Data saknar giltiga varaktigheter efter rensning.")

    return result.reset_index(drop=True)


def _cif_at_months(cif_df: pd.DataFrame, months: float) -> float:
    if cif_df is None or len(cif_df) == 0:
        return float("nan")
    x = np.asarray(cif_df["time"].values, dtype=float)
    y = np.asarray(cif_df["cumulative_incidence"].values, dtype=float)
    if len(x) == 0:
        return float("nan")
    # Guard: times may not be strictly increasing if upstream changes; sort defensively.
    order = np.argsort(x)
    x = x[order]
    y = y[order]
    return float(np.interp(months, x, y, left=y[0], right=y[-1]))


def _cause_display_name(cause: str) -> str:
    # Keep Swedish-like tokens; just make it a bit more readable if underscores exist.
    return str(cause).replace("_", " ")


def _cause_palette(theme: str) -> list[str]:
    # Avoid hardcoded hex: use theme tokens that already exist.
    # For competing causes we cycle through a small stable set.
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


def render() -> None:
    theme = st.session_state.get("theme", "light")
    st.title("Konkurrerande risker")

    domain = st.selectbox("Valj doman", DOMAIN_OPTIONS)

    try:
        df = _prepare_competing_risks_df(domain)
    except Exception as e:
        st.error(f"Kunde inte forbereda data: {e}")
        st.stop()

    # --- Visual 9/Stacked CIF chart ---
    try:
        with st.spinner("Beraknar kumulativa incidenser..."):
            cifs = compute_all_cifs(df, "duration_months", "event_type")
    except Exception as e:
        st.error(f"Kunde inte berakna kumulativa incidenser: {e}")
        st.stop()

    if not cifs:
        st.info("Inga konkurrerande orsaker hittades i datan for vald doman.")
        st.stop()

    template = get_plotly_template(theme)
    fig = go.Figure()

    causes = sorted(list(cifs.keys()), key=str)
    palette = _cause_palette(theme)
    ci_opacity = 0.22 if theme == "dark" else 0.16

    for i, cause in enumerate(causes):
        cif_df = cifs[cause]
        color = palette[i % len(palette)]

        fig.add_trace(
            go.Scatter(
                x=cif_df["time"],
                y=cif_df["cumulative_incidence"],
                mode="lines",
                name=_cause_display_name(cause),
                stackgroup="one",
                line={"color": color, "width": 1.5},
                fillcolor=hex_to_rgba(color, ci_opacity),
                hovertemplate=(
                    "Orsak: %{fullData.name}<br>"
                    "Tid: %{x:.0f} man<br>"
                    "CIF: %{y:.3f}<extra></extra>"
                ),
            )
        )

    fig.update_layout(
        **template,
        xaxis_title="Tid (manader)",
        yaxis_title="Kumulativ incidens (CIF)",
        yaxis_range=[0, 1.05],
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
                "filename": "kumulativ_incidens",
                "height": 600,
                "width": 1000,
                "scale": 2,
            }
        },
    )

    with st.expander("Vad ar konkurrerande risker?"):
        st.markdown("""
**Kumulativ incidensfunktion (CIF)**

Konkurrerande risker uppstar nar en relation kan avslutas av flera olika orsaker,
och forekommen av en orsak forhindrar observation av de andra.

**Varfor inte vanlig Kaplan-Meier?**
- KM behandlar alla andra orsaker som censurering
- Detta overskattar risken for varje enskild orsak
- CIF ger en korrekt bild av den verkliga risken

**Tolkning av diagrammet:**
- Varje faergomrade representerar en orsak
- Y-axeln visar den kumulativa sannolikheten
- Summan av alla CIF kan aldrig overstiga 1
- Staplad yta visar total risk for nagot slags avslut

**Orsaksspecifik Cox-modell:**
- Analyserar riskfaktorer for en specifik orsak
- Behandlar andra orsaker som censurering
- HR > 1: Okad risk for denna specifika orsak
- HR < 1: Minskad risk (skyddande faktor)

**Exempel:**
Om CIF for "konflikt" ar 0.15 vid 5 ar, innebar det att 15% av alla relationer
forvontas avslutas pa grund av konflikt inom 5 ar, med hansyn tagen till
att de ocksa kan avslutas av andra orsaker.

**Begronsningar:**
- Krover tillrackligt manga observationer per orsak
- Antar oberoende censurering
- Sallsynta orsaker kan ha breda konfidensintervall
        """)

    # --- Visual 7: CIF summary table ---
    st.subheader("Sammanfattning")
    rows = []
    for cause in causes:
        cif_df = cifs[cause]
        cif_5y = _cif_at_months(cif_df, 60.0)
        cif_10y = _cif_at_months(cif_df, 120.0)
        rows.append(
            {
                "Orsak": _cause_display_name(cause),
                "CIF vid 5 ar": f"{cif_5y:.1%}" if np.isfinite(cif_5y) else "—",
                "CIF vid 10 ar": f"{cif_10y:.1%}" if np.isfinite(cif_10y) else "—",
            }
        )
    st.table(rows)

    # --- Visual 9 explanatory note (exact text requested) ---
    st.info(
        "Till skillnad fran en vanlig overlevnadskurva tar denna analys\n"
        "hansyn till att relationer kan avslutas av flera olika orsaker. Om vi\n"
        "ignorerade konkurrerande orsaker skulle vi overskatta risken for varje\n"
        "enskild orsak."
    )

    # --- Visual 8: Cause-specific hazard ratios ---
    st.subheader("Riskfaktorer per orsak")
    cause_options = causes
    selected_cause = st.selectbox("Valj orsak", cause_options)

    covariates = get_domain_covariates(domain)

    try:
        with st.spinner("Anpassar orsaksspecifik modell..."):
            cox = fit_cause_specific_cox(
                df=df,
                duration_col="duration_months",
                event_type_col="event_type",
                covariate_cols=covariates,
                cause=selected_cause,
            )
    except Exception as e:
        st.warning(f"Kunde inte anpassa Cox-modell for vald orsak: {e}")
        st.stop()

    summary = cox.summary.copy()
    if "exp(coef)" not in summary.columns:
        st.error("Cox-resultatet saknar kolumn for riskkvot (exp(coef)).")
        st.stop()

    hr_series = summary["exp(coef)"].astype(float)
    hr_df = (
        pd.DataFrame(
            {
                "covariate": hr_series.index.astype(str),
                "hr": hr_series.values,
            }
        )
        .replace([np.inf, -np.inf], np.nan)
        .dropna(subset=["hr"])
    )

    # Use log scale for symmetric left/right bars around 0.
    hr_df["log_hr"] = np.log(hr_df["hr"].clip(lower=1e-12))
    hr_df["label"] = hr_df["covariate"].map(lambda c: COVARIATE_LABELS.get(c, c))

    hr_df = hr_df.sort_values("log_hr", ascending=True).reset_index(drop=True)

    pos_color = get_color("danger_text", theme)
    neg_color = get_color("success_text", theme)
    bar_colors = [pos_color if v > 0 else neg_color for v in hr_df["log_hr"].values]

    fig_hr = go.Figure()
    fig_hr.add_trace(
        go.Bar(
            x=hr_df["log_hr"],
            y=hr_df["label"],
            orientation="h",
            marker_color=bar_colors,
            text=[f"HR={v:.2f}" for v in hr_df["hr"].values],
            textposition="outside",
            hovertemplate="%{y}<br>HR=%{customdata:.3f}<extra></extra>",
            customdata=hr_df["hr"],
        )
    )

    # Referenslinje vid RK=1 (log(RK)=0)
    fig_hr.add_vline(
        x=0,
        line_dash="dot",
        line_color=get_color("text_tertiary", theme),
        opacity=0.7,
    )

    fig_hr.update_layout(
        **template,
        xaxis_title="Log(RK) (vanster = skyddande, hoger = okad risk)",
        yaxis_title="",
        height=max(360, 28 * len(hr_df)),
        margin={"l": 140, "r": 30, "t": 30, "b": 50},
        showlegend=False,
    )

    st.plotly_chart(
        fig_hr,
        use_container_width=True,
        config={
            "toImageButtonOptions": {
                "format": "png",
                "filename": "orsaksspecifik_hr",
                "height": 600,
                "width": 1000,
                "scale": 2,
            }
        },
    )
    st.caption(
        "Denna analys visar vilka faktorer som okar eller minskar risken\n"
        "for just denna specifika orsak, jamfort med alla andra orsaker."
    )
