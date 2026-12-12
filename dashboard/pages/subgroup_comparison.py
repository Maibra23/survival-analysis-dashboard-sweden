"""Undergruppsjämförelse: survival by subgroup with effect sizes and uncertainty.

Kaplan-Meier per group with a number-at-risk table, a forest plot of
univariable Cox hazard ratios versus a reference group, a table of group
sizes, events, medians and survival at a chosen horizon, and an omnibus
log-rank test across all included groups.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import pandas as pd
import streamlit as st

from config.constants import SUBGROUP_VARS, SWEDISH_LABELS
from config.ui_constants import DOMAIN_CONFIG, MODEL_LABELS, SIMULATED_PERIOD_NOTE
from dashboard.components.charts import DASH_CYCLE, SYMBOL_CYCLE, KMSeries, forest_figure, km_figure, series_palette
from dashboard.components.formatting import fmt_hr, fmt_int, fmt_interval, fmt_months, fmt_num, fmt_p, fmt_p_eq, fmt_pct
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
from dashboard.components.theme import current_theme
from models.derived_metrics import km_at_times, km_summary, omnibus_logrank, risk_table_times, subgroup_hazard_ratios
from models.survival_models import _prepare_domain_df, fit_kaplan_meier_by_group, run_log_rank_test
from scripts.loader import load_all_domains

DOMAIN_OPTIONS = ["romantisk", "arbetsplats", "vanskap"]
HORIZONS = {12: "1 år", 36: "3 år", 60: "5 år", 120: "10 år"}

GROUP_VALUE_LABELS: dict[str, dict[str, str]] = {
    "region_type": {"storstadsomrade": "Storstadsområde", "storre_stad": "Större stad", "ovriga": "Övriga regioner"},
    "same_sex_couple": {"0.0": "Par av olika kön", "1.0": "Samkönat par", "0": "Par av olika kön", "1": "Samkönat par"},
    "marriage_order": {"1.0": "Första äktenskapet", "2.0": "Andra äktenskapet", "3.0": "Tredje eller senare",
                       "1": "Första äktenskapet", "2": "Andra äktenskapet", "3": "Tredje eller senare"},
    "foreign_born_either": {"0.0": "Båda födda i Sverige", "1.0": "Någon utrikes född", "0": "Båda födda i Sverige", "1": "Någon utrikes född"},
    "sector": {"privat": "Privat sektor", "offentlig": "Offentlig sektor"},
    "company_size": {"smafretag": "Småföretag", "mellanstort": "Medelstort företag", "storforetag": "Storföretag"},
    "contract_type": {"tillsvidare": "Tillsvidare", "visstid": "Visstid"},
    "geographic_proximity": {"samma_kommun": "Samma kommun", "samma_lan": "Samma län", "annat_lan": "Annat län"},
    "friendship_origin": {"skola": "Skola", "arbete": "Arbete", "foreningsliv": "Föreningsliv", "online": "Internet", "granne": "Grannar"},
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


@st.cache_data(show_spinner="Förbereder undergrupper...")
def _prepare_subgroup_df(domain: str, group_col: str) -> pd.DataFrame:
    df_all = _load_all()
    df_raw = _filter_domain_raw(df_all, domain).reset_index(drop=True)
    if len(df_raw) == 0:
        raise ValueError(f"Inga rader hittades för domän '{domain}'")
    if group_col not in df_raw.columns:
        raise ValueError(f"Kolumnen '{group_col}' saknas i datan för vald domän.")
    _, _, cox_df = _prepare_domain_df(df_all, domain)
    cox_df = cox_df.reset_index(drop=True)
    if len(cox_df) != len(df_raw):
        raise ValueError(
            "Datafel: antal rader matchar inte mellan förberedd modell-data och rådatan. "
            f"(cox_df={len(cox_df)}, raw={len(df_raw)})"
        )
    merged = cox_df.copy()
    merged[group_col] = df_raw[group_col].astype(str)
    merged = merged.replace([np.inf, -np.inf], np.nan).dropna(subset=["duration_months", "event_observed", group_col])
    merged = merged[merged["duration_months"] >= 0]
    return merged.reset_index(drop=True)


def _label(group_col: str, value: str) -> str:
    return GROUP_VALUE_LABELS.get(group_col, {}).get(str(value), str(value))


def _median_and_ci_months(kmf) -> tuple[float, float, float]:
    """Median and its 95 % CI (lifelines), kept for backward compatibility."""
    s = km_summary(kmf, kmf.durations, kmf.event_observed)
    return s["median"], s["median_ci_lower"], s["median_ci_upper"]


def render() -> None:
    theme = current_theme()
    render_page_header(
        eyebrow="Analys · Undergruppsjämförelse",
        title=SWEDISH_LABELS["nav_subgroup"],
        subtitle=(
            "Skiljer sig överlevnaden mellan grupper, och hur mycket? Sidan visar effektstorlek med osäkerhet "
            "först och testresultat sist, eftersom ett litet p-värde i stora data inte säger att skillnaden är stor."
        ),
        provenance=("simulated", "model"),
        meta_chips=("Kaplan-Meier", "Cox, en variabel", "Log-rank"),
    )

    c1, c2, c3, c4 = render_filter_bar([1.3, 1.5, 1, 1.4])
    with c1:
        domain = st.selectbox(SWEDISH_LABELS["select_domain"], DOMAIN_OPTIONS,
                              format_func=lambda d: DOMAIN_CONFIG[d]["label"], key="sg_domain")
    with c2:
        group_label = st.selectbox(SWEDISH_LABELS["compare_by"], list(SUBGROUP_VARS[domain].keys()), key=f"sg_var_{domain}")
    group_col = SUBGROUP_VARS[domain][group_label]
    with c3:
        horizon = st.selectbox("Tidshorisont", list(HORIZONS.keys()), index=2, format_func=lambda h: HORIZONS[h], key="sg_horizon",
                               help="Tidpunkt för skattad andel pågående relationer i tabellen.")
    with c4:
        time_max = st.slider("Visad tidsperiod (månader)", min_value=12, max_value=360, value=240, step=12,
                             help=SWEDISH_LABELS["time_horizon_help"], key="subgroup_time_max")

    try:
        df_full = _prepare_subgroup_df(domain, group_col)
    except Exception as e:
        safe_error(SWEDISH_LABELS["error_subgroup_prepare"], e, context="subgroup_comparison.prepare_subgroup_df")
        render_page_footer([SWEDISH_LABELS["data_source"]])
        st.stop()

    counts = df_full[group_col].value_counts()
    all_groups = counts.index.astype(str).tolist()
    g1, g2 = st.columns([3, 2], gap="medium")
    with g1:
        included = st.multiselect(
            "Undergrupper som ingår", all_groups, default=all_groups, format_func=lambda v: _label(group_col, v),
            key=f"sg_groups_{domain}_{group_col}",
        )
    included = [g for g in all_groups if g in included]
    with g2:
        reference = st.selectbox(
            "Referensgrupp för riskkvoter", included or all_groups, format_func=lambda v: _label(group_col, v),
            key=f"sg_ref_{domain}_{group_col}", help="Standard är den största gruppen.",
        )

    if len(included) < 2:
        render_empty_state(SWEDISH_LABELS["empty_few_groups_title"], "Välj minst två undergrupper för att jämföra.")
        render_page_footer([SWEDISH_LABELS["data_source"]])
        st.stop()

    df = df_full[df_full[group_col].isin(included)].reset_index(drop=True)

    try:
        with st.spinner("Anpassar överlevnadsmodeller..."):
            km_by_group = fit_kaplan_meier_by_group(df=df, duration_col="duration_months", event_col="event_observed", group_col=group_col)
            hr = subgroup_hazard_ratios(df, "duration_months", "event_observed", group_col, reference=reference)
            lr = omnibus_logrank(df, "duration_months", "event_observed", group_col)
    except Exception as e:
        safe_error(SWEDISH_LABELS["error_subgroup_km"], e, context="subgroup_comparison.fit")
        render_page_footer([SWEDISH_LABELS["data_source"]])
        st.stop()

    palette = series_palette(theme)
    order = included
    color_of = {g: palette[i % len(palette)] for i, g in enumerate(order)}

    # --- KM curves ---------------------------------------------------------
    series = []
    for i, g in enumerate(order):
        sub = df[df[group_col] == g]
        series.append(KMSeries(_label(group_col, g), km_by_group[str(g)], sub["duration_months"].values,
                               sub["event_observed"].values, color_of[g], DASH_CYCLE[i % len(DASH_CYCLE)],
                               SYMBOL_CYCLE[i % len(SYMBOL_CYCLE)]))
    fig = km_figure(series, theme, x_max=float(time_max), risk_times=risk_table_times(float(time_max)), height=560 + 20 * len(order))
    render_chart(
        fig,
        title=f"Överlevnad per {group_label.lower()}, {DOMAIN_CONFIG[domain]['label'].lower()}",
        subtitle="Kaplan-Meier med 95 % konfidensband. Tabellen visar antal i risk per grupp.",
        source="simulerad individdata, egna beräkningar",
        filename="undergrupp_km",
        key=f"sg_km_{theme}_{domain}_{group_col}_{'-'.join(order)}",
        zoom_reset=True,
    )

    # --- Effect sizes ------------------------------------------------------
    render_section_heading(
        "Effektstorlek och osäkerhet",
        f"Riskkvot för avslut jämfört med referensgruppen {_label(group_col, reference).lower()}, från en Cox-modell med enbart gruppvariabeln.",
        eyebrow="Jämförelse",
    )
    hr_plot = hr.copy()
    hr_plot["label"] = [
        f"{_label(group_col, g)} (referens)" if r else _label(group_col, g) for g, r in zip(hr_plot["group"], hr_plot["is_reference"])
    ]
    fl = st.container()
    fr = st.container()
    with fl:
        fig_f = forest_figure(hr_plot["label"], hr_plot["hazard_ratio"], hr_plot["ci_lower"], hr_plot["ci_upper"], theme,
                              x_title="Riskkvot för avslut (log-skala)", reference_rows=hr_plot["is_reference"].tolist())
        render_chart(fig_f, filename="undergrupp_forest", key=f"sg_forest_{theme}_{domain}_{group_col}_{reference}_{'-'.join(order)}",
                     note="Över 1: högre risk för avslut än referensgruppen. Under 1: lägre. Ej justerad för andra faktorer.")
    with fr:
        rows, export = [], []
        hr_idx = hr.set_index("group")
        for g in order:
            sub = df[df[group_col] == g]
            kmf = km_by_group[str(g)]
            s = km_summary(kmf, sub["duration_months"].values, sub["event_observed"].values)
            at = km_at_times(kmf, [horizon]).iloc[0]
            h = hr_idx.loc[g]
            rows.append(
                {
                    "Grupp": _label(group_col, g),
                    "N": fmt_int(s["n"]),
                    "Händelser": fmt_int(s["events"]),
                    "Median [95 % KI]": f"{fmt_months(s['median'])} {fmt_interval(s['median_ci_lower'], s['median_ci_upper'], kind='num', decimals=0) if np.isfinite(s['median']) else ''}".strip(),
                    f"S({HORIZONS[horizon]}) [95 % KI]": f"{fmt_pct(at['survival'])} {fmt_interval(at['ci_lower'], at['ci_upper'], kind='pct', decimals=0)}",
                    "Riskkvot [95 % KI]": "1 (referens)" if h["is_reference"] else f"{fmt_hr(h['hazard_ratio'])} {fmt_interval(h['ci_lower'], h['ci_upper'])}",
                }
            )
            export.append({"group": g, "label": _label(group_col, g), **s, "survival_at_horizon": at["survival"],
                           "survival_ci_lower": at["ci_lower"], "survival_ci_upper": at["ci_upper"], "horizon_months": horizon,
                           "hazard_ratio": h["hazard_ratio"], "hr_ci_lower": h["ci_lower"], "hr_ci_upper": h["ci_upper"], "hr_p": h["p_value"]})
        render_table(
            pd.DataFrame(rows),
            numeric_cols=["N", "Händelser", "Median [95 % KI]", f"S({HORIZONS[horizon]}) [95 % KI]", "Riskkvot [95 % KI]"],
            swatches={_label(group_col, g): color_of[g] for g in order}, swatch_col="Grupp",
            caption="Gruppstorlek, händelser och skattningar",
            download_name=SWEDISH_LABELS["subgroup_download_filename"], download_df=pd.DataFrame(export),
        )

    # --- Test --------------------------------------------------------------
    k = len(order)
    med = {g: km_by_group[str(g)].median_survival_time_ for g in order}
    finite = {g: m for g, m in med.items() if np.isfinite(m)}
    effect_txt = ""
    if len(finite) >= 2:
        gmax = max(finite, key=finite.get)
        gmin = min(finite, key=finite.get)
        effect_txt = (
            f"Medianen skiljer {fmt_num(finite[gmax] - finite[gmin], 0)} månader mellan {_label(group_col, gmax).lower()} "
            f"({fmt_months(finite[gmax])}) och {_label(group_col, gmin).lower()} ({fmt_months(finite[gmin])}). "
        )
    nonref = hr[~hr["is_reference"]]
    if len(nonref):
        far = nonref.iloc[(np.log(nonref["hazard_ratio"])).abs().argmax()]
        pct = (far["hazard_ratio"] - 1) * 100
        effect_txt += (
            f"Den största riskkvoten mot referensen är {fmt_hr(far['hazard_ratio'])} för {_label(group_col, far['group']).lower()}, "
            f"det vill säga {fmt_num(abs(pct), 0)} % {'högre' if pct > 0 else 'lägre'} risk för avslut vid varje tidpunkt, "
            f"95 % KI {fmt_interval(far['ci_lower'], far['ci_upper'])}."
        )
    if effect_txt:
        st.markdown(f'<p class="sa-interpretation">{effect_txt}</p>', unsafe_allow_html=True)

    render_notice(
        "info",
        f"Log-rank-test över alla {k} grupper: χ² = {fmt_num(lr['test_statistic'], 1)}, frihetsgrader = {lr['degrees_of_freedom']}, "
        f"{fmt_p_eq(lr['p_value'])}. Testet prövar om kurvorna är identiska. Med flera tusen observationer per grupp blir även "
        "små skillnader signifikanta, så bedöm storleken utifrån riskkvoter och medianer ovan.",
        title="Statistiskt test",
    )

    with st.expander("Parvis log-rank för de två första grupperna (ursprunglig funktion)"):
        try:
            pair = run_log_rank_test(df=df, duration_col="duration_months", event_col="event_observed", group_col=group_col)
            groups_in_order = df[group_col].unique().tolist()
            st.markdown(
                f"Jämför {_label(group_col, groups_in_order[0]).lower()} med {_label(group_col, groups_in_order[1]).lower()}: "
                f"χ² = {fmt_num(pair['test_statistic'], 1)}, {fmt_p_eq(pair['p_value'])}. "
                + ("Med fler än två grupper avser detta endast ett par; använd testet över alla grupper ovan." if k > 2 else "")
            )
        except Exception as e:
            safe_warning(SWEDISH_LABELS["warning_logrank"], e, context="subgroup_comparison.log_rank")

    render_methodology_panel(
        "Metod och tolkning",
        """
**Kaplan-Meier per grupp** skattar överlevnaden separat för varje grupp, med punktvisa 95 % intervall.

**Riskkvoten** kommer från en Cox-modell med gruppen som enda förklarande variabel. Den sammanfattar
skillnaden i risk under hela uppföljningen och förutsätter att kvoten är ungefär konstant över tid;
korsande kurvor talar emot det. Skattningen är inte justerad för andra faktorer, så skillnader kan bero på
att grupperna skiljer sig åt i ålder, barn eller region.

**Log-rank-testet** prövar nollhypotesen att alla gruppers överlevnadskurvor är lika. Det säger inget om
hur stor skillnaden är. Med många observationer bör effektstorlek och intervall väga tyngre än p-värdet.

**Små grupper**, till exempel samkönade par, ger breda intervall. Data är simulerade.
""",
    )

    render_page_footer(
        [SWEDISH_LABELS["data_source"]],
        period=SIMULATED_PERIOD_NOTE,
        observations=f"{fmt_int(len(df))} relationer i {k} grupper",
        model=f"{MODEL_LABELS['km']}; Cox med gruppvariabel; log-rank",
    )
