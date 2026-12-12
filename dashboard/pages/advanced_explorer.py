"""Avancerad analys: structured research workspace.

Workflow: 1 domain, 2 model specification, 3 covariate selection,
4 model comparison, 5 diagnostics, 6 prediction and interpretation.
All fitting uses the existing functions in models/survival_models.py and
lifelines' AFT fitters; nothing here changes how a model is estimated.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import pandas as pd
import streamlit as st
from lifelines import LogLogisticAFTFitter, LogNormalAFTFitter, WeibullAFTFitter

from config.constants import SWEDISH_LABELS
from config.ui_constants import COVARIATE_LABELS, DOMAIN_CONFIG, MODEL_LABELS, SIMULATED_PERIOD_NOTE
from dashboard.components.charts import CurveSeries, curve_figure, domain_color, forest_figure
from dashboard.components.formatting import fmt_hr, fmt_int, fmt_interval, fmt_months, fmt_num, fmt_p, fmt_pct
from dashboard.components.layout import (
    render_chart,
    render_empty_state,
    render_kpi_card,
    render_methodology_panel,
    render_notice,
    render_page_footer,
    render_page_header,
    render_section_heading,
    render_table,
    status_badge_html,
)
from dashboard.components.security import safe_error, safe_warning
from dashboard.components.theme import current_theme, get_color
from models.derived_metrics import akaike_table
from models.survival_models import (
    _prepare_domain_df,
    check_and_handle_ph_violation,
    compute_hazard_ratios,
    fit_cox_ph,
    get_domain_covariates,
    predict_survival_curve,
)
from scripts.loader import load_all_domains

AFT_MODELS = {
    "Weibull AFT": WeibullAFTFitter,
    "Lognormal AFT": LogNormalAFTFitter,
    "Loglogistisk AFT": LogLogisticAFTFitter,
}


@st.cache_data(show_spinner="Laddar data...")
def _load_all():
    return load_all_domains()


@st.cache_resource(show_spinner="Anpassar Cox-modell...")
def _fit_cox(domain: str, covariates: tuple | None = None):
    df_all = _load_all()
    _T, _E, cox_df = _prepare_domain_df(df_all, domain)
    covs = list(covariates) if covariates else get_domain_covariates(domain)
    cox_model = fit_cox_ph(cox_df, "duration_months", "event_observed", covs)
    return cox_model, cox_df, covs


@st.cache_data(show_spinner="Jämför parametriska modeller...")
def _aft_aic(domain: str, covariates: tuple) -> pd.DataFrame:
    _, cox_df, covs = _fit_cox(domain, covariates)
    aft_df = cox_df[["duration_months", "event_observed"] + covs].dropna().copy()
    aft_df["duration_months"] = aft_df["duration_months"].clip(lower=0.5)
    out = {}
    for name, cls in AFT_MODELS.items():
        try:
            m = cls()
            m.fit(aft_df, duration_col="duration_months", event_col="event_observed")
            out[name] = float(getattr(m, "AIC_", np.nan))
        except Exception:
            out[name] = np.nan
    return akaike_table(out)


@st.cache_data(show_spinner="Testar proportionella risker...")
def _ph(domain: str, covariates: tuple) -> pd.DataFrame:
    cox, cox_df, covs = _fit_cox(domain, covariates)
    ph = check_and_handle_ph_violation(cox, cox_df, "duration_months", "event_observed", covs)
    return ph.get("ph_test_results", pd.DataFrame())


def _is_binary_series(s: pd.Series) -> bool:
    vals = pd.Series(s.dropna().unique()).sort_values()
    if len(vals) == 0:
        return False
    return len(vals) <= 2 and set(vals.tolist()).issubset({0, 1, 0.0, 1.0, True, False})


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


def _value_at(pred: pd.DataFrame, months: float, col: str) -> float:
    idx = int(np.searchsorted(pred["time"].values, months, side="right")) - 1
    if idx < 0:
        return 1.0
    return float(pred[col].values[idx])


def render() -> None:
    theme = current_theme()
    render_page_header(
        "Validering · Avancerad analys",
        SWEDISH_LABELS["nav_advanced"],
        "En arbetsyta för egen modellering: välj domän och kovariater, jämför modellformer, granska diagnostik "
        "och beräkna överlevnad för en profil.",
        provenance=("simulated", "model"),
        meta_chips=("Cox", "AFT", "AIC"),
    )

    # --- Steps 1 to 3: specification --------------------------------------
    with st.container(border=True):
        st.markdown("##### 1. Domän, 2. modell och 3. kovariater")
        c1, c2 = st.columns([1, 2], gap="large")
        with c1:
            domain = st.selectbox(SWEDISH_LABELS["advanced_select_domain"], ["romantisk", "arbetsplats", "vanskap"],
                                  format_func=lambda d: DOMAIN_CONFIG[d]["label"], key="adv_domain")
            st.markdown(
                "**Huvudmodell:** Cox proportionell hasard. Parametriska AFT-modeller jämförs under steg 4.",
            )
        all_covs = get_domain_covariates(domain)
        with c2:
            chosen = st.multiselect(
                "Kovariater i modellen", all_covs, default=all_covs, format_func=lambda c: COVARIATE_LABELS.get(c, c),
                key=f"adv_covs_{domain}", help="Modellerna anpassas om när urvalet ändras. Standard är domänens fullständiga modell.",
            )
    covs = tuple(c for c in all_covs if c in chosen)
    if not covs:
        render_empty_state("Inga kovariater valda", "Välj minst en kovariat för att anpassa modellen.")
        render_page_footer([SWEDISH_LABELS["data_source"]])
        st.stop()

    try:
        cox_model, cox_df, covariates = _fit_cox(domain, covs)
        hr_df = compute_hazard_ratios(cox_model)
    except Exception as e:
        safe_error(SWEDISH_LABELS["advanced_error_fit"], e, context="advanced_explorer.fit_cox")
        render_page_footer([SWEDISH_LABELS["data_source"]])
        st.stop()

    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        render_kpi_card("Observationer", fmt_int(cox_model._n_examples))
    with k2:
        render_kpi_card("Händelser", fmt_int(cox_model.event_observed.sum()))
    with k3:
        render_kpi_card("C-index (apparent)", fmt_num(cox_model.concordance_index_, 3))
    with k4:
        render_kpi_card("Kovariater", str(len(covariates)))

    tab_coef, tab_aic, tab_diag, tab_pred = st.tabs(
        ["Koefficienter", "4. Modelljämförelse", "5. Diagnostik", "6. Prediktion"]
    )

    # --- Coefficients -------------------------------------------------------
    with tab_coef:
        labels = [COVARIATE_LABELS.get(c, c) for c in hr_df["covariate"].astype(str)]
        cl, cr = st.columns([1, 1], gap="large")
        with cl:
            fig = forest_figure(labels, hr_df["hazard_ratio"], hr_df["ci_lower"], hr_df["ci_upper"], theme,
                                x_title="Riskkvot (log-skala)", color=domain_color(domain, theme))
            render_chart(fig, title="Riskkvoter med 95 % KI", filename="forest_plot", key=f"adv_forest_{theme}_{domain}_{len(covs)}",
                         note="Över 1: högre risk för avslut. Under 1: lägre. Kontinuerliga variabler per enhet (år eller skalsteg).")
        with cr:
            tbl = pd.DataFrame({
                "Kovariat": labels,
                "Log RK": [fmt_num(v, 3) for v in hr_df["log_hr"]],
                "Riskkvot": [fmt_hr(v) for v in hr_df["hazard_ratio"]],
                "95 % KI": [fmt_interval(a, b) for a, b in zip(hr_df["ci_lower"], hr_df["ci_upper"])],
                "p": [fmt_p(v) for v in hr_df["p_value"]],
            })
            render_table(tbl, numeric_cols=["Log RK", "Riskkvot", "95 % KI", "p"], caption="Cox-koefficienter",
                         download_name=f"cox_koefficienter_{domain}.csv", download_df=hr_df)

    # --- AIC ------------------------------------------------------------------
    with tab_aic:
        aic = _aft_aic(domain, covs)
        if aic["aic"].notna().sum() == 0:
            render_notice("warning", "Ingen av de parametriska modellerna konvergerade för valt urval. Prova en annan domän eller färre kovariater.",
                          title="AIC kunde inte beräknas")
        else:
            best = aic.iloc[0]
            render_notice(
                "info",
                f"{best['model']} har lägst AIC för detta urval. ΔAIC under 2 tolkas som likvärdigt stöd, mellan 4 och 7 som klart "
                "svagare stöd och över 10 som i praktiken inget stöd. Akaike-vikten är det relativa stödet bland de jämförda modellerna.",
                title="Tolkning",
            )
            tbl = pd.DataFrame({
                "Modell": aic["model"],
                "AIC": [fmt_num(v, 1) for v in aic["aic"]],
                "ΔAIC": [fmt_num(v, 1) for v in aic["delta_aic"]],
                "Akaike-vikt": [fmt_pct(v, 1) if np.isfinite(v) else "saknas" for v in aic["weight"]],
                "Stöd": [status_badge_html("Bäst", "success") if d == 0 else (status_badge_html("Likvärdig", "info") if d < 2 else status_badge_html("Svagare", "neutral"))
                         for d in aic["delta_aic"].fillna(np.inf)],
            })
            render_table(tbl, numeric_cols=["AIC", "ΔAIC", "Akaike-vikt"], html_cols=["Stöd"],
                         caption="Accelerated failure time-modeller anpassade till samma data",
                         note="Cox-modellens partiella likelihood är inte jämförbar med AFT-modellernas fulla likelihood och ingår därför inte i AIC-jämförelsen.",
                         download_name=f"aic_{domain}.csv", download_df=aic)

    # --- Diagnostics ------------------------------------------------------
    with tab_diag:
        try:
            ph_df = _ph(domain, covs)
        except Exception as e:
            safe_warning("Kunde inte beräkna Schoenfeld-test.", e, context="advanced_explorer.check_ph")
            ph_df = pd.DataFrame()
        if ph_df is None or len(ph_df) == 0:
            render_empty_state("Inga PH-resultat", "Testet kunde inte genomföras för valt urval.")
        else:
            n_viol = int(ph_df["violated"].sum())
            tbl = pd.DataFrame({
                "Kovariat": [COVARIATE_LABELS.get(c, c) for c in ph_df["covariate"]],
                "Schoenfeld p-värde": [fmt_p(p) for p in ph_df["p_value"]],
                "Bedömning": [status_badge_html("Avvikelse (p < 0,05)", "warning") if v else status_badge_html("Ingen tydlig avvikelse", "neutral") for v in ph_df["violated"]],
            })
            render_table(tbl, numeric_cols=["Schoenfeld p-värde"], html_cols=["Bedömning"],
                         caption=f"Test av proportionella risker, {n_viol} av {len(ph_df)} kovariater med avvikelse",
                         note="Ett lågt p-värde tyder på att riskkvoten varierar över tid. Överväg stratifiering eller tidsberoende effekter.",
                         download_name="schoenfeld_diagnostik.csv", download_df=ph_df)

    # --- Prediction -------------------------------------------------------
    with tab_pred:
        st.markdown("Ange en profil och beräkna modellens ovillkorade överlevnad från relationens start.")
        covariate_dict: dict[str, float] = {}
        means = {c: float(cox_df[c].mean()) for c in covariates}
        with st.form(key=f"adv_pred_form_{domain}"):
            cols = st.columns(2, gap="large")
            for i, cov in enumerate(covariates):
                label = COVARIATE_LABELS.get(cov, cov)
                s = cox_df[cov]
                with cols[i % 2]:
                    if _is_binary_series(s):
                        val = st.radio(label, ["Nej", "Ja"], horizontal=True, key=f"adv_{domain}_{cov}",
                                       help=f"Andel med Ja i datan: {fmt_pct(means[cov])}.")
                        covariate_dict[cov] = 1.0 if val == "Ja" else 0.0
                    else:
                        lo, hi, mid = _safe_quantile_range(s)
                        step = 1.0 if (abs(hi - lo) >= 10) else 0.1
                        lo2 = float(np.floor(lo)) if step == 1.0 else float(lo)
                        hi2 = float(np.ceil(hi)) if step == 1.0 else float(hi)
                        covariate_dict[cov] = st.slider(label, min_value=lo2, max_value=hi2, value=float(np.clip(mid, lo2, hi2)),
                                                        step=step, key=f"adv_{domain}_{cov}",
                                                        help="Intervallet täcker 5:e till 95:e percentilen i datan.")
            st.form_submit_button("Beräkna prediktion", type="primary")

        try:
            pred = predict_survival_curve(cox_model, covariate_dict)
            ref = predict_survival_curve(cox_model, means)
        except Exception as e:
            safe_error("Kunde inte beräkna predikterad kurva.", e, context="advanced_explorer.predict_survival_curve")
            pred = None
        if pred is not None and len(pred):
            pred = pred.replace([np.inf, -np.inf], np.nan).dropna(subset=["time", "survival_probability"])
            m1, m2, m3, m4 = st.columns(4, gap="medium")
            for col, (mth, lbl) in zip((m1, m2, m3), ((12, "1 år"), (60, "5 år"), (120, "10 år"))):
                with col:
                    render_kpi_card(f"Överlevnad {lbl}", fmt_pct(_value_at(pred, mth, "survival_probability")),
                                    footnote=f"95 % KI {fmt_interval(_value_at(pred, mth, 'ci_lower'), _value_at(pred, mth, 'ci_upper'), kind='pct', decimals=0)}")
            below = pred[pred["survival_probability"] <= 0.5]
            median = float(below["time"].iloc[0]) if len(below) else np.nan
            with m4:
                render_kpi_card("Median", fmt_months(median), footnote="Ej skattbar om kurvan inte når 50 %." if not np.isfinite(median) else "Tid då 50 % har avslutats.")
            color = domain_color(domain, theme)
            fig = curve_figure(
                [
                    CurveSeries("Vald profil", pred["time"].values, pred["survival_probability"].values, color,
                                lower=pred["ci_lower"].values, upper=pred["ci_upper"].values, shape="hv", width=2.4),
                    CurveSeries("Genomsnittlig profil", ref["time"].values, ref["survival_probability"].values,
                                get_color("series_neutral", theme), dash="dot", shape="hv", width=1.6),
                ],
                theme, height=420, x_title="Tid sedan relationens start (månader)", y_title="Predikterad överlevnad, S(t)",
                y_range=[0, 1.02],
            )
            render_chart(fig, title="Predikterad överlevnad för vald profil", filename="prediktion_kurva",
                         key=f"adv_pred_{theme}_{domain}_{hash(tuple(sorted(covariate_dict.items())))}",
                         note="Skuggat band: approximativt 95 % KI från osäkerheten i den linjära prediktorn. Prickad linje: profil med medelvärden för alla kovariater.",
                         source="Cox-modell på simulerad individdata")
            st.markdown(
                '<p class="sa-interpretation">Kurvan beskriver en hypotetisk grupp med exakt dessa egenskaper i den simulerade datan. '
                "Den säger inget om faktorer som modellen inte innehåller och ska inte läsas som en prognos för en enskild relation.</p>",
                unsafe_allow_html=True,
            )

    render_methodology_panel(
        "Metod och tolkning",
        """
**Cox-modellen** skattar riskkvoter utan att anta en form för baslinjerisken. Koefficienten β är den
logaritmerade riskkvoten per enhet av kovariaten.

**AFT-modeller** (accelerated failure time) antar en fördelning för tiden till händelse och modellerar
hur kovariater förlänger eller förkortar tiden. AIC = 2k − 2 log L balanserar anpassning mot antal
parametrar. ΔAIC och Akaike-vikter gör skillnaderna jämförbara; absoluta AIC-värden saknar tolkning.

**Diagnostik.** Testet av proportionella risker bygger på skalade Schoenfeld-residualer mot
rangtransformerad tid.

**Prediktion.** Den ovillkorade överlevnaden S(t | x) = S₀(t)^exp(βᵀx). Konfidensbandet är en
approximation och avser modellens skattningsosäkerhet. Data är simulerade.
""",
    )

    render_page_footer(
        [SWEDISH_LABELS["data_source"]],
        period=SIMULATED_PERIOD_NOTE,
        observations=f"{fmt_int(cox_model._n_examples)} relationer",
        model=f"{MODEL_LABELS['cox']}; {MODEL_LABELS['aft']}",
    )
