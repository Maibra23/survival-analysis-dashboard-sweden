"""Competing risks analysis for multi-event survival data.

This module implements cumulative incidence functions (CIF) using the Aalen-Johansen
estimator and cause-specific hazard models for analyzing survival data where multiple
mutually exclusive event types can occur.

WHY STANDARD KAPLAN-MEIER OVERESTIMATES EVENT PROBABILITIES
------------------------------------------------------------
Standard Kaplan-Meier (KM) estimation treats competing events as censored observations.
This is problematic because:

1. When computing the probability of divorce, KM treats deaths and emigrations as
   censorings, implying those subjects "could have divorced" if followed longer.
   
2. In reality, someone who dies CANNOT subsequently divorce - death precludes divorce.
   By treating death as censoring, KM inflates the apparent divorce rate.

3. The sum of KM-estimated probabilities for all causes can exceed 1.0, which is
   impossible since events are mutually exclusive.

The Aalen-Johansen estimator (cumulative incidence function) correctly accounts for
competing risks by computing: CIF_k(t) = sum over t_i <= t of [h_k(t_i) * S(t_{i-1})]
where h_k is the cause-specific hazard and S is the OVERALL survival (probability of
no event of any type).

CAUSE-SPECIFIC HAZARD VS SUBDISTRIBUTION HAZARD
-----------------------------------------------
Two modeling approaches exist for competing risks:

1. CAUSE-SPECIFIC HAZARD (implemented here):
   - Rate of cause k among those STILL AT RISK (haven't experienced any event)
   - h_k(t) = lim[dt->0] P(t <= T < t+dt, cause=k | T >= t) / dt
   - Interpretation: "Among people who haven't experienced any event, what's the
     instantaneous rate of experiencing cause k?"
   - Use when: Understanding biological/behavioral mechanisms driving each cause
   - Fitted via standard Cox PH treating other causes as censored
   
2. SUBDISTRIBUTION HAZARD (Fine-Gray model, not implemented here):
   - Rate of cause k treating competing events as if subjects remain "at risk"
   - People who experienced competing events stay in the risk set indefinitely
   - Interpretation: "What's the effect of covariates on the cumulative incidence?"
   - Use when: Predicting absolute risk, clinical prediction models
   - More directly models CIF, but harder to interpret mechanistically

WHEN TO USE EACH APPROACH
-------------------------
- Cause-specific hazard: Etiological research, understanding WHY events occur
- Subdistribution hazard: Prognostic research, predicting WHO will experience events

Example: Studying why some marriages end in divorce vs death
- Cause-specific: "Does education affect the divorce rate among intact marriages?"
- Subdistribution: "What's the predicted probability of divorce by year 10?"

Domains and competing event types:
- romantisk_aktenskap: skilsmassa, dodsfall, emigration
- romantisk_samboskap: separation, converted_to_marriage, emigration  
- arbetsplats: egen_uppsagning, arbetsgivare_uppsagning, pension,
               sjukskrivning, foraldraledighet, visstid_utgang
- vanskap: distance_drift, conflict, life_transition
"""

import warnings
from typing import Dict, List, Optional

import numpy as np
import pandas as pd
from lifelines import CoxPHFitter, KaplanMeierFitter


# Minimum events threshold for reliable CIF estimation
MIN_EVENTS_THRESHOLD = 10


