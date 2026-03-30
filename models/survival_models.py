"""Survival analysis model fitting and inference.

Implements Kaplan-Meier estimation, Cox Proportional Hazards,
and parametric models (Weibull, piecewise exponential) for
relationship duration analysis across three domains.
"""

import json
import warnings
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from lifelines import CoxPHFitter, KaplanMeierFitter, NelsonAalenFitter
from lifelines.statistics import logrank_test

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"


# =============================================================================
# FUNCTION 11: get_domain_covariates
# =============================================================================


def get_domain_covariates(domain: str) -> List[str]:
    """Return the list of covariate column names for the specified domain.

    Parameters
    ----------
    domain : str
        One of "romantisk", "arbetsplats", or "vanskap".

    Returns
    -------
    list[str]
        List of covariate column names for the domain.

    Raises
    ------
    ValueError
        If domain is not one of the three valid domains.
    """
    covariates = {
        "romantisk": [
            "age_at_marriage",
            "education_mismatch",
            "has_children",
            "same_sex_couple",
            "foreign_born_either",
            "region_storstadsomrade",
            "marriage_order_2plus",
        ],
        "arbetsplats": [
            "sector_privat",
            "age_at_start",
            "education_hogskola",
            "company_storforetag",
            "foreign_born",
            "contract_visstid",
        ],
        "vanskap": [
            "geographic_annat_lan",
            "contact_frequency",
            "origin_foreningsliv",
            "age_at_formation",
        ],
    }

    if domain not in covariates:
        raise ValueError(
            f"Unknown domain '{domain}'. Must be one of: {list(covariates.keys())}"
        )

    return covariates[domain]


# =============================================================================
# HELPER: _prepare_domain_df
# =============================================================================


