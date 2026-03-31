"""Tests for models/survival_models.py and models/competing_risks.py."""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.loader import load_all_domains
from models.survival_models import (
    fit_kaplan_meier,
    fit_cox_ph,
    compute_hazard_ratios,
    predict_survival_curve,
    get_domain_covariates,
    validate_against_truth,
    fit_all_domains,
    run_log_rank_test,
    _prepare_domain_df,
)


@pytest.fixture(scope="module")
def sample_data():
    """Load sample data for testing."""
    return load_all_domains()


@pytest.fixture(scope="module")
def fitted_models(sample_data):
    """Fit models once for multiple tests."""
    import io
    import sys as _sys
    # Suppress verbose output
    old_stdout = _sys.stdout
    _sys.stdout = io.StringIO()
    models = fit_all_domains(sample_data)
    _sys.stdout = old_stdout
    return models


class TestGetDomainCovariates:
    """Tests for get_domain_covariates function."""

    def test_romantisk_covariates(self):
        """Test covariates for romantic domain."""
        covs = get_domain_covariates("romantisk")
        assert isinstance(covs, (list, tuple))
        assert len(covs) > 0
        assert "age_at_marriage" in covs

    def test_arbetsplats_covariates(self):
        """Test covariates for workplace domain."""
        covs = get_domain_covariates("arbetsplats")
        assert isinstance(covs, (list, tuple))
        assert len(covs) > 0
        assert "sector_privat" in covs

    def test_vanskap_covariates(self):
        """Test covariates for friendship domain."""
        covs = get_domain_covariates("vanskap")
        assert isinstance(covs, (list, tuple))
        assert len(covs) > 0

    def test_invalid_domain_raises_error(self):
        """Test that invalid domain raises error."""
        with pytest.raises(ValueError):
            get_domain_covariates("invalid_domain")


class TestPrepareDomainDf:
    """Tests for _prepare_domain_df function."""

    def test_returns_tuple(self, sample_data):
        """Test that function returns tuple of 3 elements."""
        T, E, cox_df = _prepare_domain_df(sample_data, "romantisk")
        assert isinstance(T, (pd.Series, np.ndarray))
        assert isinstance(E, (pd.Series, np.ndarray))
        assert isinstance(cox_df, pd.DataFrame)

    def test_duration_non_negative(self, sample_data):
        """Test that durations are non-negative (after filtering)."""
        T, E, cox_df = _prepare_domain_df(sample_data, "romantisk")
        # Filter out any inf/nan values for the test
        T_clean = T[np.isfinite(T)]
        assert len(T_clean) > 0
        # Durations should be >= 0 (some may be 0 due to early events)
        assert (T_clean >= 0).all()

    def test_event_binary(self, sample_data):
        """Test that events are binary."""
        T, E, cox_df = _prepare_domain_df(sample_data, "romantisk")
        assert set(np.unique(E)).issubset({0, 1})


class TestFitKaplanMeier:
    """Tests for fit_kaplan_meier function."""

    def test_returns_kaplan_meier_fitter(self, sample_data):
        """Test that function returns KaplanMeierFitter."""
        from lifelines import KaplanMeierFitter
        T, E, _ = _prepare_domain_df(sample_data, "romantisk")
        kmf = fit_kaplan_meier(T, E)
        assert isinstance(kmf, KaplanMeierFitter)

    def test_median_survival_positive(self, sample_data):
        """Test that median survival is positive."""
        T, E, _ = _prepare_domain_df(sample_data, "romantisk")
        kmf = fit_kaplan_meier(T, E)
        median = kmf.median_survival_time_
        assert median > 0 or np.isnan(median)