def compute_cumulative_incidence(
    df: pd.DataFrame,
    duration_col: str,
    event_type_col: str,
    cause_of_interest: str,
    competing_causes: List[str],
    confidence_level: float = 0.95,
) -> pd.DataFrame:
    """Compute cumulative incidence function using the Aalen-Johansen estimator.

    The Aalen-Johansen estimator correctly accounts for competing risks by
    computing the probability of experiencing a specific cause given that
    competing events preclude the cause of interest.

    Algorithm:
    1. Compute overall survival S(t) using Kaplan-Meier treating ALL events as events
    2. Compute cause-specific hazard h_k(t) = d_k(t) / n(t) at each event time
    3. CIF_k(t) = cumulative sum of h_k(t_i) * S(t_{i-1})

    Parameters
    ----------
    df : pd.DataFrame
        Survival data with duration and event type columns.
    duration_col : str
        Column name for time to event/censoring.
    event_type_col : str
        Column name for event type (including "censored" for censored observations).
    cause_of_interest : str
        The specific cause to compute CIF for.
    competing_causes : list[str]
        List of competing event types that preclude cause_of_interest.
    confidence_level : float, default 0.95
        Confidence level for confidence intervals.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: time, cumulative_incidence, ci_lower, ci_upper

    Notes
    -----
    If fewer than MIN_EVENTS_THRESHOLD events of cause_of_interest occur,
    a warning is issued but computation proceeds with wider confidence intervals.
    """
    df = df.copy()
    
    # Validate columns exist
    if duration_col not in df.columns:
        raise ValueError(f"Duration column '{duration_col}' not found in DataFrame")
    if event_type_col not in df.columns:
        raise ValueError(f"Event type column '{event_type_col}' not found in DataFrame")
    
    # Count events of interest
    n_cause_events = (df[event_type_col] == cause_of_interest).sum()
    if n_cause_events == 0:
        warnings.warn(
            f"No events of type '{cause_of_interest}' found. "
            "Returning zero CIF.",
            UserWarning,
        )
        return pd.DataFrame({
            "time": [0.0],
            "cumulative_incidence": [0.0],
            "ci_lower": [0.0],
            "ci_upper": [0.0],
        })
    
    if n_cause_events < MIN_EVENTS_THRESHOLD:
        warnings.warn(
            f"Only {n_cause_events} events of type '{cause_of_interest}' found "
            f"(threshold: {MIN_EVENTS_THRESHOLD}). CIF estimates may be unreliable.",
            UserWarning,
        )
    
    # All causes to consider (cause of interest + competing causes)
    all_causes = [cause_of_interest] + list(competing_causes)
    
    # Create binary event indicator: 1 if ANY event occurred, 0 if censored
    df["_any_event"] = df[event_type_col].isin(all_causes).astype(int)
    
    # Sort by time
    df = df.sort_values(duration_col).reset_index(drop=True)
    
    # Get unique event times (where any event occurred)
    event_times = df.loc[df["_any_event"] == 1, duration_col].unique()
    event_times = np.sort(event_times)
    
    if len(event_times) == 0:
        return pd.DataFrame({
            "time": [0.0],
            "cumulative_incidence": [0.0],
            "ci_lower": [0.0],
            "ci_upper": [0.0],
        })
    
    # Compute overall survival S(t) using Kaplan-Meier
    km = KaplanMeierFitter()
    km.fit(
        durations=df[duration_col],
        event_observed=df["_any_event"],
    )
    
    # Get survival function at each time point
    # S(t-) is the survival just before time t
    survival_timeline = km.survival_function_at_times(event_times).values.flatten()
    
    # Compute cause-specific hazard and CIF at each event time
    times = []
    cif_values = []
    variances = []
    
    cumulative_cif = 0.0
    cumulative_var = 0.0
    
    for i, t in enumerate(event_times):
        # Number at risk just before time t
        n_at_risk = (df[duration_col] >= t).sum()
        
        if n_at_risk == 0:
            continue
        
        # Number of cause_of_interest events at time t
        d_k = ((df[duration_col] == t) & (df[event_type_col] == cause_of_interest)).sum()
        
        # Cause-specific hazard at time t
        h_k = d_k / n_at_risk
        
        # Overall survival just before time t (S(t-))
        if i == 0:
            S_prev = 1.0
        else:
            # Use survival at previous event time
            S_prev = survival_timeline[i - 1]
        
        # Increment CIF: CIF(t) = CIF(t-) + h_k(t) * S(t-)
        increment = h_k * S_prev
        cumulative_cif += increment
        
        # Variance estimation using Greenwood-like formula
        # Var(CIF) approx= sum of [S(t-)^2 * h_k(t) * (1-h_k(t)) / n(t)]
        if n_at_risk > 1:
            var_increment = (S_prev ** 2) * h_k * (1 - h_k) / n_at_risk
            cumulative_var += var_increment
        
        times.append(t)
        cif_values.append(cumulative_cif)
        variances.append(cumulative_var)
    
    # Convert to arrays
    times = np.array(times)
    cif_values = np.array(cif_values)
    variances = np.array(variances)
    
    # Compute confidence intervals
    # Use log transformation for better coverage: log(CIF) ~ N(log(CIF), var/CIF^2)
    alpha = 1 - confidence_level
    z = 1.96  # Normal quantile for 95% CI
    
    # Standard errors
    se = np.sqrt(np.maximum(variances, 0))
    
    # Linear CI (simpler, works well for moderate CIF values)
    ci_lower = np.maximum(0.0, cif_values - z * se)
    ci_upper = np.minimum(1.0, cif_values + z * se)
    
    # Add time 0 at the beginning
    times = np.concatenate([[0.0], times])
    cif_values = np.concatenate([[0.0], cif_values])
    ci_lower = np.concatenate([[0.0], ci_lower])
    ci_upper = np.concatenate([[0.0], ci_upper])
    
    return pd.DataFrame({
        "time": times,
        "cumulative_incidence": cif_values,
        "ci_lower": ci_lower,
        "ci_upper": ci_upper,
    })