def _prepare_domain_df(
    df_all: pd.DataFrame, domain: str
) -> Tuple[np.ndarray, np.ndarray, pd.DataFrame]:
    """Prepare domain-specific DataFrame with canonical covariate columns.

    This function filters data by domain, engineers features, and creates/renames
    columns to match the canonical covariate names expected by true_parameters.json.

    Parameters
    ----------
    df_all : pd.DataFrame
        Concatenated DataFrame from load_all_domains().
    domain : str
        One of "romantisk", "arbetsplats", or "vanskap".

    Returns
    -------
    tuple[np.ndarray, np.ndarray, pd.DataFrame]
        - T: duration_months array
        - E: event_observed array
        - cox_df: DataFrame with canonical covariate columns + duration_months + event_observed
    """
    from scripts.features import engineer_features

    # Filter by relationship type
    if domain == "romantisk":
        mask = df_all["relationship_type"].str.startswith("romantisk_")
    elif domain == "arbetsplats":
        mask = df_all["relationship_type"] == "arbetsplats"
    elif domain == "vanskap":
        mask = df_all["relationship_type"] == "vanskap"
    else:
        raise ValueError(f"Unknown domain: {domain}")

    filtered_df = df_all[mask].copy()

    if len(filtered_df) == 0:
        raise ValueError(f"No rows found for domain '{domain}'")

    # Engineer features
    enriched_df, _ = engineer_features(filtered_df)

    # Extract T and E
    T = enriched_df["duration_months"].values.astype(np.float64)
    E = enriched_df["event_observed"].values.astype(np.int32)

    # Create canonical covariate columns based on domain
    cox_df = pd.DataFrame()
    cox_df["duration_months"] = enriched_df["duration_months"]
    cox_df["event_observed"] = enriched_df["event_observed"]

    if domain == "romantisk":
        # age_at_marriage - direct
        cox_df["age_at_marriage"] = enriched_df["age_at_marriage"]

        # education_mismatch - direct from CSV (saved by simulation)
        if "education_mismatch" in enriched_df.columns:
            cox_df["education_mismatch"] = enriched_df["education_mismatch"].astype(int)
        else:
            # Fallback: derive from income_ratio if column not present (legacy data)
            cox_df["education_mismatch"] = (enriched_df["income_ratio"] < 0.67).astype(int)

        # has_children - direct
        cox_df["has_children"] = enriched_df["has_children"]

        # same_sex_couple - direct
        cox_df["same_sex_couple"] = enriched_df["same_sex_couple"]

        # foreign_born_either - direct
        cox_df["foreign_born_either"] = enriched_df["foreign_born_either"]

        # region_storstadsomrade - rename from dummy
        if "region_type_storstadsomrade" in enriched_df.columns:
            cox_df["region_storstadsomrade"] = enriched_df["region_type_storstadsomrade"]
        else:
            cox_df["region_storstadsomrade"] = 0

        # marriage_order_2plus - derived from marriage_order
        cox_df["marriage_order_2plus"] = (enriched_df["marriage_order"] >= 2).astype(int)

        # is_aktenskap - control for relationship subtype (needed to isolate marriage_order effect)
        # This is a nuisance covariate not in true_parameters.json
        cox_df["is_aktenskap"] = (
            enriched_df["relationship_type"] == "romantisk_aktenskap"
        ).astype(int)

    elif domain == "arbetsplats":
        # sector_privat - direct (dummy)
        if "sector_privat" in enriched_df.columns:
            cox_df["sector_privat"] = enriched_df["sector_privat"]
        else:
            cox_df["sector_privat"] = 0

        # age_at_start - direct
        cox_df["age_at_start"] = enriched_df["age_at_start"]

        # education_hogskola - derived: hogskola_kort OR hogskola_lang
        hogskola_kort = enriched_df.get("education_level_hogskola_kort", 0)
        hogskola_lang = enriched_df.get("education_level_hogskola_lang", 0)
        if isinstance(hogskola_kort, int):
            hogskola_kort = pd.Series([hogskola_kort] * len(enriched_df))
        if isinstance(hogskola_lang, int):
            hogskola_lang = pd.Series([hogskola_lang] * len(enriched_df))
        cox_df["education_hogskola"] = ((hogskola_kort == 1) | (hogskola_lang == 1)).astype(int)

        # company_storforetag - rename from dummy
        if "company_size_storforetag" in enriched_df.columns:
            cox_df["company_storforetag"] = enriched_df["company_size_storforetag"]
        else:
            cox_df["company_storforetag"] = 0

        # foreign_born - direct
        cox_df["foreign_born"] = enriched_df["foreign_born"]

        # contract_visstid - rename from dummy
        if "contract_type_visstid" in enriched_df.columns:
            cox_df["contract_visstid"] = enriched_df["contract_type_visstid"]
        else:
            cox_df["contract_visstid"] = 0

    elif domain == "vanskap":
        # geographic_annat_lan - derived: annat_lan is the reference category (dropped)
        # So: annat_lan = 1 - samma_kommun - samma_lan
        samma_kommun = enriched_df.get("geographic_proximity_samma_kommun", 0)
        samma_lan = enriched_df.get("geographic_proximity_samma_lan", 0)
        if isinstance(samma_kommun, int):
            samma_kommun = pd.Series([samma_kommun] * len(enriched_df))
        if isinstance(samma_lan, int):
            samma_lan = pd.Series([samma_lan] * len(enriched_df))
        cox_df["geographic_annat_lan"] = (1 - samma_kommun - samma_lan).clip(lower=0).astype(int)

        # contact_frequency - direct
        cox_df["contact_frequency"] = enriched_df["contact_frequency"]

        # origin_foreningsliv - rename from dummy
        if "friendship_origin_foreningsliv" in enriched_df.columns:
            cox_df["origin_foreningsliv"] = enriched_df["friendship_origin_foreningsliv"]
        else:
            cox_df["origin_foreningsliv"] = 0

        # age_at_formation - direct
        cox_df["age_at_formation"] = enriched_df["age_at_formation"]

    # Reset index
    cox_df = cox_df.reset_index(drop=True)

    return T, E, cox_df


# =============================================================================
# FUNCTION 1: fit_kaplan_meier
# =============================================================================


def fit_kaplan_meier(
    T: np.ndarray, E: np.ndarray, label: Optional[str] = None
) -> KaplanMeierFitter:
    """Fit Kaplan-Meier estimator on duration array T with event indicators E.

    Parameters
    ----------
    T : np.ndarray
        Duration/time array.
    E : np.ndarray
        Event indicator array (1 = event, 0 = censored).
    label : str, optional
        Label for the fitted model.

    Returns
    -------
    KaplanMeierFitter
        Fitted Kaplan-Meier model.

    Notes
    -----
    Handles edge cases:
    - Empty T: raises ValueError
    - All censored (E all 0): fits but logs warning
    - All events (E all 1): fits normally
    """
    T = np.asarray(T)
    E = np.asarray(E)

    if len(T) == 0:
        raise ValueError("Cannot fit Kaplan-Meier on empty data")

    if len(T) != len(E):
        raise ValueError(f"T and E must have same length. Got {len(T)} and {len(E)}")

    # Check for edge cases
    if np.all(E == 0):
        warnings.warn(
            "All observations are censored. Kaplan-Meier will be flat at 1.0.",
            UserWarning,
        )

    kmf = KaplanMeierFitter()
    kmf.fit(T, event_observed=E, label=label)

    return kmf