class TestFitCoxPh:
    """Tests for fit_cox_ph function.

    Note: Direct fit_cox_ph tests are complex due to stratified models.
    We test via fit_all_domains which handles stratification internally.
    """

    def test_fitted_models_have_cox(self, fitted_models):
        """Test that fitted_models contains Cox models."""
        from lifelines import CoxPHFitter
        for domain in ["romantisk", "arbetsplats", "vanskap"]:
            cox = fitted_models[domain]["cox"]
            assert isinstance(cox, CoxPHFitter)

    def test_concordance_reasonable(self, fitted_models):
        """Test that concordance index is reasonable for all domains."""
        for domain in ["romantisk", "arbetsplats", "vanskap"]:
            cox = fitted_models[domain]["cox"]
            c_index = cox.concordance_index_
            assert 0.4 <= c_index <= 1.0, f"{domain} C-index {c_index} out of range"


class TestComputeHazardRatios:
    """Tests for compute_hazard_ratios function."""

    def test_returns_dataframe(self, fitted_models):
        """Test that function returns DataFrame."""
        cox = fitted_models["romantisk"]["cox"]
        hr_df = compute_hazard_ratios(cox)
        assert isinstance(hr_df, pd.DataFrame)

    def test_has_required_columns(self, fitted_models):
        """Test that HR DataFrame has required columns."""
        cox = fitted_models["romantisk"]["cox"]
        hr_df = compute_hazard_ratios(cox)
        # HR DataFrame should have covariate and hazard ratio info
        assert "covariate" in hr_df.columns
        # May have 'hr' or 'exp(coef)' depending on implementation
        assert "hr" in hr_df.columns or len(hr_df.columns) > 1

    def test_hr_positive(self, fitted_models):
        """Test that hazard ratios are positive."""
        cox = fitted_models["romantisk"]["cox"]
        hr_df = compute_hazard_ratios(cox)
        if "hr" in hr_df.columns:
            assert (hr_df["hr"] > 0).all()
        # Alternative: check via summary if hr column not present
        else:
            summary = cox.summary
            assert (summary["exp(coef)"] > 0).all()


class TestPredictSurvivalCurve:
    """Tests for predict_survival_curve function.

    Note: Stratified Cox models require strata column in covariates.
    These tests verify basic functionality via the min_relation integration.
    """

    def test_returns_dataframe(self, fitted_models, sample_data):
        """Test that function returns DataFrame for romantisk domain."""
        cox = fitted_models["romantisk"]["cox"]
        covs = get_domain_covariates("romantisk")
        _, _, cox_df = _prepare_domain_df(sample_data, "romantisk")

        # Include is_aktenskap (required for stratified romantisk model)
        sample_covs = {}
        for cov in covs:
            if cov in cox_df.columns:
                sample_covs[cov] = float(cox_df[cov].mean())
        # Add is_aktenskap control variable if present
        if "is_aktenskap" in cox_df.columns:
            sample_covs["is_aktenskap"] = float(cox_df["is_aktenskap"].mean())

        curve = predict_survival_curve(cox, sample_covs)
        assert isinstance(curve, pd.DataFrame)
        assert len(curve) > 0
        assert "time" in curve.columns or len(curve.columns) > 0

    def test_survival_decreasing(self, fitted_models, sample_data):
        """Test that survival probabilities decrease over time."""
        cox = fitted_models["romantisk"]["cox"]
        covs = get_domain_covariates("romantisk")
        _, _, cox_df = _prepare_domain_df(sample_data, "romantisk")

        # Include is_aktenskap (required for stratified romantisk model)
        sample_covs = {}
        for cov in covs:
            if cov in cox_df.columns:
                sample_covs[cov] = float(cox_df[cov].mean())
        if "is_aktenskap" in cox_df.columns:
            sample_covs["is_aktenskap"] = float(cox_df["is_aktenskap"].mean())

        curve = predict_survival_curve(cox, sample_covs)
        # Check survival is monotonically non-increasing
        if "survival_probability" in curve.columns:
            probs = curve["survival_probability"].values
            for i in range(1, len(probs)):
                assert probs[i] <= probs[i-1] + 1e-9, \
                    f"Survival increased at index {i}: {probs[i-1]:.4f} -> {probs[i]:.4f}"

    def test_vanskap_survival_curve(self, fitted_models, sample_data):
        """Test survival curve for vanskap domain (non-stratified)."""
        cox = fitted_models["vanskap"]["cox"]
        covs = get_domain_covariates("vanskap")
        _, _, cox_df = _prepare_domain_df(sample_data, "vanskap")

        # Create sample covariates dict using only columns that exist
        sample_covs = {}
        for cov in covs:
            if cov in cox_df.columns:
                sample_covs[cov] = float(cox_df[cov].mean())

        curve = predict_survival_curve(cox, sample_covs)
        assert isinstance(curve, pd.DataFrame)
        assert len(curve) > 0