def compute_all_cifs(
    df: pd.DataFrame,
    duration_col: str,
    event_type_col: str,
) -> Dict[str, pd.DataFrame]:
    """Compute cumulative incidence functions for all event types.

    For each unique non-censored event type, computes the CIF treating all
    other event types as competing causes.

    Parameters
    ----------
    df : pd.DataFrame
        Survival data with duration and event type columns.
    duration_col : str
        Column name for time to event/censoring.
    event_type_col : str
        Column name for event type (including "censored" for censored observations).

    Returns
    -------
    dict[str, pd.DataFrame]
        Dictionary mapping each event type string to its CIF DataFrame.
        Each DataFrame has columns: time, cumulative_incidence, ci_lower, ci_upper

    Notes
    -----
    Used for stacked area charts in the dashboard. The sum of all CIFs at any
    time point should be <= 1.0 (with equality only if censoring probability is 0).

    Examples
    --------
    >>> cifs = compute_all_cifs(df, "duration_months", "event_type")
    >>> cifs.keys()  # For arbetsplats domain
    dict_keys(['egen_uppsagning', 'arbetsgivare_uppsagning', 'pension',
               'sjukskrivning', 'foraldraledighet', 'visstid_utgang'])
    """
    # Get all unique event types, excluding "censored"
    all_event_types = df[event_type_col].unique()
    non_censored_types = [et for et in all_event_types if et != "censored"]
    non_censored_types = sorted(non_censored_types)
    
    if len(non_censored_types) == 0:
        warnings.warn("No non-censored event types found in data.", UserWarning)
        return {}
    
    # Compute CIF for each cause
    cifs = {}
    for cause in non_censored_types:
        competing = [c for c in non_censored_types if c != cause]
        cif_df = compute_cumulative_incidence(
            df=df,
            duration_col=duration_col,
            event_type_col=event_type_col,
            cause_of_interest=cause,
            competing_causes=competing,
        )
        cifs[cause] = cif_df
    
    return cifs


def fit_cause_specific_cox(
    df: pd.DataFrame,
    duration_col: str,
    event_type_col: str,
    covariate_cols: List[str],
    cause: str,
) -> CoxPHFitter:
    """Fit a cause-specific Cox proportional hazards model.

    In cause-specific hazard modeling, only the specified cause is treated as
    an event. All other event types (competing causes) AND censored observations
    are treated as censored (event=0).

    This approach answers: "Among subjects who haven't experienced any event,
    what's the effect of covariates on the rate of experiencing this specific cause?"

    Parameters
    ----------
    df : pd.DataFrame
        Survival data with duration, event type, and covariate columns.
    duration_col : str
        Column name for time to event/censoring.
    event_type_col : str
        Column name for event type.
    covariate_cols : list[str]
        List of covariate column names to include in the model.
    cause : str
        The specific cause to model (all other events treated as censored).

    Returns
    -------
    CoxPHFitter
        Fitted Cox model for the specified cause.

    Raises
    ------
    ValueError
        If no events of the specified cause are found.
        If required columns are missing.

    Notes
    -----
    Cause-specific hazard ratios estimate the effect of covariates on the
    instantaneous rate of the specific cause among those still at risk.
    They do NOT directly translate to effects on cumulative incidence.

    For predicting absolute risk, consider subdistribution hazard models
    (Fine-Gray), which directly model the CIF. However, cause-specific
    models are preferred for understanding causal mechanisms.
    """
    df = df.copy()
    
    # Validate columns
    missing_cols = []
    if duration_col not in df.columns:
        missing_cols.append(duration_col)
    if event_type_col not in df.columns:
        missing_cols.append(event_type_col)
    for col in covariate_cols:
        if col not in df.columns:
            missing_cols.append(col)
    
    if missing_cols:
        raise ValueError(f"Missing columns: {missing_cols}")
    
    # Create binary event indicator for this specific cause
    df["_event_indicator"] = (df[event_type_col] == cause).astype(int)
    
    # Check we have events
    n_events = df["_event_indicator"].sum()
    if n_events == 0:
        raise ValueError(f"No events of type '{cause}' found in data")
    
    if n_events < MIN_EVENTS_THRESHOLD:
        warnings.warn(
            f"Only {n_events} events of type '{cause}' found. "
            "Cox model estimates may be unstable.",
            UserWarning,
        )
    
    # Build fitting DataFrame with only needed columns
    fit_cols = [duration_col, "_event_indicator"] + list(covariate_cols)
    fit_df = df[fit_cols].copy()
    
    # Drop rows with missing values in covariates
    n_before = len(fit_df)
    fit_df = fit_df.dropna(subset=covariate_cols)
    n_after = len(fit_df)
    if n_after < n_before:
        warnings.warn(
            f"Dropped {n_before - n_after} rows with missing covariate values.",
            UserWarning,
        )
    
    # Fit Cox model
    cph = CoxPHFitter()
    cph.fit(
        fit_df,
        duration_col=duration_col,
        event_col="_event_indicator",
    )
    
    return cph


