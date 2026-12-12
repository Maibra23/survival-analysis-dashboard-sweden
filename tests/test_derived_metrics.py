"""Derived display summaries agree with lifelines and existing model functions."""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from lifelines.statistics import logrank_test

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from models import derived_metrics as dm  # noqa: E402
from models.survival_models import fit_cox_ph, fit_kaplan_meier  # noqa: E402

warnings.filterwarnings("ignore")


@pytest.fixture(scope="module")
def toy():
    rng = np.random.default_rng(7)
    n = 800
    x = rng.integers(0, 2, n)
    age = rng.normal(30, 5, n)
    t = rng.exponential(60 / np.exp(0.5 * x + 0.02 * (age - 30)))
    c = rng.uniform(0, 120, n)
    T = np.minimum(t, c)
    E = (t <= c).astype(int)
    df = pd.DataFrame({"duration_months": T, "event_observed": E, "x": x, "age": age,
                       "grp": np.where(x == 1, "b", "a")})
    return df


def test_number_at_risk_counts(toy):
    T = toy["duration_months"].values
    out = dm.number_at_risk(T, [0, 10, 1e9])
    assert out[0] == len(T)
    assert out[1] == int((T >= 10).sum())
    assert out[2] == 0


def test_km_at_times_matches_predict(toy):
    kmf = fit_kaplan_meier(toy["duration_months"], toy["event_observed"])
    res = dm.km_at_times(kmf, [12, 60])
    assert np.allclose(res["survival"], [kmf.predict(12), kmf.predict(60)])
    assert (res["ci_lower"] <= res["survival"]).all() and (res["survival"] <= res["ci_upper"]).all()
    beyond = dm.km_at_times(kmf, [1e6]).iloc[0]
    assert np.isnan(beyond["survival"])


def test_km_summary_median_matches_lifelines(toy):
    kmf = fit_kaplan_meier(toy["duration_months"], toy["event_observed"])
    s = dm.km_summary(kmf, toy["duration_months"], toy["event_observed"])
    assert s["median"] == pytest.approx(kmf.median_survival_time_)
    assert s["events"] + s["censored"] == s["n"] == len(toy)
    assert s["median_ci_lower"] <= s["median"] <= s["median_ci_upper"]


def test_censoring_marks_lie_on_curve(toy):
    kmf = fit_kaplan_meier(toy["duration_months"], toy["event_observed"])
    t, s, n = dm.censoring_marks(kmf, toy["duration_months"], toy["event_observed"], resolution=1.0)
    assert n.sum() == int((toy["event_observed"] == 0).sum())
    assert np.allclose(s, kmf.survival_function_at_times(t).values)


def test_omnibus_logrank_equals_two_group_logrank(toy):
    a = toy[toy["grp"] == "a"]
    b = toy[toy["grp"] == "b"]
    ref = logrank_test(a["duration_months"], b["duration_months"], a["event_observed"], b["event_observed"])
    om = dm.omnibus_logrank(toy, "duration_months", "event_observed", "grp")
    assert om["p_value"] == pytest.approx(ref.p_value, rel=1e-6)
    assert om["degrees_of_freedom"] == 1


def test_subgroup_hazard_ratios_reference_and_estimate(toy):
    hr = dm.subgroup_hazard_ratios(toy, "duration_months", "event_observed", "grp", reference="a")
    ref = hr[hr["is_reference"]].iloc[0]
    assert ref["group"] == "a" and ref["hazard_ratio"] == 1.0
    est = hr[~hr["is_reference"]].iloc[0]
    direct = fit_cox_ph(toy.assign(x=toy["x"]), "duration_months", "event_observed", ["x"])
    assert est["hazard_ratio"] == pytest.approx(float(np.exp(direct.params_["x"])), rel=1e-6)
    assert hr["n"].sum() == len(toy)


def test_covariate_contributions_sum_to_log_partial_hazard(toy):
    cph = fit_cox_ph(toy, "duration_months", "event_observed", ["x", "age"])
    profile = {"x": 1.0, "age": 40.0}
    c = dm.covariate_contributions(cph, profile)
    lph = float(np.log(cph.predict_partial_hazard(pd.DataFrame([profile])).iloc[0]))
    assert c["contribution"].sum() == pytest.approx(lph, rel=1e-6, abs=1e-9)


def test_akaike_weights():
    t = dm.akaike_table({"A": 100.0, "B": 102.0, "C": np.nan})
    assert t.iloc[0]["model"] == "A" and t.iloc[0]["delta_aic"] == 0
    assert t["weight"].sum() == pytest.approx(1.0)
    assert np.isnan(t[t["model"] == "C"]["weight"].iloc[0])


def test_event_free_plus_cifs_is_one():
    cifs = {
        "a": pd.DataFrame({"time": [0, 10, 20], "cumulative_incidence": [0, 0.1, 0.2], "ci_lower": [0, 0.05, 0.1], "ci_upper": [0, 0.15, 0.3]}),
        "b": pd.DataFrame({"time": [0, 15], "cumulative_incidence": [0, 0.3], "ci_lower": [0, 0.2], "ci_upper": [0, 0.4]}),
    }
    ef = dm.event_free_curve(cifs, [20])
    total = dm.cif_at(cifs["a"], 20)["cumulative_incidence"] + dm.cif_at(cifs["b"], 20)["cumulative_incidence"]
    assert ef["event_free"].iloc[0] + total == pytest.approx(1.0)


def test_calibration_groups(toy):
    cph = fit_cox_ph(toy, "duration_months", "event_observed", ["x", "age"])
    cal = dm.calibration_by_risk_group(cph, toy, ["x", "age"], 24, n_groups=5)
    assert len(cal) == 5 and cal["n"].sum() == len(toy)
    assert cal["predicted"].between(0, 1).all()


def test_risk_table_times():
    assert dm.risk_table_times(240)[-1] == 240
    assert dm.risk_table_times(360)[1] == 36
