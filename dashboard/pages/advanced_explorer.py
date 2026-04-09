import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import streamlit as st
import plotly.graph_objects as go
from config.constants import SWEDISH_LABELS
from config.ui_constants import APP_VERSION, COVARIATE_LABELS, DOMAIN_CONFIG
from dashboard.components.layout import (
    render_alert_card,
    render_card_header,
    render_error_card,
    render_footer_note,
    render_page_header,
    render_plotly_chart_box,
)
from dashboard.components.security import safe_error
from dashboard.components.theme import get_color, get_plotly_base_layout, hex_to_rgba, normalize_theme

import numpy as np
import pandas as pd
from lifelines import WeibullAFTFitter, LogNormalAFTFitter, LogLogisticAFTFitter

from scripts.loader import load_all_domains
from models.survival_models import (
    _prepare_domain_df,
    fit_cox_ph,
    get_domain_covariates,
    compute_hazard_ratios,
    check_and_handle_ph_violation,
    predict_survival_curve,
)


@st.cache_data(show_spinner="Laddar data...")
def _load_all():
    return load_all_domains()


@st.cache_resource(show_spinner="Anpassar Cox-modell...")
def _fit_cox(domain: str):
    df_all = _load_all()
    _T, _E, cox_df = _prepare_domain_df(df_all, domain)
    covariates = get_domain_covariates(domain)
    cox_model = fit_cox_ph(cox_df, "duration_months", "event_observed", covariates)
    return cox_model, cox_df, covariates


def _is_binary_series(s: pd.Series) -> bool:
    vals = pd.Series(s.dropna().unique()).sort_values()
    if len(vals) == 0:
        return False
    if len(vals) <= 2 and set(vals.tolist()).issubset({0, 1, 0.0, 1.0, True, False}):
        return True
    return False


