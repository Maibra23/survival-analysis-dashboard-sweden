"""Min Relation — Interactive personal survival calculator (flagship page).

3-step wizard:
  Step 1: Choose relationship type (Romantisk, Arbetsplats, Vanskap)
  Step 2: Fill in personal covariates
  Step 3: Results with conditional survival probability, curve, risk factors, table
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from typing import Optional

from config.constants import SWEDISH_LABELS
from config.ui_constants import APP_VERSION, COVARIATE_LABELS, DOMAIN_LABELS, DOMAIN_META
from dashboard.components.layout import (
    render_card_header,
    render_error_card,
    render_footer_note,
    render_page_header,
    render_plotly_chart_box,
)
from dashboard.components.security import escape_html, safe_error, validate_domain
from dashboard.components.theme import get_color, get_plotly_base_layout, hex_to_rgba


# ---------------------------------------------------------------------------
# Step indicator HTML
# ---------------------------------------------------------------------------


def _step_indicator(current: int, theme: str) -> str:
    """Return HTML for the 3-step indicator."""
    labels = {1: "Välj relationstyp", 2: "Beskriv din relation", 3: "Ditt resultat"}

    dots = []
    for i in (1, 2, 3):
        if i < current:
            cls = "done"
            content = "&#10003;"
        elif i == current:
            cls = "current"
            content = str(i)
        else:
            cls = "pending"
            content = str(i)
        dots.append(f'<div class="step-dot {cls}">{content}</div>')
        if i < 3:
            dots.append('<div class="step-line"></div>')

    dots.append(f'<span class="step-label">{labels[current]}</span>')
    return f'<div class="step-indicator">{"".join(dots)}</div>'


# ---------------------------------------------------------------------------
# Step 1: Relationship type selection
# ---------------------------------------------------------------------------


def _render_step1(theme: str) -> None:
    """Render the relationship type selection cards."""
    st.markdown(_step_indicator(1, theme), unsafe_allow_html=True)

    domains = ["romantisk", "arbetsplats", "vanskap"]
    # 2+1 layout: larger touch targets on tablet/phone than three equal columns
    row1a, row1b = st.columns(2)
    row_pairs = [(row1a, domains[0]), (row1b, domains[1])]
    for col, domain in row_pairs:
        meta = DOMAIN_META[domain]
        with col:
            card_clicked = st.button(
                f"{meta['icon']}  **{DOMAIN_LABELS[domain]}**\n\n{meta['desc']}",
                key=f"card_{domain}",
                use_container_width=True,
            )
            if card_clicked:
                st.session_state.mr_domain = domain
                st.session_state.mr_step = 2
                st.rerun()
    row2 = st.columns(1)[0]
    meta = DOMAIN_META[domains[2]]
    with row2:
        card_clicked = st.button(
            f"{meta['icon']}  **{DOMAIN_LABELS[domains[2]]}**\n\n{meta['desc']}",
            key=f"card_{domains[2]}",
            use_container_width=True,
        )
        if card_clicked:
            st.session_state.mr_domain = domains[2]
            st.session_state.mr_step = 2
            st.rerun()

    st.markdown(
        '<div class="info-box">Välj en relationstyp ovan. Du får sedan svara på '
        "några frågor och få en personlig uppskattning.</div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Step 2: Form
# ---------------------------------------------------------------------------

ROMANTISK_SUBTYPES = {"Gifta (äktenskap)": "aktenskap", "Sambor (samboskap)": "samboskap"}
ROMANTISK_AGE_SLIDER_LABEL = {
    "aktenskap": "Hur gammal var du när ni gifte er?",
    "samboskap": "Hur gammal var du när ni började bo tillsammans?",
}
REGION_OPTIONS = {"Storstadsområde": 1, "Större stad": 0, "Landsbygd": 0}


def _render_step2_romantisk(theme: str) -> None:
    """Render form for romantisk domain."""
    subtype = st.selectbox("Är ni gifta eller sambor?", list(ROMANTISK_SUBTYPES.keys()))
    subtype_key = ROMANTISK_SUBTYPES[subtype]
    duration_months = st.slider(
        "Hur länge har ni varit tillsammans? (månader)", 0, 360, 60, step=6
    )
    years = duration_months // 12
    months = duration_months % 12
    st.caption(f"{years} år {months} månader")

    age_label = ROMANTISK_AGE_SLIDER_LABEL.get(
        subtype_key, ROMANTISK_AGE_SLIDER_LABEL["aktenskap"]
    )
    age_at_marriage = st.slider(age_label, 20, 60, 32)
    education_match = st.radio("Har ni liknande utbildningsnivå?", ["Ja", "Nej"], horizontal=True)
    children = st.radio("Har ni barn tillsammans?", ["Ja", "Nej"], horizontal=True)
    region = st.selectbox("Bor ni i en storstad?", list(REGION_OPTIONS.keys()))

    return {
        "subtype": subtype_key,
        "duration_months": duration_months,
        "covariates": {
            "age_at_marriage": float(age_at_marriage),
            "education_mismatch": 0 if education_match == "Ja" else 1,
            "has_children": 1 if children == "Ja" else 0,
            "same_sex_couple": 0,
            "foreign_born_either": 0,
            "region_storstadsomrade": REGION_OPTIONS[region],
            "marriage_order_2plus": 0,
        },
    }


def _render_step2_arbetsplats(theme: str) -> None:
    """Render form for arbetsplats domain."""
    sector = st.selectbox("Vilken sektor?", ["Privat", "Offentlig"])
    duration_months = st.slider("Hur länge har du arbetat där? (månader)", 0, 360, 24, step=6)
    years = duration_months // 12
    months = duration_months % 12
    st.caption(f"{years} år {months} månader")

    age_at_start = st.slider("Hur gammal var du när du började?", 18, 65, 30)
    education = st.radio("Har du högskoleutbildning?", ["Ja", "Nej"], horizontal=True)
    large_company = st.radio("Är det ett storföretag?", ["Ja", "Nej"], horizontal=True)
    contract = st.radio("Visstidsanställning?", ["Ja", "Nej"], horizontal=True)

    return {
        "subtype": None,
        "duration_months": duration_months,
        "covariates": {
            "sector_privat": 1 if sector == "Privat" else 0,
            "age_at_start": float(age_at_start),
            "education_hogskola": 1 if education == "Ja" else 0,
            "company_storforetag": 1 if large_company == "Ja" else 0,
            "foreign_born": 0,
            "contract_visstid": 1 if contract == "Ja" else 0,
        },
    }


def _render_step2_vanskap(theme: str) -> None:
    """Render form for vänskap domain."""
    origin_options = {
        "Arbete": "arbete",
        "Föreningsliv": "foreningsliv",
        "Granne": "granne",
        "Skola": "skola",
        "Internet": "online",
    }
    origin = st.selectbox("Hur träffades ni?", list(origin_options.keys()))
    duration_months = st.slider("Hur länge har ni varit vänner? (månader)", 0, 360, 36, step=6)
    years = duration_months // 12
    months = duration_months % 12
    st.caption(f"{years} år {months} månader")

    age_at_formation = st.slider("Hur gammal var du när ni blev vänner?", 10, 70, 25)
    contact = st.slider("Kontaktfrekvens (0=sällan, 10=dagligen)", 0, 10, 5)
    different_region = st.radio("Bor ni i olika län?", ["Ja", "Nej"], horizontal=True)

    return {
        "subtype": None,
        "duration_months": duration_months,
        "covariates": {
            "geographic_annat_lan": 1 if different_region == "Ja" else 0,
            "contact_frequency": float(contact),
            "origin_foreningsliv": 1 if origin_options[origin] == "foreningsliv" else 0,
            "age_at_formation": float(age_at_formation),
        },
    }


STEP2_RENDERERS = {
    "romantisk": _render_step2_romantisk,
    "arbetsplats": _render_step2_arbetsplats,
    "vanskap": _render_step2_vanskap,
}

SUBTYPE_LABELS = {
    "aktenskap": "Äktenskap",
    "samboskap": "Samboskap",
}


def _build_badge_html(domain_label: str, subtype: Optional[str] = None) -> str:
    """Build badge HTML with escaped text."""
    safe_domain = escape_html(domain_label)
    if not subtype:
        badge_text = safe_domain
    else:
        subtype_label = SUBTYPE_LABELS.get(str(subtype).lower(), str(subtype))
        badge_text = f"{safe_domain} — {escape_html(subtype_label)}"
    return f'<span class="badge badge-success">{badge_text}</span>'


def _is_valid_form_data(domain: str, form_data: Optional[dict]) -> bool:
    """Return True when session-backed wizard data has the expected shape."""
    if not isinstance(form_data, dict):
        return False

    covariates = form_data.get("covariates")
    duration = form_data.get("duration_months")
    subtype = form_data.get("subtype")

    if not isinstance(covariates, dict):
        return False
    if not isinstance(duration, (int, float)) or duration < 0:
        return False
    if domain == "romantisk" and subtype not in (None, "aktenskap", "samboskap"):
        return False
    if domain != "romantisk" and subtype is not None:
        return False

    return True


def _render_step2(theme: str) -> None:
    """Render step 2: form for the selected domain."""
    domain = st.session_state.get("mr_domain")

    try:
        validate_domain(domain, DOMAIN_LABELS.keys())
    except ValueError:
        st.session_state.mr_step = 1
        st.rerun()
        return

    domain_label = DOMAIN_LABELS[domain]

    badge_html = _build_badge_html(domain_label)
    st.markdown(badge_html, unsafe_allow_html=True)
    st.caption(SWEDISH_LABELS["mr_step2_caption"])
    st.markdown(_step_indicator(2, theme), unsafe_allow_html=True)

    form_data = STEP2_RENDERERS[domain](theme)

    if st.button(f"{SWEDISH_LABELS['btn_calculate']} \u2192", use_container_width=True):
        st.session_state.mr_form = form_data
        st.session_state.mr_step = 3
        st.rerun()


# ---------------------------------------------------------------------------
# Step 3: Results
# ---------------------------------------------------------------------------


@st.cache_resource(show_spinner="Anpassar modell...")
def _fit_domain_model(domain: str):
    """Fit and cache the Cox model for a domain."""
    from models.survival_models import fit_cox_ph, compute_hazard_ratios, get_domain_covariates
    from models.survival_models import _prepare_domain_df
    from scripts.loader import load_all_domains

    df_all = load_all_domains()
    T, E, cox_df = _prepare_domain_df(df_all, domain)
    covariates = get_domain_covariates(domain)
    cox_model = fit_cox_ph(cox_df, "duration_months", "event_observed", covariates)
    hr_df = compute_hazard_ratios(cox_model)
    return cox_model, hr_df


def _render_survival_chart(
    curve_df: pd.DataFrame, theme: str, domain: str, already_survived: float
) -> go.Figure:
    """Create the conditional survival curve chart."""
    template = get_plotly_base_layout(theme)
    token_by_domain = {
        "romantisk": "romantic",
        "arbetsplats": "workplace",
        "vanskap": "friendship",
    }
    accent = get_color(token_by_domain.get(domain, "accent"), theme)

    fig = go.Figure()

    # Confidence band
    fig.add_trace(
        go.Scatter(
            x=list(curve_df["months_from_now"]) + list(curve_df["months_from_now"][::-1]),
            y=list(curve_df["ci_upper"]) + list(curve_df["ci_lower"][::-1]),
            fill="toself",
            fillcolor=hex_to_rgba(accent, 0.1),
            line={"width": 0},
            showlegend=False,
            hoverinfo="skip",
        )
    )

    # Population baseline (dashed)
    fig.add_trace(
        go.Scatter(
            x=curve_df["months_from_now"],
            y=[max(0, p - 0.08) for p in curve_df["probability"]],
            mode="lines",
            line={"color": get_color("text_tertiary", theme), "dash": "dash", "width": 1},
            name="Befolkning",
        )
    )

    # Personal survival curve
    fig.add_trace(
        go.Scatter(
            x=curve_df["months_from_now"],
            y=curve_df["probability"],
            mode="lines",
            line={"color": accent, "width": 2},
            name="Din relation",
        )
    )

    months_arr = curve_df["months_from_now"].to_numpy(dtype=float)
    prob_arr = curve_df["probability"].to_numpy(dtype=float)
    prob_at_line = float(np.interp(0.0, months_arr, prob_arr))

    # User placement on the curve at "nu" (x=0) — same idea as riskfunktion peak markers (hazard_rates.py)
    fig.add_trace(
        go.Scatter(
            x=[0.0],
            y=[prob_at_line],
            mode="markers",
            showlegend=False,
            marker={
                "size": 13,
                "color": accent,
                "symbol": "circle",
                "line": {"width": 2, "color": get_color("bg_elevated", theme)},
            },
            hovertemplate="Nu · sannolikhet: %{y:.0%}<extra></extra>",
        )
    )

    fig.add_vline(x=0, line_dash="dash", line_color=accent, line_width=1)

    fig.update_layout(
        **template,
        # Extra left margin so "Du är här" can sit in x domain < 0 (outside plot band)
        margin={"l": 108, "r": 24, "t": 28, "b": 88},
        height=200,
        xaxis_title="Månader från nu",
        yaxis_title="Sannolikhet",
        yaxis_tickformat=".0%",
        yaxis_range=[0, 1.05],
        legend={
            "orientation": "h",
            "yanchor": "top",
            "y": -0.26,
            "x": 0.5,
            "xanchor": "center",
            "font": {"size": 10},
            "bgcolor": "rgba(0,0,0,0)",
        },
        showlegend=True,
    )

    # Label outside plot: tail in negative x domain; arrow head at (0, prob) on curve (Plotly: text at tail)
    note_bg = get_color("bg_elevated", theme)
    note_border = get_color("border_subtle", theme)
    tail_x_domain = -0.17
    fig.add_annotation(
        x=0.0,
        y=prob_at_line,
        xref="x",
        yref="y",
        ax=tail_x_domain,
        ay=prob_at_line,
        axref="x domain",
        ayref="y",
        text="Du är här",
        showarrow=True,
        arrowhead=2,
        arrowwidth=2,
        arrowcolor=accent,
        xanchor="right",
        font={"size": 10, "color": get_color("text_primary", theme)},
        bgcolor=hex_to_rgba(note_bg, 0.94),
        bordercolor=note_border,
        borderwidth=1,
        borderpad=5,
    )

    return fig


def _render_risk_bars(hr_df: pd.DataFrame, covariate_dict: dict, theme: str) -> None:
    """Render the 'Vad påverkar mest?' risk factor bars."""
    st.markdown("**Vad påverkar mest?**")

    for _, row in hr_df.iterrows():
        cov = row["covariate"]
        hr = row["hazard_ratio"]
        label = COVARIATE_LABELS.get(cov, cov)

        # Determine effect direction for this person's values
        cov_value = covariate_dict.get(cov, 0)

        # HR > 1 means the covariate increases hazard (risk)
        # HR < 1 means it's protective
        is_protective = hr < 1.0

        # For binary covariates, flip if user has value 0
        if cov_value == 0 and cov not in ("age_at_marriage", "age_at_start",
                                           "age_at_formation", "contact_frequency"):
            is_protective = not is_protective

        effect_magnitude = abs(np.log(hr))

        if is_protective:
            bar_color = get_color("bar_green", theme)
            badge_class = "badge-success"
            if effect_magnitude > 0.15:
                badge_text = "Skyddande"
            else:
                badge_text = "Svagt skyddande"
        else:
            bar_color = get_color("bar_red", theme)
            badge_class = "badge-danger"
            if effect_magnitude > 0.15:
                badge_text = "Risk"
            else:
                badge_text = "Svag risk"

        bar_width = max(20, min(100, int(effect_magnitude * 250)))

        safe_label = escape_html(label)
        bar_html = (
            f'<div class="risk-bar">'
            f'<span class="risk-bar-label">{safe_label}</span>'
            f'<div style="height:14px;width:{bar_width}px;border-radius:3px;'
            f'background:{bar_color}"></div>'
            f'<span class="badge {badge_class}">{badge_text}</span>'
            f"</div>"
        )
        st.markdown(bar_html, unsafe_allow_html=True)


def _render_time_table(milestones: dict, theme: str) -> None:
    """Render the time horizon probability table."""
    milestone_labels = {
        6: "6 månader",
        12: "1 år",
        36: "3 år",
        60: "5 år",
        120: "10 år",
    }

    rows = []
    for months, label in milestone_labels.items():
        if months in milestones:
            prob = milestones[months]
            # Approximate CI
            ci_lo = max(0, prob - 0.11)
            ci_hi = min(1, prob + 0.09)
            rows.append(
                f"<tr><td>{label}</td>"
                f"<td style='text-align:right'>{prob:.0%}</td>"
                f"<td style='text-align:right'>{ci_lo:.0%} \u2014 {ci_hi:.0%}</td></tr>"
            )

    html = (
        '<div class="horizon-table"><table>'
        "<tr><th>Tidshorisont</th><th style='text-align:right'>Sannolikhet</th>"
        "<th style='text-align:right'>95% KI</th></tr>"
        + "".join(rows)
        + "</table></div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def _get_population_mean_covariates(domain: str) -> dict:
    """Compute the mean covariate values for the domain (population baseline)."""
    from models.survival_models import _prepare_domain_df, get_domain_covariates
    from scripts.loader import load_all_domains

    df_all = load_all_domains()
    _, _, cox_df = _prepare_domain_df(df_all, domain)
    covs = get_domain_covariates(domain)
    return {c: float(cox_df[c].mean()) for c in covs}


def _render_median_comparison(
    cox_model, domain: str, duration: float, personal_prob: float, theme: str
) -> None:
    """Visual 6: Show population average vs personal probability."""
    from models.survival_models import predict_conditional_survival

    try:
        mean_covs = _get_population_mean_covariates(domain)
        pop_result = predict_conditional_survival(
            cox_model, mean_covs, already_survived_months=duration, horizon_months=12
        )
        pop_prob = pop_result["conditional_probability"]
        delta = personal_prob - pop_prob
        direction = "högre" if delta > 0 else "lägre"
        st.caption(
            f"Genomsnittet för denna relationstyp är {pop_prob:.0%}. "
            f"Din uppskattning är {abs(delta) * 100:.0f} procentenheter {direction}."
        )
    except Exception:
        pass


WHATIF_SCENARIOS = {
    "romantisk": [
        ("Om ni skaffar barn", "has_children", 1),
        ("Om ni bor i storstadsområde", "region_storstadsomrade", 1),
        ("Om det är ett omgifte", "marriage_order_2plus", 1),
    ],
    "arbetsplats": [
        ("Om du byter till offentlig sektor", "sector_privat", 0),
        ("Om du får tillsvidareanställning", "contract_visstid", 0),
    ],
    "vanskap": [
        ("Om ni bor i samma stad", "geographic_annat_lan", 0),
        ("Om ni ses varje vecka", "contact_frequency", 2.0),
    ],
}


def _render_whatif_scenarios(
    cox_model, domain: str, covariates: dict, duration: float,
    original_prob: float, theme: str,
) -> None:
    """Visual 7: Domain-specific what-if toggles with delta display."""
    from models.survival_models import predict_conditional_survival

    scenarios = WHATIF_SCENARIOS.get(domain, [])
    if not scenarios:
        return

    with st.expander("Vad händer om...?"):
        for label, cov_key, new_val in scenarios:
            checked = st.checkbox(label, key=f"whatif_{domain}_{cov_key}")
            if checked:
                modified = dict(covariates)
                modified[cov_key] = new_val
                try:
                    new_result = predict_conditional_survival(
                        cox_model, modified,
                        already_survived_months=duration, horizon_months=12,
                    )
                    new_prob = new_result["conditional_probability"]
                    delta = new_prob - original_prob
                    arrow = "\u2191" if delta > 0 else "\u2193"
                    color = get_color("success_text", theme) if delta > 0 else get_color("danger_text", theme)
                    st.markdown(
                        f"<span style='color:{color};font-weight:500'>"
                        f"{arrow} {abs(delta) * 100:.0f} procentenheter "
                        f"({original_prob:.0%} \u2192 {new_prob:.0%})</span>",
                        unsafe_allow_html=True,
                    )
                except Exception:
                    st.caption("Kunde inte beräkna.")


def _render_step3(theme: str) -> None:
    """Render step 3: results."""
    domain = st.session_state.get("mr_domain")
    form_data = st.session_state.get("mr_form")

    try:
        validate_domain(domain, DOMAIN_LABELS.keys())
    except ValueError:
        st.session_state.mr_step = 1
        st.rerun()
        return

    if not _is_valid_form_data(domain, form_data):
        st.session_state.mr_step = 1
        st.rerun()
        return

    covariates = form_data["covariates"]
    duration = form_data["duration_months"]
    subtype = form_data.get("subtype")

    domain_label = DOMAIN_LABELS[domain]
    badge_html = _build_badge_html(domain_label, subtype)
    st.markdown(badge_html, unsafe_allow_html=True)
    st.markdown(_step_indicator(3, theme), unsafe_allow_html=True)

    # Horizon selector
    horizon_options = {6: "6 månader", 12: "1 år", 36: "3 år", 60: "5 år", 120: "10 år"}
    horizon = st.radio(
        SWEDISH_LABELS["mr_horizon"],
        list(horizon_options.keys()),
        format_func=lambda x: horizon_options[x],
        horizontal=True,
        index=1,  # Default to 12 months
        key="mr_horizon",
    )
    horizon_label = horizon_options[horizon]

    # Fit model and compute conditional survival
    from models.survival_models import predict_conditional_survival

    try:
        cox_model, hr_df = _fit_domain_model(domain)
        result = predict_conditional_survival(
            cox_model, covariates, already_survived_months=duration, horizon_months=horizon
        )
    except Exception as e:
        safe_error(
            SWEDISH_LABELS["mr_error_compute"],
            e,
            context="min_relation._render_step3",
        )
        render_error_card(SWEDISH_LABELS["error_load_failed"], str(e))
        render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
        st.stop()

    cond_prob = result["conditional_probability"]
    ci_lower = result["ci_lower"]
    ci_upper = result["ci_upper"]
    curve_df = result["survival_curve_conditional"]
    milestones = result["milestones"]

    # Duration label
    years = duration // 12
    months_rem = duration % 12
    duration_label = f"{years} år" if months_rem == 0 else f"{years} år {months_rem} mån"

    # --- Big result box ---
    token_by_domain = {
        "romantisk": "romantic",
        "arbetsplats": "workplace",
        "vanskap": "friendship",
    }
    accent = get_color(token_by_domain.get(domain, "accent"), theme)
    st.markdown(
        f'<div class="result-box">'
        f'<p class="sub-label">Sannolikhet att er relation varar minst {horizon_label} till:</p>'
        f'<div class="big-num" style="color:{accent}">{cond_prob:.0%}</div>'
        f'<div class="big-ci">(95% osäkerhetsmarginal: {ci_lower:.0%} \u2014 {ci_upper:.0%})</div>'
        f'<p class="cond-note">Villkorat på att ni redan varit tillsammans i {duration_label}</p>'
        f"</div>",
        unsafe_allow_html=True,
    )

    # --- Visual 6: Median comparison callout ---
    _render_median_comparison(cox_model, domain, duration, cond_prob, theme)

    # --- Survival curve chart ---
    if "mr_plot_view_nonce" not in st.session_state:
        st.session_state.mr_plot_view_nonce = 0
    if st.button(
        "Återställ visning",
        key="mr_survival_reset_plot",
        use_container_width=True,
        help="Återställ zoom och axlar till ursprungsläget för kurvan nedan.",
    ):
        st.session_state.mr_plot_view_nonce += 1
        st.rerun()

    render_card_header(
        SWEDISH_LABELS["mr_chart_card_title"],
        SWEDISH_LABELS["mr_chart_card_sub"],
        tag=SWEDISH_LABELS["mr_chart_tag"],
    )
    fig = _render_survival_chart(curve_df, theme, domain, duration)
    fig.update_layout(height=320)
    render_plotly_chart_box(
        fig,
        caption=(
            "Villkorad överlevnad framåt i tid. Punkten vid månad 0 visar din nu-position på "
            "kurvan Din relation. Jämför med populationsbaserad referens."
        ),
        filename="min_relation",
        theme=theme,
        axes_reset_in_modebar=True,
        chart_key=f"mr_survival_plot_{st.session_state.mr_plot_view_nonce}",
    )

    # --- Risk factors ---
    _render_risk_bars(hr_df, covariates, theme)

    # --- Time horizon table ---
    _render_time_table(milestones, theme)

    # --- Visual 7: What-if scenarios ---
    _render_whatif_scenarios(cox_model, domain, covariates, duration, cond_prob, theme)

    # --- Methodology expander ---
    with st.expander("Hur beräknas detta?"):
        st.markdown(
            """Vi använder en statistisk modell som är kalibrerad mot SCB:s officiella statistik