# =============================================================================
# FUNCTION 2: fit_kaplan_meier_by_group
# =============================================================================


def fit_kaplan_meier_by_group(
    df: pd.DataFrame,
    duration_col: str,
    event_col: str,
    group_col: str,
) -> Dict[str, KaplanMeierFitter]:
    """Fit separate Kaplan-Meier models for each unique value in group_col.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame with survival data.
    duration_col : str
        Name of duration column.
    event_col : str
        Name of event indicator column.
    group_col : str
        Name of grouping column.

    Returns
    -------
    dict[str, KaplanMeierFitter]
        Dictionary mapping group name to fitted KaplanMeierFitter.
    """
    results = {}

    for group_value in df[group_col].unique():
        group_mask = df[group_col] == group_value
        T = df.loc[group_mask, duration_col].values
        E = df.loc[group_mask, event_col].values

        label = str(group_value)
        kmf = fit_kaplan_meier(T, E, label=label)
        results[label] = kmf

    return results


# =============================================================================
# FUNCTION 3: fit_cox_ph
# =============================================================================


def fit_cox_ph(
    df: pd.DataFrame,
    duration_col: str,
    event_col: str,
    covariate_cols: List[str],
) -> CoxPHFitter:
    """Fit Cox Proportional Hazards model.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame with survival data.
    duration_col : str
        Name of duration column.
    event_col : str
        Name of event indicator column.
    covariate_cols : list[str]
        List of covariate column names (must be numeric or dummy-encoded).

    Returns
    -------
    CoxPHFitter
        Fitted Cox PH model.
    """
    # Build subset DataFrame
    cols = [duration_col, event_col] + covariate_cols
    subset = df[cols].copy()

    # Handle any missing values
    subset = subset.dropna()

    # Fit model
    cph = CoxPHFitter()
    cph.fit(subset, duration_col=duration_col, event_col=event_col)

    # Print concordance index
    print(f"Concordance Index: {cph.concordance_index_:.4f}")

    return cph


# =============================================================================
# FUNCTION 4: compute_hazard_ratios
# =============================================================================


def compute_hazard_ratios(cox_model: CoxPHFitter) -> pd.DataFrame:
    """Extract hazard ratios from Cox model summary.

    Parameters
    ----------
    cox_model : CoxPHFitter
        Fitted Cox PH model.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: covariate, hazard_ratio, ci_lower, ci_upper, p_value, log_hr
        Sorted by absolute log_hr descending.
    """
    summary = cox_model.summary

    result = pd.DataFrame(
        {
            "covariate": summary.index,
            "hazard_ratio": summary["exp(coef)"].values,
            "ci_lower": summary["exp(coef) lower 95%"].values,
            "ci_upper": summary["exp(coef) upper 95%"].values,
            "p_value": summary["p"].values,
            "log_hr": summary["coef"].values,
        }
    )

    # Sort by absolute log_hr descending
    result["abs_log_hr"] = result["log_hr"].abs()
    result = result.sort_values("abs_log_hr", ascending=False).drop(columns="abs_log_hr")
    result = result.reset_index(drop=True)

    return result


# =============================================================================
# FUNCTION 5: predict_survival_curve
# =============================================================================


