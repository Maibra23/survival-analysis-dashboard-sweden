import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import streamlit as st
import plotly.graph_objects as go
from dashboard.components.theme import get_color, get_plotly_template, hex_to_rgba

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


DOMAIN_CONFIG = {
    "romantisk": {"label": "Romantisk", "token": "romantic"},
    "arbetsplats": {"label": "Arbetsplats", "token": "workplace"},
    "vanskap": {"label": "Vänskap", "token": "friendship"},
}


COVARIATE_LABELS = {
    # romantisk
    "age_at_marriage": "Ålder vid giftermål",
    "education_mismatch": "Utbildningsskillnad",
    "has_children": "Har barn",
    "same_sex_couple": "Samkönat par",
    "foreign_born_either": "Utrikes född (någon)",
    "region_storstadsomrade": "Storstadsområde",
    "marriage_order_2plus": "Andra+ giftermålet",
    # arbetsplats
    "sector_privat": "Privat sektor",
    "age_at_start": "Ålder vid anställning",
    "education_hogskola": "Högskoleutbildning",
    "company_storforetag": "Storföretag",
    "foreign_born": "Utrikes född",
    "contract_visstid": "Visstidsanställning",
    # vanskap
    "geographic_annat_lan": "Annat län",
    "contact_frequency": "Kontaktfrekvens",
    "origin_foreningsliv": "Via föreningsliv",
    "age_at_formation": "Ålder vid vänskapens början",
}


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
    theme = st.session_state.get("theme", "light")
    st.title("Avancerad Analys")

    domain = st.selectbox("Välj domän", ["romantisk", "arbetsplats", "vanskap"])

    try:
        _ = _load_all()
        cox_model, cox_df, covariates = _fit_cox(domain)
    except Exception as e:
        st.error(f"Kunde inte anpassa modellen för vald domän: {e}")
        st.stop()

    # -----------------------------
    # Section A: Forest Plot
    # -----------------------------
    st.subheader("Riskkvotdiagram")
    try:
        hr_df = compute_hazard_ratios(cox_model)
    except Exception as e:
        st.error(f"Kunde inte beräkna riskkvoter: {e}")
        st.stop()

    if hr_df is None or len(hr_df) == 0:
        st.warning("Inga riskkvoter kunde beräknas.")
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
            **get_plotly_template(theme),
            height=max(360, 40 * len(labels)),
            margin=dict(l=180, r=30, t=30, b=40),
            xaxis_title="Riskkvot (RK)",
            yaxis_title="",
        )
        st.plotly_chart(
            fig_forest,
            use_container_width=True,
            config={
                "toImageButtonOptions": {
                    "format": "png",
                    "filename": "forest_plot",
                    "height": 600,
                    "width": 1000,
                    "scale": 2,
                }
            },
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
    st.subheader("Schoenfeld-diagnostik (PH-antagande)")
    try:
        ph = check_and_handle_ph_violation(
            cox_model, cox_df, "duration_months", "event_observed", covariates
        )
        ph_df = ph.get("ph_test_results", pd.DataFrame())
    except Exception as e:
        st.error(f"Kunde inte beräkna Schoenfeld-test: {e}")
        ph_df = pd.DataFrame()

    if ph_df is None or len(ph_df) == 0:
        st.warning("Inga PH-testresultat kunde visas.")
    else:
        any_violation = bool(ph_df["violated"].any()) if "violated" in ph_df.columns else False
        if any_violation:
            st.warning("Minst en kovariat bryter mot PH-antagandet (p < 0.05).")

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

    with st.expander("Vad är PH-antagandet?"):
        st.write(
            "Cox-modellen antar att effekten av varje faktor är konstant över tid (proportional hazards). "
            "Schoenfeld-testet kan indikera om detta antagande inte håller. "
            "Ett litet p-värde tyder på att antagandet kan vara brutet."
        )

    # -----------------------------
    # Section C: Model Comparison (AIC)
    # -----------------------------
    st.subheader("Modelljämförelse (AIC)")
    aft_df = cox_df[["duration_months", "event_observed"] + covariates].dropna().copy()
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
            except Exception:
                aic = np.nan
            aic_rows.append({"modell": name, "aic": aic})

    aic_df = pd.DataFrame(aic_rows)
    if aic_df["aic"].notna().sum() == 0:
        st.warning("Kunde inte beräkna AIC för de parametriska modellerna.")
    else:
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
            **get_plotly_template(theme),
            height=360,
            margin=dict(l=50, r=20, t=30, b=60),
            yaxis_title="AIC",
            xaxis_title="",
        )
        st.plotly_chart(
            fig_aic,
            use_container_width=True,
            config={
                "toImageButtonOptions": {
                    "format": "png",
                    "filename": "aic_jamforelse",
                    "height": 600,
                    "width": 1000,
                    "scale": 2,
                }
            },
        )
        st.caption("Lägre AIC innebär bättre anpassning.")

    # -----------------------------
    # Section D: Raw Covariate Sliders + predicted curve
    # -----------------------------
    st.subheader("Prediktion med kovariater")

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
        st.error(f"Kunde inte beräkna predikterad kurva: {e}")
        st.stop()

    if pred is None or len(pred) == 0:
        st.warning("Ingen predikterad kurva kunde visas.")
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

    fig_pred.update_layout(
        **get_plotly_template(theme),
        height=360,
        margin=dict(l=50, r=20, t=20, b=40),
        xaxis_title="Månader",
        yaxis_title="Överlevnad",
    )
    fig_pred.update_yaxes(range=[0, 1])
    st.plotly_chart(
        fig_pred,
        use_container_width=True,
        config={
            "toImageButtonOptions": {
                "format": "png",
                "filename": "prediktion_kurva",
                "height": 600,
                "width": 1000,
                "scale": 2,
            }
        },
    )
    st.caption("Detta är den ovillkorliga överlevnadskurvan från tid noll.")