def compare_competing_risks_by_group(
    df: pd.DataFrame,
    duration_col: str,
    event_type_col: str,
    group_col: str,
) -> Dict[str, Dict[str, pd.DataFrame]]:
    """Compare cumulative incidence functions across groups.

    For each unique value in the grouping column, computes CIFs for all
    event types. Useful for comparing how competing risks differ across
    subpopulations (e.g., by education level, region, or sector).

    Parameters
    ----------
    df : pd.DataFrame
        Survival data with duration, event type, and grouping columns.
    duration_col : str
        Column name for time to event/censoring.
    event_type_col : str
        Column name for event type.
    group_col : str
        Column name for grouping variable.

    Returns
    -------
    dict[str, dict[str, pd.DataFrame]]
        Nested dictionary: {group_value: {event_type: CIF_DataFrame}}
        Each CIF_DataFrame has columns: time, cumulative_incidence, ci_lower, ci_upper

    Examples
    --------
    >>> results = compare_competing_risks_by_group(
    ...     df, "duration_months", "event_type", "education_level"
    ... )
    >>> # Access CIF for divorce among those with university education
    >>> results["hogskola"]["skilsmassa"]

    Notes
    -----
    Small subgroups may have unreliable CIF estimates. Check warnings for
    causes with fewer than MIN_EVENTS_THRESHOLD events.
    """
    if group_col not in df.columns:
        raise ValueError(f"Group column '{group_col}' not found in DataFrame")
    
    # Get unique group values
    groups = df[group_col].dropna().unique()
    groups = sorted(groups, key=str)
    
    results = {}
    for group in groups:
        group_df = df[df[group_col] == group].copy()
        
        if len(group_df) == 0:
            warnings.warn(f"No data for group '{group}'", UserWarning)
            continue
        
        # Compute all CIFs for this group
        group_cifs = compute_all_cifs(
            df=group_df,
            duration_col=duration_col,
            event_type_col=event_type_col,
        )
        
        # Convert group value to string for consistent keys
        results[str(group)] = group_cifs
    
    return results


def validate_cif_properties(
    cifs: Dict[str, pd.DataFrame],
    tolerance: float = 1e-6,
) -> Dict[str, bool]:
    """Validate that CIF values satisfy required properties.

    Checks:
    1. All CIF values are in [0, 1]
    2. CIF values are non-decreasing over time
    3. Sum of all CIFs at any time point is <= 1.0

    Parameters
    ----------
    cifs : dict[str, pd.DataFrame]
        Dictionary of CIF DataFrames as returned by compute_all_cifs.
    tolerance : float, default 1e-6
        Numerical tolerance for comparisons.

    Returns
    -------
    dict[str, bool]
        Dictionary with validation results:
        - "values_in_range": All CIF values in [0, 1]
        - "non_decreasing": All CIFs are non-decreasing
        - "sum_valid": Sum of CIFs <= 1.0 at all time points
    """
    if not cifs:
        return {
            "values_in_range": True,
            "non_decreasing": True,
            "sum_valid": True,
        }
    
    values_in_range = True
    non_decreasing = True
    
    # Check individual CIF properties
    for cause, cif_df in cifs.items():
        cif_values = cif_df["cumulative_incidence"].values
        
        # Check range [0, 1]
        if np.any(cif_values < -tolerance) or np.any(cif_values > 1.0 + tolerance):
            values_in_range = False
        
        # Check non-decreasing
        if len(cif_values) > 1:
            diffs = np.diff(cif_values)
            if np.any(diffs < -tolerance):
                non_decreasing = False
    
    # Check sum across all causes at common time points
    sum_valid = True
    
    # Get all unique time points
    all_times = set()
    for cif_df in cifs.values():
        all_times.update(cif_df["time"].values)
    all_times = sorted(all_times)
    
    for t in all_times:
        total_cif = 0.0
        for cif_df in cifs.values():
            # Find CIF value at or just before time t
            mask = cif_df["time"] <= t
            if mask.any():
                total_cif += cif_df.loc[mask, "cumulative_incidence"].iloc[-1]
        
        if total_cif > 1.0 + tolerance:
            sum_valid = False
            break
    
    return {
        "values_in_range": values_in_range,
        "non_decreasing": non_decreasing,
        "sum_valid": sum_valid,
    }