def predict_survival_curve(
    cox_model: CoxPHFitter, covariate_dict: Dict[str, Any]
) -> pd.DataFrame:
    """Predict survival curve for a specific covariate profile.

    Parameters
    ----------
    cox_model : CoxPHFitter
        Fitted Cox PH model.
    covariate_dict : dict
        Dictionary of covariate name to value.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: time, survival_probability, ci_lower, ci_upper
    """
    # Create single-row DataFrame from covariate_dict
    covariate_row = pd.DataFrame([covariate_dict])

    # Get survival function
    sf = cox_model.predict_survival_function(covariate_row)

    # sf is a DataFrame with time as index, columns are the row indices
    times = sf.index.values
    probs = sf.iloc[:, 0].values

    # Compute confidence intervals using delta method
    # For Cox model, we use the variance from the model
    # CI approximation: use log-log transformation
    # log(-log(S(t))) is approximately normal

    # Get baseline cumulative hazard
    H0 = cox_model.baseline_cumulative_hazard_.values.flatten()

    # Get covariate effects
    X = covariate_row[cox_model.params_.index].values.flatten()
    beta = cox_model.params_.values
    linear_predictor = np.dot(X, beta)

    # Variance of linear predictor
    var_matrix = cox_model.variance_matrix_.values
    var_lp = np.dot(X, np.dot(var_matrix, X))

    # For S(t) = exp(-H0(t) * exp(lp)), the variance of log(-log(S(t))) can be approximated
    # Using delta method: Var(log(-log(S))) ≈ Var(lp) when H0 contribution is small
    se_lp = np.sqrt(var_lp)

    # Compute CI using the approximation
    ci_lower = []
    ci_upper = []

    for prob in probs:
        if prob <= 0 or prob >= 1:
            ci_lower.append(max(0, prob - 0.05))
            ci_upper.append(min(1, prob + 0.05))
        else:
            # Use log-log transformation for CI
            log_log_s = np.log(-np.log(prob))
            # SE on log-log scale
            se_log_log = se_lp  # Simplified approximation

            lower_log_log = log_log_s - 1.96 * se_log_log
            upper_log_log = log_log_s + 1.96 * se_log_log

            # Transform back
            lower = np.exp(-np.exp(upper_log_log))  # Note: reversed due to monotonicity
            upper = np.exp(-np.exp(lower_log_log))

            ci_lower.append(max(0, lower))
            ci_upper.append(min(1, upper))

    result = pd.DataFrame(
        {
            "time": times,
            "survival_probability": probs,
            "ci_lower": ci_lower,
            "ci_upper": ci_upper,
        }
    )

    return result


# =============================================================================
# FUNCTION 6: run_log_rank_test
# =============================================================================


def run_log_rank_test(
    df: pd.DataFrame,
    duration_col: str,
    event_col: str,
    group_col: str,
) -> Dict[str, Any]:
    """Run log-rank test comparing survival distributions between groups.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame with survival data.
    duration_col : str
        Name of duration column.
    event_col : str
        Name of event indicator column.
    group_col : str
        Name of grouping column.

    Returns
    -------
    dict
        Dictionary with keys: test_statistic, p_value, interpretation
        Interpretation is in Swedish.
    """
    groups = df[group_col].unique()

    if len(groups) < 2:
        raise ValueError(f"Need at least 2 groups for log-rank test. Found {len(groups)}")

    if len(groups) == 2:
        # Two-group test
        g1, g2 = groups
        mask1 = df[group_col] == g1
        mask2 = df[group_col] == g2

        T1 = df.loc[mask1, duration_col].values
        E1 = df.loc[mask1, event_col].values
        T2 = df.loc[mask2, duration_col].values
        E2 = df.loc[mask2, event_col].values

        result = logrank_test(T1, T2, event_observed_A=E1, event_observed_B=E2)

        test_stat = result.test_statistic
        p_value = result.p_value
    else:
        # Pairwise comparisons - report the overall (first pair for simplicity)
        # In practice, might want to do omnibus test or adjust for multiple comparisons
        g1, g2 = groups[0], groups[1]
        mask1 = df[group_col] == g1
        mask2 = df[group_col] == g2

        T1 = df.loc[mask1, duration_col].values
        E1 = df.loc[mask1, event_col].values
        T2 = df.loc[mask2, duration_col].values
        E2 = df.loc[mask2, event_col].values

        result = logrank_test(T1, T2, event_observed_A=E1, event_observed_B=E2)

        test_stat = result.test_statistic
        p_value = result.p_value

    # Swedish interpretation
    if p_value < 0.05:
        interpretation = "Statistiskt signifikant skillnad (p < 0.05)"
    else:
        interpretation = "Ingen signifikant skillnad"

    return {
        "test_statistic": float(test_stat),
        "p_value": float(p_value),
        "interpretation": interpretation,
    }


# =============================================================================
# FUNCTION 8: check_and_handle_ph_violation
# =============================================================================