def _safe_quantile_range(s: pd.Series) -> tuple[float, float, float]:
    s = pd.to_numeric(s, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
    if len(s) == 0:
        return (0.0, 1.0, 0.5)
    lo = float(s.quantile(0.05))
    hi = float(s.quantile(0.95))
    if not np.isfinite(lo) or not np.isfinite(hi) or hi <= lo:
        lo = float(s.min())
        hi = float(s.max())
    mid = float(s.median())
    if not np.isfinite(mid):
        mid = (lo + hi) / 2
    return (lo, hi, mid)


def render() -> None:
    theme = normalize_theme(st.session_state.get("theme", "light"))
    render_page_header(
        SWEDISH_LABELS["eyebrow_advanced"],
        SWEDISH_LABELS["nav_advanced"],
        SWEDISH_LABELS["advanced_lead"],
    )

    domain = st.selectbox(
        SWEDISH_LABELS["advanced_select_domain"],
        ["romantisk", "arbetsplats", "vanskap"],
    )

    try:
        _ = _load_all()
        cox_model, cox_df, covariates = _fit_cox(domain)
    except Exception as e:
        safe_error(
            SWEDISH_LABELS["advanced_error_fit"],
            e,
            context="advanced_explorer.fit_cox",
        )
        render_error_card(SWEDISH_LABELS["error_load_failed"], str(e))
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    # -----------------------------
    # Section A: Forest Plot
    # -----------------------------
    render_card_header(
        SWEDISH_LABELS["advanced_forest_card_title"],
        SWEDISH_LABELS["advanced_forest_card_sub"],
        tag=SWEDISH_LABELS["advanced_forest_tag"],
    )
    try:
        hr_df = compute_hazard_ratios(cox_model)
    except Exception as e:
        safe_error(
            "Kunde inte beräkna riskkvoter.",
            e,
            context="advanced_explorer.compute_hazard_ratios",
        )
        render_error_card(SWEDISH_LABELS["error_load_failed"], str(e))
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    if hr_df is None or len(hr_df) == 0:
        render_alert_card("warning", "Inga riskkvoter", "Inga riskkvoter kunde beräknas.")
    else:
        labels = [COVARIATE_LABELS.get(c, c) for c in hr_df["covariate"].astype(str).tolist()]
        hr = pd.to_numeric(hr_df["hazard_ratio"], errors="coerce").values
        lo = pd.to_numeric(hr_df["ci_lower"], errors="coerce").values
        hi = pd.to_numeric(hr_df["ci_upper"], errors="coerce").values

        # color per point based on HR
        green = get_color("success_text", theme)
        red = get_color("danger_text", theme)
        point_colors = [green if (np.isfinite(v) and v < 1.0) else red for v in hr]

        fig_forest = go.Figure()
        fig_forest.add_trace(
            go.Scatter(
                x=hr,
                y=labels,
                mode="markers",
                marker=dict(size=9, color=point_colors),
                error_x=dict(
                    type="data",
                    symmetric=False,
                    array=np.clip(hi - hr, 0, None),
                    arrayminus=np.clip(hr - lo, 0, None),
                    thickness=1.5,
                    width=0,
                    color=hex_to_rgba(get_color("text_tertiary", theme), 0.8),
                ),
                hovertemplate="RK: %{x:.3f}<extra></extra>",
            )
        )

        # Reference line at HR=1
        fig_forest.add_vline(
            x=1.0,
            line_width=1.5,
            line_dash="dot",
            line_color=hex_to_rgba(get_color("text_tertiary", theme), 0.8),
        )

        fig_forest.update_layout(
            **get_plotly_base_layout(theme),
            title="Riskkvoter (forest plot)",
            height=max(380, 40 * len(labels)),
            margin=dict(l=180, r=30, t=50, b=40),
            xaxis_title="Riskkvot (RK)",
            yaxis_title="",
        )
        render_plotly_chart_box(
            fig_forest,
            caption="Felstaplar visar osäkerhetsmarginal. Vertikal linje vid RK = 1.",
            filename="forest_plot",
            theme=theme,
        )

    with st.expander("Vad visar detta?"):
        st.write(
            "Varje punkt visar en skattad riskkvot (RK) för en faktor. "
            "Om RK > 1 ökar risken för avslut (kortare relation), och om RK < 1 minskar risken. "
            "Linjen visar osäkerhetsmarginalen. Referensen vid RK = 1 motsvarar ingen effekt."
        )

    # -----------------------------
    # Section B: Schoenfeld Diagnostics
    # -----------------------------
    st.subheader(SWEDISH_LABELS["advanced_ph_subheader"])
    try:
        ph = check_and_handle_ph_violation(
            cox_model, cox_df, "duration_months", "event_observed", covariates
        )
        ph_df = ph.get("ph_test_results", pd.DataFrame())
    except Exception as e:
        safe_error(
            "Kunde inte beräkna Schoenfeld-test.",
            e,
            context="advanced_explorer.check_ph",
        )
        ph_df = pd.DataFrame()

    if ph_df is None or len(ph_df) == 0:
        render_alert_card("warning", "Inga PH-resultat", "Inga PH-testresultat kunde visas.")
    else:
        any_violation = bool(ph_df["violated"].any()) if "violated" in ph_df.columns else False
        if any_violation:
            render_alert_card(
                "warning",
                "PH-antagande",
                "Minst en kovariat bryter mot PH-antagandet (p < 0.05).",
            )

        view = ph_df.copy()
        view["Kovariat"] = view["covariate"].astype(str).map(lambda c: COVARIATE_LABELS.get(c, c))
        view["Schoenfeld p-värde"] = pd.to_numeric(view["p_value"], errors="coerce")
        view["Brutet?"] = view["violated"].astype(bool)
        view = view[["Kovariat", "Schoenfeld p-värde", "Brutet?"]]

        styled = view.style.format({"Schoenfeld p-värde": "{:.4f}"}, na_rep="—").apply(
            lambda r: [
                f"background-color: {get_color('danger_bg', theme)}" if bool(r["Brutet?"]) else ""
                for _ in r
            ],
            axis=1,
        )
        st.dataframe(styled, use_container_width=True, hide_index=True)

        # CSV download
        csv_data = view.to_csv(index=False).encode("utf-8")
        st.download_button(
            SWEDISH_LABELS["download_csv"],
            csv_data,
            file_name="schoenfeld_diagnostik.csv",
            mime="text/csv",
        )

    with st.expander("Vad är PH-antagandet?"):
        st.write(
            "Cox-modellen antar att effekten av varje faktor är konstant över tid (proportional hazards). "
            "Schoenfeld-testet kan indikera om detta antagande inte håller. "
            "Ett litet p-värde tyder på att antagandet kan vara brutet."
        )

    # -----------------------------
    # Section C: Model Comparison (AIC)
    # -----------------------------
    st.subheader(SWEDISH_LABELS["advanced_aic_subheader"])

    with st.expander("Vad är AIC och varför jämförs modeller?"):
        st.markdown("""
**AIC (Akaikes informationskriterium):**

AIC är ett mått på hur väl en statistisk modell balanserar:
1. **Passform** — hur väl modellen förklarar data
2. **Enkelhet** — straffar för många parametrar (överanpassning)

**De tre modellerna som jämförs:**

| Modell | Antagande om varaktighet | Bäst för |
|--------|--------------------------|----------|
| **Weibull** | Risk ökar eller minskar monotont | De flesta relationsdata |
| **LogNormal** | Risk ökar först, minskar sedan | Processer med "mognad" |
| **LogLogistic** | Liknande LogNormal, flexiblare svansar | Heterogena populationer |

**Så tolkar du resultatet:**
- **Lägre AIC = bättre modell** för denna data
- Skillnad < 2: Modellerna är likvärdiga
- Skillnad 2-10: Viss evidens för bättre modell
- Skillnad > 10: Stark evidens för bättre modell

**Exempel:**
Om Weibull visar AIC 15000 och LogNormal visar AIC 15500, är Weibull
betydligt bättre anpassad till denna data (skillnad 500).

**Varför visas ibland inga resultat?**
Om data har extrema värden, många censurerade observationer, eller
numeriska problem kan modellerna misslyckas med att konvergera.
Prova en annan domän eller kontrollera datavalideringen.
        """)

    aft_df = cox_df[["duration_months", "event_observed"] + covariates].dropna().copy()
    aft_df["duration_months"] = aft_df["duration_months"].clip(lower=0.5)

    # Check data quality before fitting
    if len(aft_df) < 50:
        render_alert_card(
            "warning",
            "För lite data",
            f"För få observationer ({len(aft_df)}) för tillförlitlig modelljämförelse.",
        )
    elif aft_df["event_observed"].sum() < 10:
        render_alert_card(
            "warning",
            "För lite data",
            "För få händelser i data för tillförlitlig modelljämförelse.",
        )

    aic_rows = []
    models = [
        ("Weibull AFT", WeibullAFTFitter()),
        ("LogNormal AFT", LogNormalAFTFitter()),
        ("LogLogistic AFT", LogLogisticAFTFitter()),
    ]
    with st.spinner("Jämför parametriska modeller..."):
        for name, model in models:
            try:
                model.fit(aft_df, duration_col="duration_months", event_col="event_observed")
                aic = float(getattr(model, "AIC_", np.nan))
            except Exception as e:
                aic = np.nan
            aic_rows.append({"modell": name, "aic": aic})

    aic_df = pd.DataFrame(aic_rows)
    if aic_df["aic"].notna().sum() == 0:
        render_alert_card(
            "warning",
            "AIC kunde inte beräknas",
            "Kunde inte beräkna AIC för de parametriska modellerna. Detta kan bero på numeriska problem i data (extrema värden, för få händelser, eller konvergensproblem). Prova att byta domän.",
        )
        render_alert_card(
            "info",
            "Felsökning",
            "Kontrollera Modellvalidering-sidan för att verifiera att underliggande data är korrekt.",
        )
    else:
        render_card_header(
            SWEDISH_LABELS["advanced_aic_card_title"],
            SWEDISH_LABELS["advanced_aic_card_sub"],
            tag=SWEDISH_LABELS["advanced_aic_tag"],
        )
        best = aic_df.loc[aic_df["aic"].idxmin(), "modell"] if aic_df["aic"].notna().any() else None
        colors = [
            get_color("accent", theme) if m == best else hex_to_rgba(get_color("text_secondary", theme), 0.55)
            for m in aic_df["modell"].tolist()
        ]
        fig_aic = go.Figure(
            data=[
                go.Bar(
                    x=aic_df["modell"],
                    y=aic_df["aic"],
                    marker_color=colors,
                    hovertemplate="%{x}<br>AIC: %{y:.1f}<extra></extra>",
                )
            ]
        )
        fig_aic.update_layout(
            **get_plotly_base_layout(theme),
            height=400,
            margin=dict(l=50, r=20, t=24, b=60),
            yaxis_title="AIC",
            xaxis_title="",
        )
        render_plotly_chart_box(
            fig_aic,
            caption="Lägre AIC = bättre balans mellan passform och komplexitet.",
            filename="aic_jamforelse",
            theme=theme,
        )
        if best:
            render_alert_card(
                "success",
                "Bästa modell",
                f"{best} har lägst AIC och passar data bäst.",
            )

    # -----------------------------
    # Section D: Raw Covariate Sliders + predicted curve
    # -----------------------------
    st.subheader(SWEDISH_LABELS["advanced_pred_subheader"])

    with st.expander("Hur använder jag prediktionsverktyget?"):
        st.markdown("""
**Vad gör detta verktyg?**

Prediktionsverktyget låter dig skapa en personlig överlevnadskurva baserad på
specifika egenskaper. Justera reglagen/kryssrutorna för att se hur olika
faktorer påverkar den förväntade relationsvaraktigheten.

**Så använder du verktyget:**

1. **Ställ in egenskaperna** — Justera varje faktor till det värde som matchar din situation
2. **Läs kurvan** — Y-axeln visar sannolikheten att relationen fortfarande pågår
3. **Tolka osäkerheten** — Det skuggade området visar osäkerhetsmarginalen

**Kovariatförklaringar (beroende på domän):**

**Romantiska relationer:**
| Kovariat | Beskrivning | Effekt |
|----------|-------------|--------|
| Ålder vid giftermål | Hur gammal vid vigseln | Högre ålder = stabilare |
| Utbildningsskillnad | Olika utbildningsnivå | Skillnad = ökad risk |
| Har barn | Gemensamma barn | Barn = skyddande faktor |
| Samkönat par | Samma kön | Varierar (data begränsad) |
| Storstadsområde | Bor i storstad | Ofta högre skilsmässorisk |
| Andra+ giftermålet | Omgifte | Ökad risk för upplösning |

**Arbetsplatsrelationer:**
| Kovariat | Beskrivning | Effekt |
|----------|-------------|--------|
| Privat sektor | Inte offentlig anställning | Ofta högre omsättning |
| Ålder vid anställning | Hur gammal vid start | Varierar |
| Högskoleutbildning | Akademisk examen | Ofta stabilare |
| Storföretag | Stor arbetsgivare | Ofta stabilare |
| Visstidsanställning | Tidsbegränsad | Hög risk för avslut |

**Tolkningsexempel:**

*Scenario 1: Ungt par utan barn i storstad*
> Ålder vid giftermål: 25, Har barn: Nej, Storstadsområde: Ja
> → Kurvan visar lägre överlevnad (högre skilsmässorisk)

*Scenario 2: Äldre par med barn på landsbygd*
> Ålder vid giftermål: 35, Har barn: Ja, Storstadsområde: Nej
> → Kurvan visar högre överlevnad (lägre skilsmässorisk)

**Viktigt att komma ihåg:**
- Detta är statistiska mönster, inte individuella förutsägelser
- Många faktorer som påverkar relationer finns inte med i modellen
- Använd resultaten som vägledning, inte som definitiva svar
        """)

    covariate_dict: dict[str, float] = {}
    for cov in covariates:
        if cov not in cox_df.columns:
            continue
        label = COVARIATE_LABELS.get(cov, cov)
        s = cox_df[cov]

        if _is_binary_series(s):
            val = st.checkbox(label, value=False)
            covariate_dict[cov] = 1.0 if val else 0.0
        else:
            lo, hi, mid = _safe_quantile_range(s)
            # Make slider stable and readable
            step = 1.0 if (abs(hi - lo) >= 10) else 0.1
            lo2 = float(np.floor(lo)) if step == 1.0 else float(lo)
            hi2 = float(np.ceil(hi)) if step == 1.0 else float(hi)
            mid2 = float(np.clip(mid, lo2, hi2))
            covariate_dict[cov] = st.slider(
                label,
                min_value=lo2,
                max_value=hi2,
                value=mid2,
                step=step,
            )

    try:
        with st.spinner("Beräknar prediktion..."):
            pred = predict_survival_curve(cox_model, covariate_dict)
    except Exception as e:
        safe_error(
            "Kunde inte beräkna predikterad kurva.",
            e,
            context="advanced_explorer.predict_survival_curve",
        )
        render_error_card(SWEDISH_LABELS["error_load_failed"], str(e))
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    if pred is None or len(pred) == 0:
        render_alert_card("warning", "Ingen kurva", "Ingen predikterad kurva kunde visas.")
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    pred = pred.replace([np.inf, -np.inf], np.nan).dropna(subset=["time", "survival_probability"])
    x = pred["time"].values
    y = pred["survival_probability"].values
    ylo = pred["ci_lower"].values if "ci_lower" in pred.columns else None
    yhi = pred["ci_upper"].values if "ci_upper" in pred.columns else None

    fig_pred = go.Figure()
    line_color = get_color(DOMAIN_CONFIG[domain]["token"], theme)
    fig_pred.add_trace(
        go.Scatter(
            x=x,
            y=y,
            mode="lines",
            name="Prediktion",
            line=dict(color=line_color, width=2.5),
            hovertemplate="%{x:.0f} mån<br>%{y:.3f}<extra></extra>",
        )
    )

    if ylo is not None and yhi is not None:
        fig_pred.add_trace(
            go.Scatter(
                x=np.concatenate([x, x[::-1]]),
                y=np.concatenate([yhi, ylo[::-1]]),
                fill="toself",
                fillcolor=hex_to_rgba(line_color, 0.18),
                line=dict(color="rgba(0,0,0,0)"),
                hoverinfo="skip",
                showlegend=False,
            )
        )

    render_card_header(
        SWEDISH_LABELS["advanced_pred_card_title"],
        SWEDISH_LABELS["advanced_pred_card_sub"],
        tag=SWEDISH_LABELS["advanced_pred_tag"],
    )
    fig_pred.update_layout(
        **get_plotly_base_layout(theme),
        title="Predikterad överlevnad",
        height=420,
        margin=dict(l=50, r=20, t=50, b=40),
        xaxis_title="Månader",
        yaxis_title="Överlevnad",
    )
    fig_pred.update_yaxes(range=[0, 1])
    render_plotly_chart_box(
        fig_pred,
        caption="Ovillkorlig överlevnad från tid noll med vald kovariatprofil.",
        filename="prediktion_kurva",
        theme=theme,
    )

    # Dynamic interpretation based on current selection
    st.markdown("---")
    st.markdown("**Tolkning av din prediktion:**")

    # Calculate key statistics from prediction
    if len(pred) > 0:
        # Find survival at key time points
        def get_survival_at(months: float) -> float:
            idx = (np.abs(x - months)).argmin()
            return float(y[idx]) if idx < len(y) else np.nan

        surv_12 = get_survival_at(12)
        surv_60 = get_survival_at(60)
        surv_120 = get_survival_at(120)

        # Find approximate median (where survival crosses 0.5)
        median_idx = np.where(y <= 0.5)[0]
        median_months = float(x[median_idx[0]]) if len(median_idx) > 0 else np.nan

        # Build interpretation message
        domain_name = DOMAIN_CONFIG[domain]["label"].lower()

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("1 år", f"{surv_12:.0%}" if np.isfinite(surv_12) else "—")
        with col2:
            st.metric("5 år", f"{surv_60:.0%}" if np.isfinite(surv_60) else "—")
        with col3:
            st.metric("10 år", f"{surv_120:.0%}" if np.isfinite(surv_120) else "—")

        # Narrative interpretation
        active_factors = []
        protective_factors = []

        # Identify key active settings
        if domain == "romantisk":
            if covariate_dict.get("has_children", 0) == 1:
                protective_factors.append("har barn")
            if covariate_dict.get("same_sex_couple", 0) == 1:
                active_factors.append("samkönat par")
            if covariate_dict.get("region_storstadsomrade", 0) == 1:
                active_factors.append("storstadsområde")
            if covariate_dict.get("marriage_order_2plus", 0) == 1:
                active_factors.append("omgifte")
            if covariate_dict.get("education_mismatch", 0) == 1:
                active_factors.append("utbildningsskillnad")
            age = covariate_dict.get("age_at_marriage", 30)
            if age < 25:
                active_factors.append(f"ung ålder ({age:.0f} år)")
            elif age > 35:
                protective_factors.append(f"mogen ålder ({age:.0f} år)")
        elif domain == "arbetsplats":
            if covariate_dict.get("contract_visstid", 0) == 1:
                active_factors.append("visstidsanställning")
            if covariate_dict.get("education_hogskola", 0) == 1:
                protective_factors.append("högskoleutbildning")
            if covariate_dict.get("company_storforetag", 0) == 1:
                protective_factors.append("storföretag")

        # Generate narrative
        narrative_parts = []
        if protective_factors:
            narrative_parts.append(f"Skyddande faktorer: {', '.join(protective_factors)}")
        if active_factors:
            narrative_parts.append(f"Riskfaktorer: {', '.join(active_factors)}")

        if narrative_parts:
            render_alert_card("info", "Tolkning", " | ".join(narrative_parts))

        if np.isfinite(median_months):
            st.write(
                f"Med valda inställningar är **medianvaraktigheten** ca **{median_months:.0f} månader** "
                f"({median_months/12:.1f} år). Det betyder att hälften av liknande {domain_name} "
                "relationer förväntas pågå längre än så."
            )
        else:
            st.write(
                f"Med valda inställningar når kurvan inte 50% inom observationsperioden, "
                f"vilket tyder på relativt stabila {domain_name} relationer."
            )

    st.caption("Detta är den ovillkorliga överlevnadskurvan från tid noll.")

    render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
