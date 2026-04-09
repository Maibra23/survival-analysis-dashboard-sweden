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
    render_empty_state,
    render_error_card,
    render_footer_note,
    render_page_header,
    render_plotly_chart_box,
)
from dashboard.components.security import safe_error, safe_warning
from dashboard.components.theme import get_color, get_plotly_base_layout, hex_to_rgba

import numpy as np
from plotly.subplots import make_subplots

from scripts.loader import load_all_domains
from models.survival_models import fit_all_domains, validate_against_truth


DOMAIN_LABELS = {
    "romantisk": "Romantisk",
    "arbetsplats": "Arbetsplats",
    "vanskap": "Vänskap",
}

DOMAIN_TOKENS = {
    "romantisk": "romantic",
    "arbetsplats": "workplace",
    "vanskap": "friendship",
}


@st.cache_resource(show_spinner="Anpassar modeller för alla domäner...")
def _fit_all():
    df_all = load_all_domains()
    return fit_all_domains(df_all)


@st.cache_data(show_spinner="Laddar sensitivisetsdata...")
def _load_sensitivity() -> pd.DataFrame:
    p = Path(__file__).resolve().parents[2] / "data" / "simulated" / "sensitivity_summary.csv"
    return pd.read_csv(p)


def render() -> None:
    from dashboard.components.theme import normalize_theme

    theme = normalize_theme(st.session_state.get("theme", "light"))
    render_page_header(
        SWEDISH_LABELS["eyebrow_validation"],
        SWEDISH_LABELS["nav_model_validation"],
        SWEDISH_LABELS["model_validation_lead"],
    )

    try:
        _ = load_all_domains()
        domain_results = _fit_all()
        cox_models = {d: domain_results[d]["cox"] for d in domain_results}
        with st.spinner("Validerar modellparametrar..."):
            validation_df = validate_against_truth(cox_models)
    except Exception as e:
        safe_error(
            SWEDISH_LABELS["mv_error_fit"],
            e,
            context="model_validation.render",
        )
        render_error_card(SWEDISH_LABELS["error_load_failed"], str(e))
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    if validation_df is None or len(validation_df) == 0:
        render_empty_state(
            SWEDISH_LABELS["mv_empty_validation"],
            SWEDISH_LABELS["empty_select_filters"],
        )
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    # Domain filter
    domain_filter = st.radio(
        SWEDISH_LABELS["mv_radio_show_domain"],
        ["Alla", "Romantisk", "Arbetsplats", "Vänskap"],
        horizontal=True,
        key="mv_domain_filter",
    )

    # Apply filter
    if domain_filter != "Alla":
        domain_map = {"Romantisk": "romantisk", "Arbetsplats": "arbetsplats", "Vänskap": "vanskap"}
        validation_df = validation_df[validation_df["domain"] == domain_map[domain_filter]].copy()

    if len(validation_df) == 0:
        render_empty_state(
            SWEDISH_LABELS["mv_empty_domain"],
            SWEDISH_LABELS["empty_select_filters"],
        )
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    # --- Visual 11: Coverage probability summary ---
    total = int(len(validation_df))
    covered = int(validation_df["truth_in_ci"].sum()) if "truth_in_ci" in validation_df.columns else 0
    pct = (covered / total * 100) if total > 0 else 0.0

    if pct > 85:
        render_alert_card(
            "success",
            "Täckningsgrad",
            f"Av {total} parametrar faller {covered} ({pct:.0f}%) inom det skattade 95%-osäkerhetsintervallet.",
        )
    elif pct > 70:
        render_alert_card(
            "warning",
            "Täckningsgrad",
            f"Av {total} parametrar faller {covered} ({pct:.0f}%) inom intervallet — något lägre än förväntat.",
        )
    else:
        render_alert_card(
            "danger",
            "Täckningsgrad",
            f"Av {total} parametrar faller bara {covered} ({pct:.0f}%) inom intervallet. Modellen kan ha systematiska problem.",
        )

    # --- Scatter: True vs estimated ---
    scatter_df = validation_df.copy()
    for col in ["true_log_hr", "estimated_log_hr", "estimated_ci_lower", "estimated_ci_upper"]:
        if col in scatter_df.columns:
            scatter_df[col] = pd.to_numeric(scatter_df[col], errors="coerce")
    scatter_df = scatter_df.replace([np.inf, -np.inf], np.nan).dropna(
        subset=["true_log_hr", "estimated_log_hr"]
    )

    if len(scatter_df) == 0:
        render_empty_state(
            SWEDISH_LABELS["mv_empty_scatter"],
            SWEDISH_LABELS["empty_select_filters"],
        )
    else:
        render_card_header(
            SWEDISH_LABELS["mv_scatter_card_title"],
            SWEDISH_LABELS["mv_scatter_card_sub"],
            tag=SWEDISH_LABELS["mv_scatter_tag"],
        )
        fig = go.Figure()

        # Determine bounds for diagonal
        lo = float(
            np.nanmin(
                np.concatenate(
                    [scatter_df["true_log_hr"].values, scatter_df["estimated_log_hr"].values]
                )
            )
        )
        hi = float(
            np.nanmax(
                np.concatenate(
                    [scatter_df["true_log_hr"].values, scatter_df["estimated_log_hr"].values]
                )
            )
        )
        pad = 0.1 * max(1e-6, (hi - lo))
        lo -= pad
        hi += pad

        # Domain-colored points with optional error bars
        for domain, dlabel in DOMAIN_LABELS.items():
            sub = scatter_df[scatter_df["domain"] == domain].copy()
            if len(sub) == 0:
                continue
            color = get_color(DOMAIN_TOKENS[domain], theme)

            yerr = None
            if "estimated_ci_lower" in sub.columns and "estimated_ci_upper" in sub.columns:
                sub = sub.dropna(subset=["estimated_ci_lower", "estimated_ci_upper"], how="any")
                if len(sub) > 0:
                    yerr = dict(
                        type="data",
                        symmetric=False,
                        array=(sub["estimated_ci_upper"] - sub["estimated_log_hr"]).clip(lower=0).values,
                        arrayminus=(sub["estimated_log_hr"] - sub["estimated_ci_lower"]).clip(lower=0).values,
                        thickness=1,
                        width=0,
                        color=hex_to_rgba(color, 0.5),
                    )

            fig.add_trace(
                go.Scatter(
                    x=sub["true_log_hr"],
                    y=sub["estimated_log_hr"],
                    mode="markers",
                    name=dlabel,
                    marker=dict(size=9, color=color, line=dict(width=0)),
                    error_y=yerr,
                    hovertemplate=(
                        "Domän: %{fullData.name}<br>"
                        "Kovariat: %{customdata[0]}<br>"
                        "Sant: %{x:.3f}<br>"
                        "Skattat: %{y:.3f}<extra></extra>"
                    ),
                    customdata=np.stack([sub["covariate"].astype(str).values], axis=1),
                )
            )

        # Diagonal reference line
        fig.add_trace(
            go.Scatter(
                x=[lo, hi],
                y=[lo, hi],
                mode="lines",
                name="Perfekt överensstämmelse",
                line=dict(color=get_color("text_tertiary", theme), dash="dot", width=1.5),
                hoverinfo="skip",
                showlegend=False,
            )
        )

        fig.update_layout(
            **get_plotly_base_layout(theme),
            title="Sant mot skattat log(RK)",
            xaxis_title="Sant log(RK)",
            yaxis_title="Skattat log(RK)",
            height=420,
            margin=dict(l=50, r=20, t=50, b=50),
            legend=dict(x=0.02, y=0.98, font=dict(size=11), bgcolor="rgba(0,0,0,0)"),
        )
        fig.update_xaxes(range=[lo, hi])
        fig.update_yaxes(range=[lo, hi])

        render_plotly_chart_box(
            fig,
            caption="Punkter nära diagonalen innebär god återfinning av sanna log(RK).",
            filename="validering_scatter",
            theme=theme,
        )

    with st.expander("Hur fungerar valideringen?"):
        st.markdown("""
**Vad mäter vi?**

Eftersom vi använder simulerad data med kända "sanna" värden, kan vi kontrollera
hur väl modellen återfinner dessa värden.

**Sant mot skattat diagram:**
- Varje punkt representerar en faktor: det sanna värdet (x) mot det skattade värdet (y)
- Punkter nära diagonalen = modellen träffar rätt
- Felstaplar visar osäkerhetsmarginalen
- Färger visar olika domäner (romantisk, arbetsplats, vänskap)

**Täckningsgrad:**
- Andelen faktorer där det sanna värdet hamnar inom osäkerhetsmarginalen
- Förväntat: 95% (om modellen är korrekt)
- >85%: God modell
- 70-85%: Acceptabel
- <70%: Systematiska problem

**Valideringstabell:**
- Grön rad: Sant värde inom marginalen
- Röd rad: Sant värde utanför marginalen
        """)

    # --- Styled validation table ---
    table_df = validation_df.copy()
    table_df = table_df.rename(
        columns={
            "domain": "Domän",
            "covariate": "Kovariat",
            "true_log_hr": "Sant log(RK)",
            "estimated_log_hr": "Skattat log(RK)",
            "abs_error": "Absolut fel",
            "truth_in_ci": "Sanning i KI",
        }
    )
    show_cols = ["Domän", "Kovariat", "Sant log(RK)", "Skattat log(RK)", "Absolut fel", "Sanning i KI"]
    for c in show_cols:
        if c not in table_df.columns:
            render_alert_card(
                "warning",
                "Tabellfel",
                "Valideringstabellen saknar förväntade kolumner.",
            )
            break
    else:
        styled = table_df[show_cols].style.format(
            {
                "Sant log(RK)": "{:.3f}",
                "Skattat log(RK)": "{:.3f}",
                "Absolut fel": "{:.3f}",
            },
            na_rep="—",
        )
        # Apply row coloring based on original truth_in_ci column (now renamed)
        styled = styled.apply(
            lambda r: [
                f"background-color: {get_color('success_bg', theme)}"
                if bool(r["Sanning i KI"])
                else f"background-color: {get_color('danger_bg', theme)}"
            ]
            * len(r),
            axis=1,
        )
        st.dataframe(styled, use_container_width=True, hide_index=True)

        # CSV download
        csv_data = table_df[show_cols].to_csv(index=False).encode("utf-8")
        st.download_button(
            SWEDISH_LABELS["download_csv"],
            csv_data,
            file_name="modellvalidering.csv",
            mime="text/csv",
        )

    # --- Visual 12: Sensitivity strip plot ---
    render_card_header(
        SWEDISH_LABELS["mv_sensitivity_card_title"],
        SWEDISH_LABELS["mv_sensitivity_card_sub"],
        tag=SWEDISH_LABELS["mv_sensitivity_tag"],
    )

    with st.expander("Vad mäter sensitivitetsanalysen?"):
        st.markdown("""
**Varför behövs sensitivitetsanalys?**

Simulerad data beror på slumpmässiga startvärden (frön). Om resultaten varierar
kraftigt mellan olika frön kan vi inte lita på dem. Sensitivitetsanalysen visar
hur stabila våra skattningar är.

**Så tolkar du diagrammet:**

| Observation | Tolkning |
|-------------|----------|
| Punkter tätt samlade | Stabila resultat — vi kan lita på dem |
| Punkter utspridda | Instabila resultat — större osäkerhet |
| Streckad linje | Huvudsimuleringen (frö 42) — referensvärde |

**Vad visar varje punkt?**
Varje punkt representerar median varaktighet från en oberoende simulering
med olika slumpmässigt frö. Om alla punkter ligger nära varandra betyder
det att resultaten inte beror på slumpen i simuleringen.

**Exempel:**
Om romantiska relationer visar median 68-72 månader över 5 simuleringar
(spridning 4 månader), är skattningen stabil.

Om spridningen vore 50-90 månader skulle vi behöva ifrågasätta modellens
tillförlitlighet.

**Regel för stabilitet:**
- Spridning < 10% av medianen = Stabil modell
- Spridning 10-20% = Acceptabel
- Spridning > 20% = Potentiella problem
        """)

    try:
        sens = _load_sensitivity()
    except Exception as e:
        safe_warning(
            "Sensitivitetsfil saknas eller kunde inte läsas.",
            e,
            context="model_validation.load_sensitivity",
        )
        render_error_card(SWEDISH_LABELS["error_load_failed"], str(e))
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    needed_cols = {"seed", "domain", "median_duration"}
    if not needed_cols.issubset(set(sens.columns)):
        render_error_card(
            SWEDISH_LABELS["error_load_failed"],
            "Sensitivitetsdata saknar förväntade kolumner.",
        )
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    sens = sens.copy()
    sens["seed"] = pd.to_numeric(sens["seed"], errors="coerce")
    sens["median_duration"] = pd.to_numeric(sens["median_duration"], errors="coerce")
    sens = sens.dropna(subset=["seed", "domain", "median_duration"])

    fig_s = make_subplots(
        rows=1,
        cols=3,
        shared_yaxes=True,
        subplot_titles=[DOMAIN_LABELS["romantisk"], DOMAIN_LABELS["arbetsplats"], DOMAIN_LABELS["vanskap"]],
    )

    domains = ["romantisk", "arbetsplats", "vanskap"]
    for i, domain in enumerate(domains, start=1):
        sub = sens[sens["domain"] == domain].copy()
        if len(sub) == 0:
            continue
        color = get_color(DOMAIN_TOKENS[domain], theme)

        # Dots per seed (jitter x around each seed index position)
        sub = sub.sort_values("seed")
        x = sub["seed"].astype(int).astype(str)
        fig_s.add_trace(
            go.Scatter(
                x=x,
                y=sub["median_duration"],
                mode="markers",
                marker=dict(size=9, color=color),
                showlegend=False,
                hovertemplate="Frö: %{x}<br>Median: %{y:.1f} mån<extra></extra>",
            ),
            row=1,
            col=i,
        )

        # Horizontal line at seed=42 value
        ref = sub[sub["seed"] == 42]
        if len(ref) > 0:
            yref = float(ref["median_duration"].iloc[0])
            fig_s.add_trace(
                go.Scatter(
                    x=list(x.unique()),
                    y=[yref] * len(x.unique()),
                    mode="lines",
                    line=dict(color=hex_to_rgba(color, 0.6), dash="dot", width=2),
                    showlegend=False,
                    hoverinfo="skip",
                ),
                row=1,
                col=i,
            )

        fig_s.update_xaxes(title_text="Simuleringsfrö", row=1, col=i)

    fig_s.update_layout(
        **get_plotly_base_layout(theme),
        title="Stabilitet över 5 simuleringar",
        yaxis_title="Median varaktighet (månader)",
        height=420,
        margin=dict(l=50, r=20, t=60, b=50),
    )

    render_plotly_chart_box(
        fig_s,
        caption="Varje punkt: oberoende simulering. Smal spridning = stabil medianvaraktighet.",
        filename="sensitivitet",
        theme=theme,
    )

    render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
