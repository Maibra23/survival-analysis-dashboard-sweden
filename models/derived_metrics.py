"""Display summaries derived from already fitted estimators.

This module adds no new modelling assumptions. Every function either reads
attributes of fitted lifelines objects, applies a standard lifelines estimator
to data that the dashboard already uses, or performs bookkeeping arithmetic
(counts, differences, weights). Existing functions in ``survival_models`` and
``competing_risks`` are reused and never modified.

Functions are pure (no Streamlit) so they can be unit tested.
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Sequence

import numpy as np
import pandas as pd
from lifelines import KaplanMeierFitter
from lifelines.statistics import multivariate_logrank_test
from lifelines.utils import median_survival_times

from models.survival_models import fit_cox_ph, fit_kaplan_meier


# ---------------------------------------------------------------------------
# Kaplan-Meier summaries
# ---------------------------------------------------------------------------


def number_at_risk(T: np.ndarray, times: Iterable[float]) -> np.ndarray:
    """Number of subjects still under observation (duration >= t) at each time."""
    T = np.asarray(T, dtype=float)
    return np.array([int(np.sum(T >= float(t))) for t in times], dtype=int)


def censoring_marks(kmf: KaplanMeierFitter, T: np.ndarray, E: np.ndarray, resolution: float = 1.0):
    """Censoring positions on the KM curve, grouped to a time resolution (months).

    Returns ``(times, survival, counts)`` where each time is a resolution bin
    in which at least one observation was censored. Grouping keeps the figure
    readable with 10 000 observations without hiding where censoring occurs.
    """
    T = np.asarray(T, dtype=float)
    E = np.asarray(E).astype(int)
    cens = T[E == 0]
    if cens.size == 0:
        return np.array([]), np.array([]), np.array([], dtype=int)
    bins = np.floor(cens / resolution) * resolution
    uniq, counts = np.unique(bins, return_counts=True)
    surv = kmf.survival_function_at_times(uniq).values.astype(float)
    return uniq, surv, counts.astype(int)


def _step_value(index: np.ndarray, values: np.ndarray, t: float) -> float:
    """Value of a right-continuous step function at t."""
    pos = int(np.searchsorted(index, t, side="right")) - 1
    if pos < 0:
        return float(values[0])
    return float(values[pos])


def km_at_times(kmf: KaplanMeierFitter, times: Iterable[float]) -> pd.DataFrame:
    """KM survival and pointwise 95 % CI (lifelines exponential Greenwood) at given times.

    A time beyond the last observed time is returned as NaN because the KM
    estimate is undefined there.
    """
    ci = kmf.confidence_interval_survival_function_
    idx = ci.index.values.astype(float)
    lo_vals = ci.iloc[:, 0].values.astype(float)
    hi_vals = ci.iloc[:, 1].values.astype(float)
    t_max = float(kmf.timeline.max())
    rows = []
    for t in times:
        t = float(t)
        if t > t_max:
            rows.append({"time": t, "survival": np.nan, "ci_lower": np.nan, "ci_upper": np.nan})
            continue
        rows.append(
            {
                "time": t,
                "survival": float(kmf.predict(t)),
                "ci_lower": _step_value(idx, lo_vals, t),
                "ci_upper": _step_value(idx, hi_vals, t),
            }
        )
    return pd.DataFrame(rows)


def km_summary(kmf: KaplanMeierFitter, T: np.ndarray, E: np.ndarray) -> Dict[str, float]:
    """Sample size, events, censoring, follow-up and median with 95 % CI."""
    T = np.asarray(T, dtype=float)
    E = np.asarray(E).astype(int)
    n = int(T.size)
    events = int(E.sum())
    median = kmf.median_survival_time_
    median = float(median) if np.isfinite(median) else float("nan")
    try:
        mci = median_survival_times(kmf.confidence_interval_)
        lo = float(mci.iloc[0, 0])
        hi = float(mci.iloc[0, 1])
    except Exception:
        lo, hi = float("nan"), float("nan")
    lo = lo if np.isfinite(lo) else float("nan")
    hi = hi if np.isfinite(hi) else float("nan")
    return {
        "n": n,
        "events": events,
        "censored": n - events,
        "event_proportion": events / n if n else float("nan"),
        "median": median,
        "median_ci_lower": lo,
        "median_ci_upper": hi,
        "max_follow_up": float(T.max()) if n else float("nan"),
        "median_follow_up_observed": float(np.median(T)) if n else float("nan"),
    }


def risk_table_times(x_max: float) -> List[float]:
    """Evenly spaced times for a number-at-risk table."""
    if x_max <= 60:
        step = 12
    elif x_max <= 240:
        step = 24
    else:
        step = 36
    return [float(t) for t in np.arange(0, x_max + 1e-9, step)]


# ---------------------------------------------------------------------------
# Group comparisons
# ---------------------------------------------------------------------------


def omnibus_logrank(df: pd.DataFrame, duration_col: str, event_col: str, group_col: str) -> Dict[str, float]:
    """Log-rank test across all groups at once (k - 1 degrees of freedom)."""
    res = multivariate_logrank_test(df[duration_col], df[group_col], df[event_col])
    return {
        "test_statistic": float(res.test_statistic),
        "p_value": float(res.p_value),
        "degrees_of_freedom": int(df[group_col].nunique() - 1),
    }


def subgroup_hazard_ratios(
    df: pd.DataFrame,
    duration_col: str,
    event_col: str,
    group_col: str,
    reference: Optional[str] = None,
) -> pd.DataFrame:
    """Univariable Cox hazard ratios for each group versus a reference group.

    Uses the existing ``fit_cox_ph`` on indicator columns. The reference is the
    largest group unless given. Returns one row per group including the
    reference (HR = 1 with no interval).
    """
    groups = df[group_col].astype(str)
    counts = groups.value_counts()
    ref = str(reference) if reference is not None else str(counts.index[0])
    levels = [g for g in counts.index.astype(str).tolist() if g != ref]
    work = pd.DataFrame({duration_col: df[duration_col].values, event_col: df[event_col].values})
    dummy_names = {}
    for i, g in enumerate(levels):
        col = f"_grp_{i}"
        dummy_names[col] = g
        work[col] = (groups.values == g).astype(int)
    rows = [
        {
            "group": ref,
            "is_reference": True,
            "hazard_ratio": 1.0,
            "ci_lower": np.nan,
            "ci_upper": np.nan,
            "p_value": np.nan,
            "n": int(counts[ref]),
            "events": int(df.loc[groups == ref, event_col].sum()),
        }
    ]
    if dummy_names:
        cph = fit_cox_ph(work, duration_col, event_col, list(dummy_names.keys()))
        s = cph.summary
        for col, g in dummy_names.items():
            rows.append(
                {
                    "group": g,
                    "is_reference": False,
                    "hazard_ratio": float(s.loc[col, "exp(coef)"]),
                    "ci_lower": float(s.loc[col, "exp(coef) lower 95%"]),
                    "ci_upper": float(s.loc[col, "exp(coef) upper 95%"]),
                    "p_value": float(s.loc[col, "p"]),
                    "n": int(counts[g]),
                    "events": int(df.loc[groups == g, event_col].sum()),
                }
            )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Model evaluation
# ---------------------------------------------------------------------------


def calibration_by_risk_group(
    cox_model,
    cox_df: pd.DataFrame,
    covariates: Sequence[str],
    horizon: float,
    n_groups: int = 10,
    duration_col: str = "duration_months",
    event_col: str = "event_observed",
) -> pd.DataFrame:
    """Predicted versus observed survival at a horizon, by groups of predicted risk.

    Predicted: mean of the Cox model's S(horizon | x) within each group.
    Observed: Kaplan-Meier S(horizon) within the same group, with 95 % CI.
    This is apparent (in-sample) calibration on the data the model was fitted on.
    """
    data = cox_df[[duration_col, event_col] + list(covariates)].dropna().reset_index(drop=True)
    pred = cox_model.predict_survival_function(data[list(covariates)], times=[float(horizon)])
    pred_s = pred.iloc[0].values.astype(float)
    data = data.assign(_pred=pred_s)
    data["_grp"] = pd.qcut(data["_pred"].rank(method="first"), q=n_groups, labels=False)
    rows = []
    for g, sub in data.groupby("_grp"):
        kmf = fit_kaplan_meier(sub[duration_col].values, sub[event_col].values)
        at = km_at_times(kmf, [horizon]).iloc[0]
        rows.append(
            {
                "group": int(g) + 1,
                "n": int(len(sub)),
                "predicted": float(sub["_pred"].mean()),
                "observed": float(at["survival"]),
                "observed_ci_lower": float(at["ci_lower"]),
                "observed_ci_upper": float(at["ci_upper"]),
            }
        )
    return pd.DataFrame(rows)


def akaike_table(aic_by_model: Dict[str, float]) -> pd.DataFrame:
    """Delta AIC and Akaike weights for models fitted to the same data."""
    df = pd.DataFrame({"model": list(aic_by_model.keys()), "aic": list(aic_by_model.values())})
    df = df.replace([np.inf, -np.inf], np.nan)
    finite = df["aic"].notna()
    df["delta_aic"] = np.nan
    df["weight"] = np.nan
    if finite.any():
        best = df.loc[finite, "aic"].min()
        df.loc[finite, "delta_aic"] = df.loc[finite, "aic"] - best
        rel = np.exp(-0.5 * df.loc[finite, "delta_aic"])
        df.loc[finite, "weight"] = rel / rel.sum()
    return df.sort_values("aic", na_position="last").reset_index(drop=True)


def covariate_contributions(cox_model, covariate_dict: Dict[str, float]) -> pd.DataFrame:
    """Each covariate's contribution to the log relative hazard versus the mean profile.

    lifelines' Cox model is parameterised around the covariate means of the
    fitting data (``_norm_mean``), so ``beta * (x - mean)`` summed over
    covariates equals the log partial hazard of the profile. A positive
    contribution means a higher hazard than the average profile.
    """
    params = cox_model.params_
    means = getattr(cox_model, "_norm_mean", None)
    rows = []
    for cov in params.index:
        beta = float(params[cov])
        x = float(covariate_dict.get(cov, 0.0))
        mean = float(means[cov]) if means is not None and cov in means.index else 0.0
        contrib = beta * (x - mean)
        rows.append(
            {
                "covariate": cov,
                "beta": beta,
                "value": x,
                "mean": mean,
                "contribution": contrib,
                "relative_hazard": float(np.exp(contrib)),
            }
        )
    out = pd.DataFrame(rows)
    out["abs"] = out["contribution"].abs()
    return out.sort_values("abs", ascending=False).drop(columns="abs").reset_index(drop=True)


# ---------------------------------------------------------------------------
# Competing risks
# ---------------------------------------------------------------------------


def cif_at(cif_df: pd.DataFrame, months: float) -> Dict[str, float]:
    """CIF and its interval at a time (linear interpolation, as the original table)."""
    out = {}
    x = np.asarray(cif_df["time"].values, dtype=float)
    order = np.argsort(x)
    x = x[order]
    for col in ("cumulative_incidence", "ci_lower", "ci_upper"):
        if col not in cif_df.columns:
            out[col] = float("nan")
            continue
        y = np.asarray(cif_df[col].values, dtype=float)[order]
        out[col] = float(np.interp(float(months), x, y, left=y[0], right=y[-1]))
    return out


def event_free_curve(cifs: Dict[str, pd.DataFrame], grid: Sequence[float]) -> pd.DataFrame:
    """Probability of remaining event free: 1 - sum of all cause-specific CIFs."""
    grid = np.asarray(list(grid), dtype=float)
    total = np.zeros_like(grid)
    for cif_df in cifs.values():
        x = np.asarray(cif_df["time"].values, dtype=float)
        y = np.asarray(cif_df["cumulative_incidence"].values, dtype=float)
        order = np.argsort(x)
        total += np.interp(grid, x[order], y[order], left=0.0, right=y[order][-1])
    return pd.DataFrame({"time": grid, "event_free": np.clip(1.0 - total, 0.0, 1.0)})
