"""The redesign shows model output unchanged.

Checks that page-level numbers equal what the original statistical functions
return for the same inputs, and that intentionally corrected values (see
docs/UX_UI_MODERNIZATION_PLAN.md section 6) come from the model.
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
warnings.filterwarnings("ignore")

from models.derived_metrics import cif_at, km_at_times, km_summary  # noqa: E402
from models.survival_models import (  # noqa: E402
    _prepare_domain_df,
    compute_hazard_ratios,
    fit_cox_ph,
    fit_kaplan_meier,
    get_domain_covariates,
    predict_conditional_survival,
)
from scripts.loader import load_all_domains  # noqa: E402


@pytest.fixture(scope="module")
def romantic():
    df = load_all_domains()
    T, E, cox_df = _prepare_domain_df(df, "romantisk")
    covs = get_domain_covariates("romantisk")
    cox = fit_cox_ph(cox_df, "duration_months", "event_observed", covs)
    return T, E, cox_df, covs, cox


def test_survival_table_values_equal_original_formulas(romantic):
    T, E, *_ = romantic
    kmf = fit_kaplan_meier(T, E)
    s = km_summary(kmf, T, E)
    at = km_at_times(kmf, [12, 60])
    assert s["median"] == pytest.approx(kmf.median_survival_time_)
    assert at.iloc[0]["survival"] == pytest.approx(kmf.predict(12))
    assert at.iloc[1]["survival"] == pytest.approx(kmf.predict(60))
    assert s["events"] == int(E.sum()) and s["n"] == len(T)


def test_min_relation_population_reference_is_model_prediction(romantic):
    _, _, cox_df, covs, cox = romantic
    means = {c: float(cox_df[c].mean()) for c in covs}
    ref = predict_conditional_survival(cox, means, already_survived_months=60, horizon_months=12)
    person = {"age_at_marriage": 32.0, "education_mismatch": 0, "has_children": 1, "same_sex_couple": 0,
              "foreign_born_either": 0, "region_storstadsomrade": 1, "marriage_order_2plus": 0}
    res = predict_conditional_survival(cox, person, already_survived_months=60, horizon_months=12)
    # The old reference line was "personal minus 0.08"; the new one is an independent model output.
    curve_p = res["survival_curve_conditional"]["probability"].values
    curve_r = ref["survival_curve_conditional"]["probability"].values
    assert not np.allclose(curve_r, np.maximum(0, curve_p - 0.08))
    assert 0 <= ref["conditional_probability"] <= 1


def test_min_relation_horizon_intervals_come_from_model_curve(romantic):
    _, _, _, _, cox = romantic
    person = {"age_at_marriage": 28.0, "education_mismatch": 1, "has_children": 0, "same_sex_couple": 0,
              "foreign_born_either": 0, "region_storstadsomrade": 0, "marriage_order_2plus": 0}
    for h in (6, 12, 36, 60, 120):
        res = predict_conditional_survival(cox, person, already_survived_months=24, horizon_months=h)
        row = res["survival_curve_conditional"].set_index("months_from_now").loc[h]
        assert res["ci_lower"] == pytest.approx(row["ci_lower"])
        assert res["ci_upper"] == pytest.approx(row["ci_upper"])
        assert res["conditional_probability"] == pytest.approx(row["probability"])


def test_hazard_ratio_table_unchanged(romantic):
    *_, cox = romantic
    hr = compute_hazard_ratios(cox)
    assert np.allclose(hr.set_index("covariate").loc[list(cox.params_.index), "log_hr"].values, cox.params_.values)


def test_cif_at_matches_original_interpolation():
    import pandas as pd

    cif = pd.DataFrame({"time": [0.0, 5.0, 10.0], "cumulative_incidence": [0.0, 0.1, 0.3],
                        "ci_lower": [0, 0.05, 0.2], "ci_upper": [0, 0.15, 0.4]})
    original = float(np.interp(7.5, cif["time"], cif["cumulative_incidence"], left=0.0, right=0.3))
    assert cif_at(cif, 7.5)["cumulative_incidence"] == pytest.approx(original)