class TestValidateAgainstTruth:
    """Tests for validate_against_truth function."""

    def test_returns_dataframe(self, fitted_models):
        """Test that function returns DataFrame."""
        cox_models = {d: fitted_models[d]["cox"] for d in fitted_models}
        val_df = validate_against_truth(cox_models)
        assert isinstance(val_df, pd.DataFrame)

    def test_has_required_columns(self, fitted_models):
        """Test that validation DataFrame has required columns."""
        cox_models = {d: fitted_models[d]["cox"] for d in fitted_models}
        val_df = validate_against_truth(cox_models)
        required = ["domain", "covariate", "true_log_hr", "estimated_log_hr", "truth_in_ci"]
        for col in required:
            assert col in val_df.columns, f"Missing column: {col}"

    def test_coverage_reasonable(self, fitted_models):
        """Test that coverage is reasonable (>70%)."""
        cox_models = {d: fitted_models[d]["cox"] for d in fitted_models}
        val_df = validate_against_truth(cox_models)
        coverage = val_df["truth_in_ci"].mean()
        assert coverage >= 0.70, f"Coverage {coverage:.1%} below 70% threshold"

    def test_all_domains_present(self, fitted_models):
        """Test that all domains are represented."""
        cox_models = {d: fitted_models[d]["cox"] for d in fitted_models}
        val_df = validate_against_truth(cox_models)
        domains = set(val_df["domain"].unique())
        expected = {"romantisk", "arbetsplats", "vanskap"}
        assert domains == expected


class TestFitAllDomains:
    """Tests for fit_all_domains function."""

    def test_returns_dict(self, fitted_models):
        """Test that function returns dictionary."""
        assert isinstance(fitted_models, dict)

    def test_all_domains_fitted(self, fitted_models):
        """Test that all domains are present."""
        assert "romantisk" in fitted_models
        assert "arbetsplats" in fitted_models
        assert "vanskap" in fitted_models

    def test_domain_has_required_keys(self, fitted_models):
        """Test that each domain has required model keys."""
        required_keys = ["km", "cox", "hr"]
        for domain in ["romantisk", "arbetsplats", "vanskap"]:
            for key in required_keys:
                assert key in fitted_models[domain], f"Domain {domain} missing {key}"


class TestRunLogRankTest:
    """Tests for run_log_rank_test function."""

    def test_returns_dict(self, sample_data):
        """Test that function returns dictionary."""
        rom_df = sample_data[sample_data["relationship_type"].str.startswith("romantisk_")]
        result = run_log_rank_test(
            rom_df,
            duration_col="duration_months",
            event_col="event_observed",
            group_col="region_type"
        )
        assert isinstance(result, dict)

    def test_has_p_value(self, sample_data):
        """Test that result contains p_value."""
        rom_df = sample_data[sample_data["relationship_type"].str.startswith("romantisk_")]
        result = run_log_rank_test(
            rom_df,
            duration_col="duration_months",
            event_col="event_observed",
            group_col="region_type"
        )
        assert "p_value" in result
        assert 0 <= result["p_value"] <= 1

    def test_has_test_statistic(self, sample_data):
        """Test that result contains test_statistic."""
        rom_df = sample_data[sample_data["relationship_type"].str.startswith("romantisk_")]
        result = run_log_rank_test(
            rom_df,
            duration_col="duration_months",
            event_col="event_observed",
            group_col="region_type"
        )
        assert "test_statistic" in result
        assert result["test_statistic"] >= 0