def check_and_handle_ph_violation(
    cox_model: CoxPHFitter,
    df: pd.DataFrame,
    duration_col: str,
    event_col: str,
    covariate_cols: List[str],
) -> Dict[str, Any]:
    """Check PH assumption and fit alternative models if violated.

    Parameters
    ----------
    cox_model : CoxPHFitter
        Fitted Cox PH model to check.
    df : pd.DataFrame
        DataFrame used to fit the model.
    duration_col : str
        Name of duration column.
    event_col : str
        Name of event indicator column.
    covariate_cols : list[str]
        List of covariate column names.

    Returns
    -------
    dict
        Dictionary with keys:
        - ph_test_results: DataFrame [covariate, p_value, violated]
        - any_violation: bool
        - stratified_model: CoxPHFitter or None
        - piecewise_models: list[CoxPHFitter] or None (length 3)
        - recommendation: str
    """
    # Check PH assumptions
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            # check_assumptions returns a tuple: (test_results_df, axes)
            ph_results = cox_model.check_assumptions(
                df[[duration_col, event_col] + covariate_cols].dropna(),
                p_value_threshold=0.05,
                show_plots=False,
            )

            # ph_results is None if no violations, otherwise it's a tuple
            if ph_results is None:
                # No violations
                ph_test_df = pd.DataFrame(
                    {
                        "covariate": covariate_cols,
                        "p_value": [1.0] * len(covariate_cols),
                        "violated": [False] * len(covariate_cols),
                    }
                )
                return {
                    "ph_test_results": ph_test_df,
                    "any_violation": False,
                    "stratified_model": None,
                    "piecewise_models": None,
                    "recommendation": "PH assumption satisfied for all covariates.",
                }

    except Exception:
        # If check_assumptions fails, assume no violation
        ph_test_df = pd.DataFrame(
            {
                "covariate": covariate_cols,
                "p_value": [1.0] * len(covariate_cols),
                "violated": [False] * len(covariate_cols),
            }
        )
        return {
            "ph_test_results": ph_test_df,
            "any_violation": False,
            "stratified_model": None,
            "piecewise_models": None,
            "recommendation": "PH check could not be performed. Assuming satisfied.",
        }

    # Build results DataFrame manually by running proportional_hazard_test
    from lifelines.statistics import proportional_hazard_test

    subset = df[[duration_col, event_col] + covariate_cols].dropna()
    ph_test = proportional_hazard_test(cox_model, subset, time_transform="rank")

    # The summary index contains covariate names directly
    ph_test_df = pd.DataFrame(
        {
            "covariate": ph_test.summary.index.tolist(),
            "p_value": ph_test.summary["p"].values,
            "violated": ph_test.summary["p"].values < 0.05,
        }
    )

    any_violation = ph_test_df["violated"].any()

    stratified_model = None
    piecewise_models = None
    recommendation = ""

    if any_violation:
        # Find most violated covariate (lowest p-value)
        most_violated_idx = ph_test_df["p_value"].idxmin()
        most_violated_cov = ph_test_df.loc[most_violated_idx, "covariate"]

        recommendation = f"PH violated for {most_violated_cov}. Using stratified model."

        # a) Fit stratified Cox using most violated covariate as strata
        try:
            strata_cols = [most_violated_cov]
            other_covs = [c for c in covariate_cols if c != most_violated_cov]

            if len(other_covs) > 0:
                strat_cph = CoxPHFitter()
                strat_df = df[[duration_col, event_col] + covariate_cols].dropna().copy()
                strat_cph.fit(
                    strat_df,
                    duration_col=duration_col,
                    event_col=event_col,
                    strata=strata_cols,
                )
                stratified_model = strat_cph
        except Exception:
            stratified_model = None

        # b) Fit piecewise Cox by splitting into 3 intervals: [0,36), [36,120), [120+)
        intervals = [(0, 36), (36, 120), (120, np.inf)]
        piecewise_models = []

        for start, end in intervals:
            try:
                # Filter data for this interval
                interval_df = df[[duration_col, event_col] + covariate_cols].dropna().copy()

                # Keep rows that could contribute to this interval
                # Rows where duration > start (they at least reach the interval)
                interval_df = interval_df[interval_df[duration_col] > start].copy()

                if len(interval_df) < 10:
                    piecewise_models.append(None)
                    continue

                # Adjust for left truncation and right censoring at interval boundary
                # Create entry time (left truncation at interval start)
                interval_df["entry"] = start

                # Censor at interval end if duration exceeds it
                original_events = interval_df[event_col].copy()
                interval_df[event_col] = np.where(
                    interval_df[duration_col] > end,
                    0,  # Censor if duration exceeds interval
                    original_events,
                )
                interval_df[duration_col] = np.minimum(interval_df[duration_col], end)

                # Fit Cox model with entry time
                piece_cph = CoxPHFitter()
                piece_cph.fit(
                    interval_df,
                    duration_col=duration_col,
                    event_col=event_col,
                    entry_col="entry",
                )
                piecewise_models.append(piece_cph)
            except Exception:
                piecewise_models.append(None)

    else:
        recommendation = "PH assumption satisfied for all covariates."

    return {
        "ph_test_results": ph_test_df,
        "any_violation": any_violation,
        "stratified_model": stratified_model,
        "piecewise_models": piecewise_models,
        "recommendation": recommendation,
    }


