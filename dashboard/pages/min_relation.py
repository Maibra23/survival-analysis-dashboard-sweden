"""Min Relation: interactive conditional survival calculator (flagship page).

Three-stage workflow:
  1. Choose relationship category
  2. Describe the relationship (grouped inputs with a live summary)
  3. Results: conditional survival estimate with CI, trajectory, covariate
     contributions, horizon table and a one-variable what-if comparison

Every number on this page is output from the fitted Cox model via
``predict_conditional_survival`` or derived from the model coefficients.
The population reference is the model prediction for the mean covariate
profile; no offsets or approximate intervals are invented here.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from typing import Optional

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config.constants import SWEDISH_LABELS
from config.ui_constants import COVARIATE_LABELS, DOMAIN_LABELS, DOMAIN_META, MODEL_LABELS, SIMULATED_PERIOD_NOTE
from dashboard.components.charts import (
    CurveSeries,
    DOMAIN_DASH,
    apply_chart_theme,
    curve_figure,
    domain_color,
)
from dashboard.components.formatting import (
    NBSP,
    fmt_hr,
    fmt_int,
    fmt_interval,
    fmt_num,
    fmt_p,
    fmt_pct,
    fmt_years_months,
)
from dashboard.components.layout import (
    confirm_dialog,
    render_chart,
    render_notice,
    render_page_footer,
    render_page_header,
    render_section_heading,
    render_table,
    status_badge_html,
)
from dashboard.components.security import escape_html, safe_error, validate_domain
from dashboard.components.theme import current_theme, get_color, hex_to_rgba
from models.derived_metrics import covariate_contributions

# ---------------------------------------------------------------------------
# Static configuration
# ---------------------------------------------------------------------------

ROMANTISK_SUBTYPES = {"Gifta (äktenskap)": "aktenskap", "Sambor (samboskap)": "samboskap"}
ROMANTISK_AGE_SLIDER_LABEL = {
    "aktenskap": "Din ålder när ni gifte er",
    "samboskap": "Din ålder när ni flyttade ihop",
}
REGION_OPTIONS = {"Storstadsområde": 1, "Större stad": 0, "Landsbygd": 0}

SUBTYPE_LABELS = {
    "aktenskap": "Äktenskap",
    "samboskap": "Samboskap",
}

HORIZON_OPTIONS = {6: "6 månader", 12: "1 år", 36: "3 år", 60: "5 år", 120: "10 år"}

# Covariates the form does not ask about; they are set to the reference level.
FIXED_COVARIATES = {
    "romantisk": ["same_sex_couple", "foreign_born_either"],
    "arbetsplats": ["foreign_born"],
    "vanskap": [],
}

CONTINUOUS = {"age_at_marriage", "age_at_start", "age_at_formation", "contact_frequency"}

BINARY_TEXT = {
    "education_mismatch": ("Liknande utbildningsnivå", "Olika utbildningsnivå"),
    "has_children": ("Inga gemensamma barn", "Gemensamma barn"),
    "region_storstadsomrade": ("Utanför storstadsområde", "Storstadsområde"),
    "marriage_order_2plus": ("Första äktenskapet", "Omgifte"),
    "same_sex_couple": ("Par av olika kön", "Samkönat par"),
    "foreign_born_either": ("Båda födda i Sverige", "Någon utrikes född"),
    "sector_privat": ("Offentlig sektor", "Privat sektor"),
    "education_hogskola": ("Ingen högskoleutbildning", "Högskoleutbildning"),
    "company_storforetag": ("Mindre arbetsgivare", "Storföretag"),
    "foreign_born": ("Född i Sverige", "Utrikes född"),
    "contract_visstid": ("Tillsvidareanställning", "Visstidsanställning"),
    "geographic_annat_lan": ("Samma län", "Olika län"),
    "origin_foreningsliv": ("Träffades på annat sätt", "Träffades via föreningsliv"),
}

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
        ("Om ni bor i samma län", "geographic_annat_lan", 0),
        ("Om kontaktfrekvensen är 2 på skalan", "contact_frequency", 2.0),
    ],
}

WHATIF_EDITABLE = {
    "romantisk": ["age_at_marriage", "education_mismatch", "has_children", "region_storstadsomrade", "marriage_order_2plus"],
    "arbetsplats": ["sector_privat", "age_at_start", "education_hogskola", "company_storforetag", "contract_visstid"],
    "vanskap": ["geographic_annat_lan", "contact_frequency", "origin_foreningsliv", "age_at_formation"],
}
CONTINUOUS_RANGE = {
    "age_at_marriage": (20, 60),
    "age_at_start": (18, 65),
    "age_at_formation": (10, 70),
    "contact_frequency": (0, 10),
}

DOMAIN_COPY = {
    "romantisk": {
        "title": "Romantisk relation",
        "duration_q": "Hur länge har ni varit tillsammans?",
        "outcome": "relationen pågår",
    },
    "arbetsplats": {
        "title": "Anställning",
        "duration_q": "Hur länge har du varit anställd där?",
        "outcome": "anställningen pågår",
    },
    "vanskap": {
        "title": "Vänskap",
        "duration_q": "Hur länge har ni varit vänner?",
        "outcome": "vänskapen pågår",
    },
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _stepper(current: int) -> str:
    labels = {1: "Välj relationstyp", 2: "Beskriv relationen", 3: "Resultat"}
    items = []
    for i in (1, 2, 3):
        cls = "is-done" if i < current else ("is-current" if i == current else "")
        state = "klart" if i < current else ("aktuellt steg" if i == current else "kommande")
        num = "" if i < current else str(i)
        aria = ' aria-current="step"' if i == current else ""
        items.append(
            f'<li class="sa-step {cls}"{aria}><span class="dot" aria-hidden="true">{num}</span>'
            f'{labels[i]}<span class="sr-only"> ({state})</span></li>'
        )
    return f'<ol class="sa-stepper" aria-label="Steg i beräkningen">{"".join(items)}</ol>'


def _build_badge_html(domain_label: str, subtype: Optional[str] = None) -> str:
    """Build badge HTML with escaped text."""
    safe_domain = escape_html(domain_label)
    if not subtype:
        badge_text = safe_domain
    else:
        subtype_label = SUBTYPE_LABELS.get(str(subtype).lower(), str(subtype))
        badge_text = f"{safe_domain}, {escape_html(subtype_label)}"
    return f'<span class="sa-badge sa-badge--info">{badge_text}</span>'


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


def _value_text(cov: str, value: float) -> str:
    if cov in BINARY_TEXT:
        return BINARY_TEXT[cov][1 if float(value) >= 0.5 else 0]
    if cov == "contact_frequency":
        return f"{fmt_num(value, 0)} av 10"
    return f"{fmt_num(value, 0)}{NBSP}år"


def _prev(key: str, default):
    """Previous answer (when returning from results) or default."""
    form = st.session_state.get("mr_form") or {}
    if key == "duration_months":
        return form.get("duration_months", default)
    if key == "subtype":
        return form.get("subtype", default)
    return (form.get("covariates") or {}).get(key, default)


def _duration_input(question: str, default_months: int) -> int:
    st.markdown(f"**{question}**")
    c1, c2 = st.columns(2)
    d_years, d_months = divmod(int(_prev("duration_months", default_months)), 12)
    with c1:
        years = st.number_input("År", min_value=0, max_value=30, value=min(d_years, 30), step=1, key="mr_dur_years")
    with c2:
        months = st.number_input("Månader", min_value=0, max_value=11, value=d_months, step=1, key="mr_dur_months")
    total = int(min(360, years * 12 + months))
    st.caption(
        "Beräkningen villkoras på denna tid: relationen har redan pågått så här länge. "
        "Modellens underlag sträcker sig upp till 240 månader (360 för anställning)."
    )
    return total


def _yes_no(label: str, key: str, value_yes_default: bool, help_text: str) -> bool:
    opts = ["Ja", "Nej"]
    idx = 0 if value_yes_default else 1
    return st.radio(label, opts, index=idx, horizontal=True, key=key, help=help_text) == "Ja"


# ---------------------------------------------------------------------------
# Step 1
# ---------------------------------------------------------------------------


def _render_step1(theme: str) -> None:
    st.markdown(_stepper(1), unsafe_allow_html=True)
    render_section_heading(
        "Vilken relation vill du beräkna?",
        "Varje relationstyp har en egen modell anpassad till 10 000 simulerade relationer.",
    )
    selected = st.session_state.get("mr_domain")
    cols = st.columns(3, gap="medium")
    for col, domain in zip(cols, ["romantisk", "arbetsplats", "vanskap"]):
        meta = DOMAIN_META[domain]
        sel = " is-selected" if selected == domain else ""
        with col:
            st.markdown(
                f'<div class="sa-select-card{sel}" style="--sa-series:{domain_color(domain, theme)}">'
                f"<h3>{escape_html(DOMAIN_LABELS[domain])}</h3>"
                f"<p>{escape_html(meta['long'])}</p>"
                f'<div class="sa-select-meta">Modell: Cox, n = 10{NBSP}000</div>'
                f'<div class="sa-select-meta">{escape_html(meta["calibration"])}</div></div>',
                unsafe_allow_html=True,
            )
            if st.button(
                f"Välj {DOMAIN_LABELS[domain].lower()}",
                key=f"card_{domain}",
                width="stretch",
                type="primary" if selected == domain else "secondary",
            ):
                if selected != domain:
                    st.session_state.mr_form = None
                st.session_state.mr_domain = domain
                st.session_state.mr_step = 2
                st.rerun()


# ---------------------------------------------------------------------------
# Step 2: grouped forms
# ---------------------------------------------------------------------------


def _render_step2_romantisk(theme: str) -> dict:
    """Form for the romantic domain. Returns form data."""
    with st.container(border=True):
        st.markdown("##### Relationen")
        sub_default = _prev("subtype", "aktenskap")
        sub_labels = list(ROMANTISK_SUBTYPES.keys())
        subtype = st.radio(
            "Är ni gifta eller sambor?", sub_labels, horizontal=True, key="mr_subtype",
            index=0 if sub_default == "aktenskap" else 1,
            help="Romantiska relationer modelleras gemensamt; valet styr frågornas formulering.",
        )
        subtype_key = ROMANTISK_SUBTYPES[subtype]
        duration_months = _duration_input(DOMAIN_COPY["romantisk"]["duration_q"], 60)
    with st.container(border=True):
        st.markdown("##### Bakgrund vid relationens start")
        age = st.slider(
            ROMANTISK_AGE_SLIDER_LABEL[subtype_key], 20, 60, int(_prev("age_at_marriage", 32)), key="mr_age",
            help="Ingår som kontinuerlig variabel. I den simulerade datan är högre ålder vid start förknippad med lägre risk.",
        )
        same_edu = _yes_no("Har ni liknande utbildningsnivå?", "mr_edu", _prev("education_mismatch", 0) == 0,
                           "Olika utbildningsnivå kodas som 1 i modellen.")
        remarriage = False
        if subtype_key == "aktenskap":
            remarriage = _yes_no("Är det ett omgifte för någon av er?", "mr_remarriage", _prev("marriage_order_2plus", 0) == 1,
                                 "Andra eller senare äktenskapet kodas som 1.")
    with st.container(border=True):
        st.markdown("##### Hushåll och boende")
        children = _yes_no("Har ni gemensamma barn?", "mr_children", _prev("has_children", 1) == 1,
                           "Gemensamma barn kodas som 1.")
        region_labels = list(REGION_OPTIONS.keys())
        region_default = 0 if _prev("region_storstadsomrade", 1) == 1 else 1
        region = st.selectbox("Var bor ni?", region_labels, index=region_default, key="mr_region",
                              help="Modellen skiljer bara mellan storstadsområde och övriga regioner.")

    return {
        "subtype": subtype_key,
        "duration_months": duration_months,
        "covariates": {
            "age_at_marriage": float(age),
            "education_mismatch": 0 if same_edu else 1,
            "has_children": 1 if children else 0,
            "same_sex_couple": 0,
            "foreign_born_either": 0,
            "region_storstadsomrade": REGION_OPTIONS[region],
            "marriage_order_2plus": 1 if remarriage else 0,
        },
    }


def _render_step2_arbetsplats(theme: str) -> dict:
    """Form for the workplace domain."""
    with st.container(border=True):
        st.markdown("##### Anställningen")
        duration_months = _duration_input(DOMAIN_COPY["arbetsplats"]["duration_q"], 24)
        sector = st.radio("Sektor", ["Privat", "Offentlig"], horizontal=True, key="mr_sector",
                          index=0 if _prev("sector_privat", 1) == 1 else 1, help="Privat sektor kodas som 1.")
        visstid = _yes_no("Är anställningen tidsbegränsad (visstid)?", "mr_visstid", _prev("contract_visstid", 0) == 1,
                          "Visstidsanställning kodas som 1.")
        large = _yes_no("Är arbetsgivaren ett storföretag?", "mr_large", _prev("company_storforetag", 0) == 1,
                        "Storföretag kodas som 1, övriga storlekar som 0.")
    with st.container(border=True):
        st.markdown("##### Bakgrund")
        age = st.slider("Din ålder när anställningen började", 18, 65, int(_prev("age_at_start", 30)), key="mr_age_start",
                        help="Ingår som kontinuerlig variabel.")
        edu = _yes_no("Har du högskoleutbildning?", "mr_hogskola", _prev("education_hogskola", 1) == 1,
                      "Kort eller lång högskoleutbildning kodas som 1.")
    return {
        "subtype": None,
        "duration_months": duration_months,
        "covariates": {
            "sector_privat": 1 if sector == "Privat" else 0,
            "age_at_start": float(age),
            "education_hogskola": 1 if edu else 0,
            "company_storforetag": 1 if large else 0,
            "foreign_born": 0,
            "contract_visstid": 1 if visstid else 0,
        },
    }


def _render_step2_vanskap(theme: str) -> dict:
    """Form for the friendship domain."""
    origin_options = {"Arbete": "arbete", "Föreningsliv": "foreningsliv", "Granne": "granne", "Skola": "skola", "Internet": "online"}
    with st.container(border=True):
        st.markdown("##### Vänskapen")
        duration_months = _duration_input(DOMAIN_COPY["vanskap"]["duration_q"], 36)
        origin_labels = list(origin_options.keys())
        origin_default = 1 if _prev("origin_foreningsliv", 0) == 1 else 0
        origin = st.selectbox("Hur träffades ni?", origin_labels, index=origin_default, key="mr_origin",
                              help="Modellen skiljer mellan föreningsliv och övriga sätt att träffas.")
        contact = st.slider("Hur ofta har ni kontakt?", 0, 10, int(_prev("contact_frequency", 5)), key="mr_contact",
                            help="Skala från 0 (sällan) till 10 (dagligen). Ingår som kontinuerlig variabel.")
    with st.container(border=True):
        st.markdown("##### Bakgrund")
        age = st.slider("Din ålder när ni blev vänner", 10, 70, int(_prev("age_at_formation", 25)), key="mr_age_form",
                        help="Ingår som kontinuerlig variabel.")
        other_lan = _yes_no("Bor ni i olika län?", "mr_lan", _prev("geographic_annat_lan", 0) == 1,
                            "Olika län kodas som 1.")
    return {
        "subtype": None,
        "duration_months": duration_months,
        "covariates": {
            "geographic_annat_lan": 1 if other_lan else 0,
            "contact_frequency": float(contact),
            "origin_foreningsliv": 1 if origin_options[origin] == "foreningsliv" else 0,
            "age_at_formation": float(age),
        },
    }


STEP2_RENDERERS = {
    "romantisk": _render_step2_romantisk,
    "arbetsplats": _render_step2_arbetsplats,
    "vanskap": _render_step2_vanskap,
}


def _summary_rows(domain: str, form_data: dict) -> pd.DataFrame:
    rows = [{"Uppgift": "Har redan pågått", "Värde": fmt_years_months(form_data["duration_months"])}]
    if form_data.get("subtype"):
        rows.append({"Uppgift": "Typ", "Värde": SUBTYPE_LABELS[form_data["subtype"]]})
    fixed = set(FIXED_COVARIATES.get(domain, []))
    for cov, val in form_data["covariates"].items():
        if cov in fixed:
            continue
        rows.append({"Uppgift": COVARIATE_LABELS.get(cov, cov), "Värde": _value_text(cov, val)})
    return pd.DataFrame(rows)


def _render_step2(theme: str) -> None:
    domain = st.session_state.get("mr_domain")
    try:
        validate_domain(domain, DOMAIN_LABELS.keys())
    except ValueError:
        st.session_state.mr_step = 1
        st.rerun()
        return

    st.markdown(_stepper(2), unsafe_allow_html=True)
    head_l, head_r = st.columns([3, 1], vertical_alignment="bottom")
    with head_l:
        render_section_heading(DOMAIN_COPY[domain]["title"], SWEDISH_LABELS["mr_step2_caption"])
    with head_r:
        if st.button("Byt relationstyp", key="mr_back", width="stretch"):
            st.session_state.mr_step = 1
            st.rerun()

    left, right = st.columns([3, 2], gap="large")
    with left:
        form_data = STEP2_RENDERERS[domain](theme)
    with right:
        st.markdown("##### Sammanfattning av dina uppgifter")
        render_table(_summary_rows(domain, form_data), caption="Detta skickas till modellen")
        fixed = FIXED_COVARIATES.get(domain, [])
        if fixed:
            names = ", ".join(COVARIATE_LABELS.get(c, c).lower() for c in fixed)
            st.caption(
                f"Frågas inte och sätts till referensnivån 0: {names}. Det påverkar resultatet "
                "på samma sätt som om svaret vore nej."
            )
        if domain == "romantisk":
            st.caption("Äktenskap och samboskap ingår i samma romantiska modell; relationstypen ändrar inte beräkningen.")
        if st.button(f"{SWEDISH_LABELS['btn_calculate']} resultat", type="primary", width="stretch", key="mr_calc"):
            st.session_state.mr_form = form_data
            st.session_state.mr_step = 3
            st.rerun()


# ---------------------------------------------------------------------------
# Step 3: results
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


@st.cache_data(show_spinner=False)
def _get_population_mean_covariates(domain: str) -> dict:
    """Mean covariate values for the domain (the model's reference profile)."""
    from models.survival_models import _prepare_domain_df, get_domain_covariates
    from scripts.loader import load_all_domains

    df_all = load_all_domains()
    _, _, cox_df = _prepare_domain_df(df_all, domain)
    covs = get_domain_covariates(domain)
    return {c: float(cox_df[c].mean()) for c in covs}


def _predict(cox_model, covariates: dict, duration: float, horizon: int) -> dict:
    from models.survival_models import predict_conditional_survival

    return predict_conditional_survival(cox_model, covariates, already_survived_months=duration, horizon_months=horizon)


def _horizon_label_from_now(h: int) -> str:
    return {6: "om 6 månader", 12: "om 1 år", 36: "om 3 år", 60: "om 5 år", 120: "om 10 år"}.get(h, f"om {h} mån")


def _trajectory_figure(curve_df: pd.DataFrame, ref_df: Optional[pd.DataFrame], theme: str, domain: str,
                       horizon: int, prob: float, scenario_df: Optional[pd.DataFrame] = None,
                       scenario_label: str = "Scenario") -> go.Figure:
    color = domain_color(domain, theme)
    series = [
        CurveSeries(
            "Din profil", curve_df["months_from_now"].values, curve_df["probability"].values, color,
            lower=curve_df["ci_lower"].values, upper=curve_df["ci_upper"].values, width=2.6,
        )
    ]
    if scenario_df is not None:
        series.append(
            CurveSeries(scenario_label, scenario_df["months_from_now"].values, scenario_df["probability"].values,
                        get_color("series_extra_1", theme), dash="dash", width=2.2,
                        lower=scenario_df["ci_lower"].values, upper=scenario_df["ci_upper"].values)
        )
    if ref_df is not None:
        series.append(
            CurveSeries("Genomsnittlig profil", ref_df["months_from_now"].values, ref_df["probability"].values,
                        get_color("series_neutral", theme), dash="dot", width=1.6)
        )
    fig = curve_figure(series, theme, height=400, x_title="Månader från i dag",
                       y_title="Sannolikhet att relationen pågår", y_range=[0, 1.04], x_range=[-4, 246])
    # Computed points (the model is evaluated at these months; lines interpolate between them)
    fig.add_trace(
        go.Scatter(
            x=curve_df["months_from_now"], y=curve_df["probability"], mode="markers",
            marker={"size": 6, "color": color, "line": {"width": 1.5, "color": get_color("bg_elevated", theme)}},
            showlegend=False, hoverinfo="skip",
        )
    )
    fig.add_vline(x=horizon, line_dash="dot", line_color=get_color("text_tertiary", theme), line_width=1)
    fig.add_trace(
        go.Scatter(
            x=[horizon], y=[prob], mode="markers+text", text=[fmt_pct(prob)], textposition="top right",
            textfont={"size": 13, "color": get_color("text_primary", theme)},
            marker={"size": 12, "color": color, "line": {"width": 2, "color": get_color("bg_elevated", theme)}},
            showlegend=False, hovertemplate=f"Vald horisont: {horizon} mån<br>%{{y:.1%}}<extra></extra>",
        )
    )
    fig.update_xaxes(tickvals=[0, 12, 36, 60, 120, 180, 240])
    return fig


def _contribution_figure(contrib: pd.DataFrame, theme: str) -> go.Figure:
    df = contrib.iloc[::-1].copy()
    up = get_color("warning_text", theme)
    down = get_color("accent", theme)
    colors = [up if v > 0 else down for v in df["contribution"]]
    labels = [COVARIATE_LABELS.get(c, c) for c in df["covariate"]]
    fig = go.Figure(
        go.Bar(
            x=df["relative_hazard"] - 1.0, y=labels, base=1.0, orientation="h", marker_color=colors,
            customdata=np.stack([df["relative_hazard"], [_value_text(c, v) for c, v in zip(df["covariate"], df["value"])]], axis=1),
            hovertemplate="<b>%{y}</b><br>Ditt värde: %{customdata[1]}<br>Relativ risk mot genomsnittet: %{customdata[0]:.2f}<extra></extra>",
        )
    )
    fig.add_vline(x=1.0, line_color=get_color("text_tertiary", theme), line_width=1)
    apply_chart_theme(fig, theme, height=max(240, 44 * len(df) + 90), legend="none",
                      x_title="Relativ risk för avslut jämfört med genomsnittsprofilen",
                      margin={"l": 16, "r": 24, "t": 16, "b": 60})
    fig.update_xaxes(tickformat=".2f")
    fig.update_yaxes(showgrid=False, ticks="")
    return fig


def _what_if_widget(domain: str, covariates: dict, duration: float) -> tuple[str, dict, float, str]:
    """One-variable scenario editor. Returns (label, covariates, duration, change text)."""
    options = ["duration"] + WHATIF_EDITABLE[domain]
    names = {"duration": "Hur länge relationen pågått"} | {c: COVARIATE_LABELS.get(c, c) for c in WHATIF_EDITABLE[domain]}
    c1, c2 = st.columns([1, 1], gap="medium", vertical_alignment="bottom")
    with c1:
        var = st.selectbox("Variabel att ändra", options, format_func=lambda k: names[k], key=f"mr_wi_var_{domain}")
    new_cov = dict(covariates)
    new_dur = float(duration)
    with c2:
        if var == "duration":
            new_dur = float(st.slider("Ny tid som redan pågått (månader)", 0, 240, int(min(240, duration + 24)), step=6, key=f"mr_wi_dur_{domain}"))
            change = f"redan pågått {fmt_years_months(new_dur)} i stället för {fmt_years_months(duration)}"
        elif var in CONTINUOUS:
            lo, hi = CONTINUOUS_RANGE[var]
            cur = float(covariates.get(var, lo))
            default = int(np.clip(cur + (5 if var != "contact_frequency" else 2), lo, hi))
            if default == int(cur):
                default = int(np.clip(cur - 5, lo, hi))
            val = st.slider(f"Nytt värde: {names[var].lower()}", lo, hi, default, key=f"mr_wi_val_{domain}_{var}")
            new_cov[var] = float(val)
            change = f"{names[var].lower()} {_value_text(var, val)} i stället för {_value_text(var, cur)}"
        else:
            cur = int(round(float(covariates.get(var, 0))))
            texts = BINARY_TEXT[var]
            choice = st.radio("Nytt värde", [texts[0], texts[1]], index=1 - cur, horizontal=True, key=f"mr_wi_bin_{domain}_{var}")
            new_cov[var] = 1 if choice == texts[1] else 0
            change = f"{choice.lower()} i stället för {texts[cur].lower()}"
    return names[var], new_cov, new_dur, change


def _render_step3(theme: str) -> None:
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

    st.markdown(_stepper(3), unsafe_allow_html=True)
    b1, b2, b3 = st.columns([3, 1, 1], vertical_alignment="center")
    with b1:
        st.markdown(_build_badge_html(domain_label, subtype), unsafe_allow_html=True)
    with b2:
        if st.button("Ändra uppgifter", key="mr_edit", width="stretch"):
            st.session_state.mr_step = 2
            st.rerun()
    with b3:
        if st.button("Börja om", key="mr_restart", width="stretch"):
            def _reset() -> None:
                st.session_state.mr_step = 1
                st.session_state.mr_form = None
                st.session_state.mr_domain = None

            confirm_dialog(
                "Börja om?", "Dina uppgifter och resultat rensas från den här sessionen.",
                "Rensa och börja om", _reset, key="mr_restart_dlg",
            )

    horizon = st.segmented_control(
        SWEDISH_LABELS["mr_horizon"], list(HORIZON_OPTIONS.keys()), format_func=lambda x: HORIZON_OPTIONS[x],
        default=12, key="mr_horizon", selection_mode="single",
        help="Hur långt fram i tiden sannolikheten avser, räknat från i dag.",
    )
    if horizon is None:
        horizon = 12

    try:
        cox_model, hr_df = _fit_domain_model(domain)
        result = _predict(cox_model, covariates, duration, horizon)
        mean_covs = _get_population_mean_covariates(domain)
        ref = _predict(cox_model, mean_covs, duration, horizon)
    except Exception as e:
        safe_error(SWEDISH_LABELS["mr_error_compute"], e, context="min_relation._render_step3")
        render_page_footer([SWEDISH_LABELS["data_source"]])
        st.stop()

    cond_prob = float(result["conditional_probability"])
    ci_lower = float(result["ci_lower"])
    ci_upper = float(result["ci_upper"])
    curve_df = result["survival_curve_conditional"]
    ref_prob = float(ref["conditional_probability"])
    outcome = DOMAIN_COPY[domain]["outcome"]

    # --- Primary result ----------------------------------------------------
    left, right = st.columns([2, 3], gap="large")
    with left:
        st.markdown(
            f'<section class="sa-result" aria-label="Huvudresultat">'
            f'<p class="sa-result-label">Uppskattad sannolikhet att {escape_html(outcome)} '
            f"{escape_html(_horizon_label_from_now(horizon))}, givet att den redan har varat "
            f"{escape_html(fmt_years_months(duration))}</p>"
            f'<div class="sa-result-value">{escape_html(fmt_pct(cond_prob))}</div>'
            f'<div class="sa-result-ci">95 % KI {escape_html(fmt_interval(ci_lower, ci_upper, kind="pct", decimals=0))}</div>'
            f'<dl class="sa-result-grid">'
            f"<div><dt>Tidshorisont</dt><dd>{escape_html(HORIZON_OPTIONS[horizon])}</dd></div>"
            f"<div><dt>Redan varat</dt><dd>{escape_html(fmt_years_months(duration))}</dd></div>"
            f"<div><dt>Genomsnittsprofil</dt><dd>{escape_html(fmt_pct(ref_prob))}</dd></div>"
            f"</dl></section>",
            unsafe_allow_html=True,
        )
        delta_pp = (cond_prob - ref_prob) * 100
        direction = "högre" if delta_pp > 0 else "lägre"
        delta_txt = (
            "samma som" if abs(delta_pp) < 0.5 else (
                f"{fmt_num(abs(delta_pp), 0)} {'procentenhet' if round(abs(delta_pp)) == 1 else 'procentenheter'} {direction} än"
            )
        )
        st.markdown(
            f'<p class="sa-interpretation">Skattningen är {delta_txt} för en genomsnittlig profil i den simulerade '
            "datan med samma tid som redan pågått. Konfidensintervallet beskriver osäkerheten i modellens skattning, "
            "inte spridningen i hur enskilda relationer faktiskt utvecklas.</p>",
            unsafe_allow_html=True,
        )
    with right:
        fig = _trajectory_figure(curve_df, ref["survival_curve_conditional"], theme, domain, horizon, cond_prob)
        render_chart(
            fig,
            title="Villkorad överlevnad framåt i tid",
            note=(
                "Modellen beräknas vid 0, 6, 12, 24, 36, 60, 120, 180 och 240 månader (punkter); linjerna "
                "interpolerar mellan dem. Skuggat band: 95 % konfidensintervall. Prickad linje: genomsnittlig profil."
            ),
            source="Cox-modell på simulerad individdata",
            filename="min_relation_villkorad_overlevnad",
            key=f"mr_traj_{theme}_{horizon}",
            zoom_reset=True,
        )

    # --- Supporting analysis -----------------------------------------------
    tabs = st.tabs(["Faktorer i modellen", "Scenariojämförelse", "Tidshorisonter", "Så beräknas resultatet"])

    with tabs[0]:
        contrib = covariate_contributions(cox_model, covariates)
        st.markdown(
            '<p class="sa-interpretation" style="margin-top:0">Staplarna visar hur varje uppgift flyttar risken för '
            "avslut jämfört med den genomsnittliga profilen i datan, enligt modellens koefficienter. Värden över 1 "
            "betyder högre risk än genomsnittet, värden under 1 lägre risk.</p>",
            unsafe_allow_html=True,
        )
        cfa, cfb = st.columns([1, 1], gap="large")
        with cfa:
            render_chart(_contribution_figure(contrib, theme), filename="min_relation_faktorer",
                         note="Färg och riktning: åt höger högre risk för avslut, åt vänster lägre.",
                         key=f"mr_contrib_{theme}")
        with cfb:
            hr = hr_df.copy()
            tab = pd.DataFrame(
                {
                    "Faktor": [COVARIATE_LABELS.get(c, c) for c in hr["covariate"]],
                    "Riskkvot": [fmt_hr(v) for v in hr["hazard_ratio"]],
                    "95 % KI": [fmt_interval(a, b) for a, b in zip(hr["ci_lower"], hr["ci_upper"])],
                    "p": [fmt_p(p) for p in hr["p_value"]],
                }
            )
            render_table(
                tab, numeric_cols=["Riskkvot", "95 % KI", "p"], caption="Modellens riskkvoter per enhet",
                note="Riskkvot per enhet av variabeln (per år för ålder, per steg för kontaktfrekvens).",
                download_name=f"min_relation_riskkvoter_{domain}.csv", download_df=hr,
            )

    with tabs[1]:
        st.markdown(
            '<p class="sa-interpretation" style="margin-top:0">Ändra en uppgift i taget och jämför modellens '
            "utfall. Övriga uppgifter hålls oförändrade.</p>",
            unsafe_allow_html=True,
        )
        var_name, new_cov, new_dur, change = _what_if_widget(domain, covariates, duration)
        try:
            alt = _predict(cox_model, new_cov, new_dur, horizon)
        except Exception as e:
            safe_error(SWEDISH_LABELS["mr_error_compute"], e, context="min_relation.what_if")
            alt = None
        if alt is not None:
            alt_p = float(alt["conditional_probability"])
            d = (alt_p - cond_prob) * 100
            k1, k2, k3 = st.columns(3)
            with k1:
                st.markdown(
                    f'<div class="sa-kpi"><div class="sa-kpi-label">Nuvarande uppgifter</div>'
                    f'<div class="sa-kpi-value">{fmt_pct(cond_prob)}</div>'
                    f'<div class="sa-kpi-foot">95 % KI {fmt_interval(ci_lower, ci_upper, kind="pct", decimals=0)}</div></div>',
                    unsafe_allow_html=True,
                )
            with k2:
                st.markdown(
                    f'<div class="sa-kpi"><div class="sa-kpi-label">Scenario</div>'
                    f'<div class="sa-kpi-value">{fmt_pct(alt_p)}</div>'
                    f'<div class="sa-kpi-foot">95 % KI {fmt_interval(alt["ci_lower"], alt["ci_upper"], kind="pct", decimals=0)}</div></div>',
                    unsafe_allow_html=True,
                )
            with k3:
                sign = "+" if d > 0 else ("−" if d < 0 else "")
                st.markdown(
                    f'<div class="sa-kpi"><div class="sa-kpi-label">Skillnad</div>'
                    f'<div class="sa-kpi-value">{sign}{fmt_num(abs(d), 1)}<span class="sa-kpi-unit">p.e.</span></div>'
                    f'<div class="sa-kpi-foot">Procentenheter vid {escape_html(HORIZON_OPTIONS[horizon].lower())}</div></div>',
                    unsafe_allow_html=True,
                )
            st.caption(f"Scenario: {change}. Intervallen överlappar ofta; skillnaden är en modellberäkning, inte ett säkerställt orsakssamband.")
            fig_s = _trajectory_figure(curve_df, None, theme, domain, horizon, cond_prob,
                                       scenario_df=alt["survival_curve_conditional"], scenario_label="Scenario")
            render_chart(fig_s, filename="min_relation_scenario", key=f"mr_scen_{theme}_{horizon}",
                         note="Heldragen linje: nuvarande uppgifter. Streckad linje: scenariot.")

        presets = WHATIF_SCENARIOS.get(domain, [])
        if presets:
            rows = []
            for label, cov_key, new_val in presets:
                mod = dict(covariates)
                mod[cov_key] = new_val
                try:
                    p_new = float(_predict(cox_model, mod, duration, horizon)["conditional_probability"])
                except Exception:
                    continue
                dd = (p_new - cond_prob) * 100
                rows.append({
                    "Förvalt scenario": label,
                    "Sannolikhet": fmt_pct(p_new),
                    "Skillnad": ("+" if dd > 0 else ("−" if dd < 0 else "")) + f"{fmt_num(abs(dd), 1)} p.e.",
                })
            if rows:
                render_table(pd.DataFrame(rows), numeric_cols=["Sannolikhet", "Skillnad"],
                             caption=f"Förvalda scenarier vid {HORIZON_OPTIONS[horizon].lower()}")

    with tabs[2]:
        rows = []
        for m, label in HORIZON_OPTIONS.items():
            r = curve_df[curve_df["months_from_now"] == m]
            if len(r) == 0:
                continue
            r = r.iloc[0]
            rows.append(
                {
                    "Tidshorisont": label,
                    "Sannolikhet": fmt_pct(r["probability"]),
                    "95 % KI": fmt_interval(r["ci_lower"], r["ci_upper"], kind="pct", decimals=0),
                    "Genomsnittsprofil": fmt_pct(
                        ref["survival_curve_conditional"].set_index("months_from_now").loc[m, "probability"]
                    ),
                }
            )
        render_table(
            pd.DataFrame(rows), numeric_cols=["Sannolikhet", "95 % KI", "Genomsnittsprofil"],
            caption="Villkorad sannolikhet per tidshorisont",
            note="Intervallen kommer direkt från modellens funktion för villkorad överlevnad.",
            download_name=f"min_relation_horisonter_{domain}.csv",
            download_df=curve_df,
        )

    with tabs[3]:
        st.markdown(
            f"""
Sannolikheten är **villkorad**: den räknar med att relationen redan har varat den tid du angav.
Om S(t) är modellens överlevnadsfunktion för din profil och t₀ tiden som redan gått, är
sannolikheten att relationen pågår ytterligare h månader

**S(t₀ + h) / S(t₀)**.

S(t) kommer från en Cox-modell, h(t | x) = h₀(t) · exp(βᵀx), anpassad på
{fmt_int(10000)} simulerade relationer i domänen {domain_label.lower()}. Baslinjen h₀(t) skattas
icke-parametriskt och koefficienterna β visas under fliken Faktorer i modellen.

Konfidensintervallet är en approximation som bygger på modellens osäkerhet i den linjära prediktorn
och är konservativt för den villkorade kvoten. Det säger hur säker skattningen är, inte hur stor
spridningen är mellan enskilda relationer.

**Begränsningar.** Individdata är simulerade och kalibrerade mot aggregerad statistik från SCB.
Modellen känner bara till de variabler som visas här, antar proportionella risker och fasta
bakgrundsvariabler. Resultatet är en utbildande illustration och inte en prognos för en verklig relation.
"""
        )


# ---------------------------------------------------------------------------
# Main render
# ---------------------------------------------------------------------------


def render() -> None:
    """Render the Min Relation page based on current wizard step."""
    theme = current_theme()

    render_page_header(
        "Utforska · Min Relation",
        SWEDISH_LABELS["nav_min_relation"],
        "Uppskatta sannolikheten att en relation varar en viss tid till, givet hur länge den redan har pågått. "
        "Beräkningen bygger på en Cox-modell anpassad till simulerad data.",
        provenance=("simulated", "model"),
        meta_chips=("Cox proportionell hasard", "95 % KI"),
    )
    render_notice(
        "model",
        "Individerna i underlaget är simulerade och kalibrerade mot aggregerad statistik från SCB. "
        "Resultatet visar vad modellen räknar fram för en profil, inte en validerad förutsägelse för dig "
        "eller din relation. Inga uppgifter sparas efter sessionen.",
        title="Läs innan du tolkar resultatet",
    )

    if "mr_step" not in st.session_state:
        st.session_state.mr_step = 1

    step = st.session_state.mr_step
    if step == 1:
        _render_step1(theme)
    elif step == 2:
        _render_step2(theme)
    elif step == 3:
        _render_step3(theme)

    render_page_footer(
        [SWEDISH_LABELS["data_source"]],
        period=SIMULATED_PERIOD_NOTE,
        model=f"{MODEL_LABELS['cox']}, villkorad överlevnad",
        observations="10 000 per domän",
    )