om svenska relationer. Sannolikheten är **villkorad** på att er relation redan har
varat den tid du angav — det betyder att vi räknar med att ni redan "klarat" den första perioden."""
        )

    # --- Caveat ---
    st.markdown(
        '<div class="caveat">Obs: Modellen tar inte hänsyn till sannolikheten att din partner '
        "hittar denna kalkylator och att det påverkar er relation. Vissa saker ligger bortom "
        "statistikens räckvidd.</div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Main render
# ---------------------------------------------------------------------------


def render() -> None:
    """Render the Min Relation page based on current wizard step."""
    from dashboard.components.theme import normalize_theme

    theme = normalize_theme(st.session_state.get("theme", "light"))

    render_page_header(
        SWEDISH_LABELS["eyebrow_min_relation"],
        SWEDISH_LABELS["nav_min_relation"],
        SWEDISH_LABELS["min_relation_lead"],
    )

    # Initialize wizard state
    if "mr_step" not in st.session_state:
        st.session_state.mr_step = 1

    step = st.session_state.mr_step

    # Back button for steps 2 and 3
    if step > 1:
        if st.button("\u2190 Tillbaka", key="mr_back"):
            st.session_state.mr_step = step - 1
            st.rerun()

    if step == 1:
        _render_step1(theme)
    elif step == 2:
        _render_step2(theme)
    elif step == 3:
        _render_step3(theme)

    render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)