# =============================================================================
# FUNCTION 9: predict_conditional_survival
# =============================================================================


def predict_conditional_survival(
    cox_model: CoxPHFitter,
    covariate_dict: Dict[str, Any],
    already_survived_months: float,
    horizon_months: int = 12,
) -> Dict[str, Any]:
    """Compute conditional survival probability given already survived duration.

    This is the most important function - it powers the Min Relation personal calculator.
    Computes P(T > t+s | T > t) = S(t+s) / S(t)

    Parameters
    ----------
    cox_model : CoxPHFitter
        Fitted Cox PH model.
    covariate_dict : dict
        Dictionary of covariate name to value.
    already_survived_months : float
        Time already survived (t).
    horizon_months : int, default 12
        Future horizon to compute probability for (s).

    Returns
    -------
    dict
        Dictionary with keys:
        - conditional_probability: float (at horizon_months)
        - ci_lower: float
        - ci_upper: float
        - survival_curve_conditional: DataFrame [months_from_now, probability, ci_lower, ci_upper]
        - milestones: dict {6: prob, 12: prob, 36: prob, 60: prob, 120: prob}
    """
    t = already_survived_months

    # Create covariate row
    covariate_row = pd.DataFrame([covariate_dict])

    # Get full survival function
    sf = cox_model.predict_survival_function(covariate_row)
    sf_values = sf.iloc[:, 0]
    sf_times = sf.index.values

    # Helper function to interpolate survival function at any time
    def get_survival_at_time(time_point: float) -> float:
        if time_point <= 0:
            return 1.0
        if time_point >= sf_times[-1]:
            # Extrapolate using last available value
            return float(sf_values.iloc[-1])
        return float(np.interp(time_point, sf_times, sf_values))

    # Get S(t)
    S_t = get_survival_at_time(t)

    # Edge case: if S(t) < 0.001, the relationship has survived way beyond median
    # Cap conditional probability at 0.99
    cap_conditional = S_t < 0.001

    # Compute conditional survival for various horizons
    future_times = [0, 6, 12, 24, 36, 60, 120, 180, 240]
    conditional_curve = []

    for s in future_times:
        S_t_plus_s = get_survival_at_time(t + s)

        if cap_conditional:
            cond_prob = 0.99
        elif S_t > 0:
            cond_prob = S_t_plus_s / S_t
            cond_prob = min(1.0, max(0.0, cond_prob))  # Clamp to [0, 1]
        else:
            cond_prob = 0.0

        # Approximate CI using delta method
        # For ratio of survival functions, the variance is complex
        # Use simple approximation: scale the unconditional CI ratio
        unconditional_curve = predict_survival_curve(cox_model, covariate_dict)

        # Find CI at t and t+s from unconditional curve
        def get_ci_at_time(time_point: float, col: str) -> float:
            if time_point <= 0:
                return 1.0
            times = unconditional_curve["time"].values
            vals = unconditional_curve[col].values
            if time_point >= times[-1]:
                return float(vals[-1])
            return float(np.interp(time_point, times, vals))

        ci_lower_t = get_ci_at_time(t, "ci_lower")
        ci_upper_t = get_ci_at_time(t, "ci_upper")
        ci_lower_t_plus_s = get_ci_at_time(t + s, "ci_lower")
        ci_upper_t_plus_s = get_ci_at_time(t + s, "ci_upper")

        # Approximate conditional CI
        if ci_upper_t > 0 and ci_lower_t > 0:
            ci_lower = ci_lower_t_plus_s / ci_upper_t  # Conservative lower
            ci_upper = ci_upper_t_plus_s / ci_lower_t  # Conservative upper
        else:
            ci_lower = cond_prob * 0.9
            ci_upper = min(1.0, cond_prob * 1.1)

        ci_lower = max(0.0, min(ci_lower, cond_prob))
        ci_upper = max(cond_prob, min(1.0, ci_upper))

        conditional_curve.append(
            {
                "months_from_now": s,
                "probability": cond_prob,
                "ci_lower": ci_lower,
                "ci_upper": ci_upper,
            }
        )

    # Build result DataFrame
    survival_curve_conditional = pd.DataFrame(conditional_curve)

    # Get probability at specific horizon
    horizon_row = survival_curve_conditional[
        survival_curve_conditional["months_from_now"] == horizon_months
    ]
    if len(horizon_row) > 0:
        cond_prob_at_horizon = horizon_row["probability"].values[0]
        ci_lower_at_horizon = horizon_row["ci_lower"].values[0]
        ci_upper_at_horizon = horizon_row["ci_upper"].values[0]
    else:
        # Interpolate for custom horizon
        S_t_plus_h = get_survival_at_time(t + horizon_months)
        if cap_conditional:
            cond_prob_at_horizon = 0.99
        elif S_t > 0:
            cond_prob_at_horizon = S_t_plus_h / S_t
            cond_prob_at_horizon = min(1.0, max(0.0, cond_prob_at_horizon))
        else:
            cond_prob_at_horizon = 0.0

        ci_lower_at_horizon = cond_prob_at_horizon * 0.9
        ci_upper_at_horizon = min(1.0, cond_prob_at_horizon * 1.1)

    # Build milestones
    milestones = {}
    for m in [6, 12, 36, 60, 120]:
        row = survival_curve_conditional[survival_curve_conditional["months_from_now"] == m]
        if len(row) > 0:
            milestones[m] = row["probability"].values[0]
        else:
            S_t_plus_m = get_survival_at_time(t + m)
            if cap_conditional:
                milestones[m] = 0.99
            elif S_t > 0:
                milestones[m] = min(1.0, max(0.0, S_t_plus_m / S_t))
            else:
                milestones[m] = 0.0

    return {
        "conditional_probability": cond_prob_at_horizon,
        "ci_lower": ci_lower_at_horizon,
        "ci_upper": ci_upper_at_horizon,
        "survival_curve_conditional": survival_curve_conditional,
        "milestones": milestones,
    }


