import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import streamlit as st
import plotly.graph_objects as go
from dashboard.components.security import safe_error, safe_warning
from dashboard.components.theme import get_color, get_plotly_template, hex_to_rgba
from scripts.loader import load_all_domains
from models.survival_models import _prepare_domain_df, get_domain_covariates

import numpy as np
import pandas as pd

from models.competing_risks import compute_all_cifs, fit_cause_specific_cox
from scripts.features import engineer_features


DOMAIN_OPTIONS = ["romantisk", "arbetsplats", "vanskap"]

DOMAIN_CONTEXT_PHRASE = {
    "romantisk": "romantiska relationer",
    "arbetsplats": "arbetsplatsrelationer",
    "vanskap": "vänskapsrelationer",
}


# Human-readable Swedish labels for simulated event_type codes (legend, tables, hover).
CAUSE_LABELS: dict[str, str] = {
    # Romantiskt — äktenskap
    "skilsmassa": "Skilsmässa",
    "dodsfall": "Dödsfall",
    "emigration": "Emigration",
    # Romantiskt — samboskap
    "separation": "Separation",
    "converted_to_marriage": "Övergång till äktenskap",
    # Arbetsplats
    "egen_uppsagning": "Egen uppsägning",
    "arbetsgivare_uppsagning": "Arbetsgivarens uppsägning",
    "pension": "Pension",
    "sjukskrivning": "Sjukskrivning",
    "foraldraledighet": "Föräldraledighet",
    "visstid_utgang": "Visstidsanställning upphör",
    # Vänskap
    "distance_drift": "Geografisk distansering",
    "conflict": "Konflikt",
    "life_transition": "Livssituationsförändring",
    # Censur (om den skulle visas)
    "censored": "Censurerad",
}