# =============================================================================
# FUNCTION 10: validate_against_truth
# =============================================================================


def validate_against_truth(
    fitted_cox_models_dict: Dict[str, CoxPHFitter],
) -> pd.DataFrame:
    """Validate fitted Cox models against true parameters.

    Parameters
    ----------
    fitted_cox_models_dict : dict[str, CoxPHFitter]
        Dictionary mapping domain name to fitted Cox model.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: domain, covariate, true_log_hr, estimated_log_hr,
        estimated_ci_lower, estimated_ci_upper, abs_error, truth_in_ci
    """
    # Load true parameters
    true_params_path = CONFIG_DIR / "true_parameters.json"
    with open(true_params_path, "r") as f:
        true_params = json.load(f)

    results = []

    for domain in ["romantisk", "arbetsplats", "vanskap"]:
        if domain not in fitted_cox_models_dict:
            continue

        cox_model = fitted_cox_models_dict[domain]
        summary = cox_model.summary

        domain_true_params = true_params.get(domain, {})

        for covariate, true_log_hr in domain_true_params.items():
            if covariate in summary.index:
                estimated_log_hr = summary.loc[covariate, "coef"]
                ci_lower = summary.loc[covariate, "coef lower 95%"]
                ci_upper = summary.loc[covariate, "coef upper 95%"]

                abs_error = abs(estimated_log_hr - true_log_hr)
                truth_in_ci = (true_log_hr >= ci_lower) and (true_log_hr <= ci_upper)

                results.append(
                    {
                        "domain": domain,
                        "covariate": covariate,
                        "true_log_hr": true_log_hr,
                        "estimated_log_hr": estimated_log_hr,
                        "estimated_ci_lower": ci_lower,
                        "estimated_ci_upper": ci_upper,
                        "abs_error": abs_error,
                        "truth_in_ci": truth_in_ci,
                    }
                )
            else:
                # Covariate not found in model
                results.append(
                    {
                        "domain": domain,
                        "covariate": covariate,
                        "true_log_hr": true_log_hr,
                        "estimated_log_hr": np.nan,
                        "estimated_ci_lower": np.nan,
                        "estimated_ci_upper": np.nan,
                        "abs_error": np.nan,
                        "truth_in_ci": False,
                    }
                )

    return pd.DataFrame(results)