COVARIATE_LABELS = {
    "age_at_marriage": "Ålder vid giftermålet",
    "education_mismatch": "Liknande utbildning",
    "has_children": "Har barn",
    "same_sex_couple": "Samkönat par",
    "foreign_born_either": "Utlandsfödd (någon)",
    "region_storstadsomrade": "Storstadsområde",
    "marriage_order_2plus": "Gift 2+ gånger",
    "sector_privat": "Privat sektor",
    "age_at_start": "Ålder vid start",
    "education_hogskola": "Högskoleutbildad",
    "company_storforetag": "Storföretag",
    "foreign_born": "Utlandsfödd",
    "contract_visstid": "Visstidsanställning",
    "geographic_annat_lan": "Annat län",
    "contact_frequency": "Kontaktfrekvens",
    "origin_foreningsliv": "Föreningsliv",
    "age_at_formation": "Ålder vid start",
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

    This mirrors the logic in survival_models._prepare_domain_df to ensure
    competing risks analysis uses the same canonical column names.
    """
    import pandas as pd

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

        # region_storstadsomrade from dummy
        if "region_type_storstadsomrade" in enriched_df.columns:
            result["region_storstadsomrade"] = enriched_df["region_type_storstadsomrade"]
        else:
            result["region_storstadsomrade"] = 0

        # marriage_order_2plus derived from marriage_order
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

    # Get the canonical covariates as used across the dashboard.
    covariates = get_domain_covariates(domain)

    # Engineer features on the same raw subset to ensure event_type remains available.
    enriched_df, _ = engineer_features(df_raw)

    # Map to canonical covariate names (same logic as _prepare_domain_df)
    result = _map_to_canonical_covariates(enriched_df, domain)

    # Verify all needed columns exist
    needed = ["duration_months", "event_type"] + list(covariates)
    missing = [c for c in needed if c not in result.columns]
    if missing:
        raise ValueError(f"Saknade kolumner efter feature engineering: {missing}")

    result = result[needed].copy()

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
    key = str(cause).strip()
    if key in CAUSE_LABELS:
        return CAUSE_LABELS[key]
    # Fallback: readable token if a new cause is added in simulation without a label yet.
    return key.replace("_", " ")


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

    domain = st.selectbox("Välj domän", DOMAIN_OPTIONS)

    try:
        df = _prepare_competing_risks_df(domain)
    except Exception as e:
        safe_error(
            "Kunde inte förbereda data för konkurrerande risker.",
            e,
            context="competing_risks.prepare_data",
        )
        st.stop()

    # --- Visual 9/Stacked CIF chart ---
    try:
        with st.spinner("Beräknar kumulativa incidenser..."):
            cifs = compute_all_cifs(df, "duration_months", "event_type")
    except Exception as e:
        safe_error(
            "Kunde inte beräkna kumulativa incidenser.",
            e,
            context="competing_risks.compute_cifs",
        )
        st.stop()

    if not cifs:
        st.info("Inga konkurrerande orsaker hittades i datan för vald domän.")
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
                    "Tid: %{x:.0f} mån<br>"
                    "CIF: %{y:.3f}<extra></extra>"
                ),
            )
        )

    fig.update_layout(
        **template,
        xaxis_title="Tid (månader)",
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

    with st.expander("Vad är konkurrerande risker?"):
        st.markdown("""
**Vad betyder detta?**

Konkurrerande risker uppstår när en relation kan avslutas av flera olika orsaker.
Till exempel kan ett äktenskap ta slut genom skilsmässa, dödsfall, eller utflyttning.

**Varför är detta viktigt?**
- Om vi ignorerar andra orsaker överskattar vi risken för varje enskild orsak
- Denna analys tar hänsyn till att alla orsaker "tävlar" om att avsluta relationen
- Det ger en mer realistisk bild av verkligheten

**Så tolkar du diagrammet:**
- Varje färgat område representerar en orsak till avslut
- Höjden visar sannolikheten att relationen avslutats av just den orsaken
- Alla områden tillsammans visar total risk för något slags avslut

**Exempel:**
Om området för "konflikt" är 0.15 vid 5 år betyder det att 15% av alla relationer
förväntas avslutas på grund av konflikt inom 5 år.
        """)

    # --- Visual 7: CIF summary table ---
    st.subheader("Sammanfattning")

    # Time point selector
    time_point = st.slider(
        "Visa kumulativ incidens vid (månader)",
        min_value=6,
        max_value=240,
        value=60,
        step=6,
        help="Dra för att se CIF vid olika tidpunkter",
        key="cr_time_point",
    )
    time_point_years = time_point / 12

    rows = []
    for cause in causes:
        cif_df = cifs[cause]
        cif_val = _cif_at_months(cif_df, float(time_point))
        rows.append(
            {
                "Orsak": _cause_display_name(cause),
                f"CIF vid {time_point_years:.1f} år ({time_point} mån)": f"{cif_val:.1%}" if np.isfinite(cif_val) else "—",
            }
        )
    st.table(rows)

    # CSV download
    csv_data = pd.DataFrame(rows).to_csv(index=False).encode("utf-8")
    st.download_button(
        "Ladda ner som CSV",
        csv_data,
        file_name="konkurrerande_risker_cif.csv",
        mime="text/csv",
    )

    # --- Visual 9 explanatory note (exact text requested) ---
    st.info(
        "Till skillnad från en vanlig överlevnadskurva tar denna analys\n"
        "hänsyn till att relationer kan avslutas av flera olika orsaker. Om vi\n"
        "ignorerade konkurrerande orsaker skulle vi överskatta risken för varje\n"
        "enskild orsak."
    )

    # --- Visual 8: Cause-specific hazard ratios ---
    st.subheader("Riskfaktorer per orsak")
    cause_options = causes
    selected_cause = st.selectbox("Välj orsak", cause_options)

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
        safe_warning(
            "Kunde inte anpassa Cox-modell för vald orsak.",
            e,
            context="competing_risks.fit_cause_specific_cox",
        )
        st.stop()

    summary = cox.summary.copy()
    if "exp(coef)" not in summary.columns:
        st.error("Cox-resultatet saknar kolumn för riskkvot (exp(coef)).")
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
            text=[f"RK={v:.2f}" for v in hr_df["hr"].values],
            textposition="outside",
            hovertemplate="%{y}<br>RK=%{customdata:.3f}<extra></extra>",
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
        xaxis_title="Log(RK) (vänster = skyddande, höger = ökad risk)",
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
        "Denna analys visar vilka faktorer som ökar eller minskar risken\n"
        "för just denna specifika orsak, jämfört med alla andra orsaker."
    )

    with st.expander("Hur tolkar jag detta diagram?"):
        st.markdown(
            """
**Vad visar diagrammet?**

Varje stapel representerar en riskfaktor för den valda orsaken. Längden visar
hur mycket faktorn påverkar risken:

| Stapelriktning | Betydelse |
|----------------|-----------|
| **Åt höger (röd)** | Ökar risken för denna orsak |
| **Åt vänster (grön)** | Minskar risken för denna orsak |
| **Vid noll** | Ingen påverkan |

**Så läser du riskkvoten (RK):**

- **RK = 1,0**: Ingen effekt
- **RK = 1,5**: 50 % högre risk
- **RK = 2,0**: Dubbelt så hög risk
- **RK = 0,5**: Halva risken (skyddande)

**Viktigt att komma ihåg:**

Detta är en *orsaksspecifik* analys. Till skillnad från den vanliga Cox-modellen
(som mäter risk för *något* avslut) mäter denna modell risken för just den
valda orsaken medan de andra orsakerna behandlas som censurering.
            """
        )

    cause_label = _cause_display_name(selected_cause)
    domain_phrase = DOMAIN_CONTEXT_PHRASE.get(domain, domain)
    if len(hr_df) == 0:
        st.warning("Inga riskkvoter kunde visas för denna orsak.")
    elif len(hr_df) == 1:
        row = hr_df.iloc[0]
        st.info(
            f"**Exempel för vald parameter:** För orsaken **{cause_label}** bland "
            f"**{domain_phrase}** visar enbart faktorn **{row['label']}** en riskkvot "
            f"RK = **{row['hr']:.2f}** (jämfört med referensnivån för den faktorn)."
        )
    else:
        idx_max = hr_df["hr"].idxmax()
        idx_min = hr_df["hr"].idxmin()
        risk_row = hr_df.loc[idx_max]
        prot_row = hr_df.loc[idx_min]
        if idx_max == idx_min:
            st.info(
                f"**Exempel för vald parameter:** För orsaken **{cause_label}** bland "
                f"**{domain_phrase}** har alla faktorer samma skattade RK i denna körning "
                f"(RK = **{risk_row['hr']:.2f}** för **{risk_row['label']}**)."
            )
        else:
            st.info(
                f"**Exempel för vald parameter:** För orsaken **{cause_label}** bland "
                f"**{domain_phrase}** ökar **{risk_row['label']}** (RK = **{risk_row['hr']:.2f}**) "
                f"risken mest jämfört med referens, medan **{prot_row['label']}** "
                f"(RK = **{prot_row['hr']:.2f}**) är mest skyddande i denna jämförelse."
            )