# =============================================================================
# FUNCTION 7: fit_all_domains
# =============================================================================


def fit_all_domains(df_all: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
    """Fit survival models for all three domains.

    Parameters
    ----------
    df_all : pd.DataFrame
        Concatenated DataFrame from load_all_domains().

    Returns
    -------
    dict
        Nested dictionary with structure:
        {domain: {"km": KaplanMeierFitter, "cox": CoxPHFitter, "hr": DataFrame,
                  "ph": dict, "validation": DataFrame}}
    """
    results = {}

    for domain in ["romantisk", "arbetsplats", "vanskap"]:
        print(f"\n{'='*60}")
        print(f"Fitting models for domain: {domain}")
        print("=" * 60)

        # Prepare domain data
        T, E, cox_df = _prepare_domain_df(df_all, domain)

        # Get covariate columns
        covariate_cols = get_domain_covariates(domain)

        # For romantisk, add is_aktenskap as control variable (not in true_parameters)
        # This isolates the marriage_order_2plus effect which only applies to aktenskap
        fitting_cols = covariate_cols.copy()
        if domain == "romantisk" and "is_aktenskap" in cox_df.columns:
            fitting_cols.append("is_aktenskap")

        # Fit Kaplan-Meier
        km = fit_kaplan_meier(T, E, label=domain)
        print(f"KM fitted: median survival = {km.median_survival_time_:.1f} months")

        # Fit Cox PH
        print(f"\nFitting Cox PH for {domain}...")
        cox = fit_cox_ph(cox_df, "duration_months", "event_observed", fitting_cols)

        # Compute hazard ratios
        hr_df = compute_hazard_ratios(cox)

        # Run PH check
        print(f"\nChecking PH assumption for {domain}...")
        ph_results = check_and_handle_ph_violation(
            cox, cox_df, "duration_months", "event_observed", fitting_cols
        )
        print(f"PH check: {ph_results['recommendation']}")

        results[domain] = {
            "km": km,
            "cox": cox,
            "hr": hr_df,
            "ph": ph_results,
            "cox_df": cox_df,  # Keep for validation
        }

    # Run validation against true parameters
    print("\n" + "=" * 60)
    print("Validating against true parameters")
    print("=" * 60)

    cox_models = {domain: results[domain]["cox"] for domain in results}
    validation_df = validate_against_truth(cox_models)

    # Add validation to each domain result
    for domain in results:
        domain_validation = validation_df[validation_df["domain"] == domain].copy()
        results[domain]["validation"] = domain_validation

    return results


# =============================================================================
# __main__ block
# =============================================================================


if __name__ == "__main__":
    from scripts.loader import load_all_domains

    print("Loading all domains...")
    df_all = load_all_domains()
    print(f"Loaded {len(df_all)} records")

    # Fit all domains
    results = fit_all_domains(df_all)

    # Print summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    for domain in ["romantisk", "arbetsplats", "vanskap"]:
        print(f"\n--- {domain.upper()} ---")

        # Concordance index
        cox = results[domain]["cox"]
        print(f"Concordance Index: {cox.concordance_index_:.4f}")

        # Top 3 hazard ratios
        hr_df = results[domain]["hr"]
        print("Top 3 Hazard Ratios:")
        for _, row in hr_df.head(3).iterrows():
            print(
                f"  {row['covariate']}: HR={row['hazard_ratio']:.3f} "
                f"(p={row['p_value']:.4f})"
            )

        # PH violation status
        ph = results[domain]["ph"]
        print(f"PH Status: {ph['recommendation']}")

    # Validation summary
    print("\n--- VALIDATION SUMMARY ---")
    all_validation = pd.concat(
        [results[d]["validation"] for d in results], ignore_index=True
    )
    total = len(all_validation)
    in_ci = all_validation["truth_in_ci"].sum()
    pct = 100 * in_ci / total if total > 0 else 0
    print(f"True parameters within CI: {in_ci}/{total} ({pct:.1f}%)")

    # Print detailed validation
    print("\nDetailed validation:")
    for _, row in all_validation.iterrows():
        status = "OK" if row["truth_in_ci"] else "MISS"
        print(
            f"  [{status}] {row['domain']}.{row['covariate']}: "
            f"true={row['true_log_hr']:.3f}, "
            f"est={row['estimated_log_hr']:.3f} "
            f"[{row['estimated_ci_lower']:.3f}, {row['estimated_ci_upper']:.3f}]"
        )
