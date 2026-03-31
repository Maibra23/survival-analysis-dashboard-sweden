"""Tests for scripts/loader.py."""

import pytest
import pandas as pd
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.loader import (
    load_dataset,
    load_all_domains,
    load_scb_aggregates,
    VALID_SOURCES,
    VALID_DOMAINS,
    EXPECTED_RELATIONSHIP_TYPES,
)


class TestLoadDataset:
    """Tests for load_dataset function."""

    def test_invalid_source_raises_error(self):
        """Test that invalid source parameter raises ValueError."""
        with pytest.raises(ValueError, match="Invalid source"):
            load_dataset("invalid_source", "romantisk")

    def test_invalid_relationship_type_raises_error(self):
        """Test that invalid relationship_type raises ValueError."""
        with pytest.raises(ValueError, match="Invalid relationship_type"):
            load_dataset("simulated", "invalid_domain")

    def test_load_romantisk_domain(self):
        """Test loading romantic relationships domain."""
        df = load_dataset("simulated", "romantisk")
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0
        assert "duration_months" in df.columns
        assert "event_observed" in df.columns

    def test_load_arbetsplats_domain(self):
        """Test loading workplace relationships domain."""
        df = load_dataset("simulated", "arbetsplats")
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0
        assert "duration_months" in df.columns

    def test_load_vanskap_domain(self):
        """Test loading friendship domain."""
        df = load_dataset("simulated", "vanskap")
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0
        assert "duration_months" in df.columns

    def test_load_all_domains_concatenates(self):
        """Test loading all domains returns concatenated data."""
        df = load_dataset("simulated", "all")
        assert isinstance(df, pd.DataFrame)
        # Should have records from all domains
        assert len(df) >= 10000  # At least 5000+5000+3000 minus any filtering


class TestLoadAllDomains:
    """Tests for load_all_domains function."""

    def test_returns_dataframe(self):
        """Test that function returns a DataFrame."""
        df = load_all_domains()
        assert isinstance(df, pd.DataFrame)

    def test_contains_expected_relationship_types(self):
        """Test that all expected relationship types are present."""
        df = load_all_domains()
        actual_types = set(df["relationship_type"].unique())
        assert actual_types == EXPECTED_RELATIONSHIP_TYPES

    def test_has_required_columns(self):
        """Test that required columns are present."""
        df = load_all_domains()
        required = ["duration_months", "event_observed", "relationship_type"]
        for col in required:
            assert col in df.columns, f"Missing column: {col}"

    def test_duration_months_positive(self):
        """Test that duration_months values are non-negative."""
        df = load_all_domains()
        assert (df["duration_months"] >= 0).all()

    def test_event_observed_binary(self):
        """Test that event_observed is binary (0 or 1)."""
        df = load_all_domains()
        assert df["event_observed"].isin([0, 1]).all()


class TestLoadScbAggregates:
    """Tests for load_scb_aggregates function."""

    def test_returns_dict(self):
        """Test that function returns a dictionary."""
        result = load_scb_aggregates()
        assert isinstance(result, dict)

    def test_contains_scb_files(self):
        """Test that SCB files are loaded."""
        result = load_scb_aggregates()
        # Should have at least some SCB files
        assert len(result) >= 1

    def test_values_are_dataframes(self):
        """Test that all values in dict are DataFrames."""
        result = load_scb_aggregates()
        for key, df in result.items():
            assert isinstance(df, pd.DataFrame), f"{key} is not a DataFrame"

    def test_expected_scb_files_present(self):
        """Test that expected SCB aggregate files are loaded."""
        result = load_scb_aggregates()
        expected_files = [
            "scb_divorce_by_age",
            "scb_education_levels",
            "scb_marriage_divorce_monthly",
            "scb_marriage_duration",
        ]
        for name in expected_files:
            assert name in result, f"Missing SCB file: {name}"


class TestConstants:
    """Tests for module constants."""

    def test_valid_sources(self):
        """Test VALID_SOURCES tuple."""
        assert "simulated" in VALID_SOURCES
        assert "scb_aggregate" in VALID_SOURCES

    def test_valid_domains(self):
        """Test VALID_DOMAINS tuple."""
        assert "romantisk" in VALID_DOMAINS
        assert "arbetsplats" in VALID_DOMAINS
        assert "vanskap" in VALID_DOMAINS
        assert "all" in VALID_DOMAINS

    def test_expected_relationship_types(self):
        """Test EXPECTED_RELATIONSHIP_TYPES set."""
        assert "romantisk_aktenskap" in EXPECTED_RELATIONSHIP_TYPES
        assert "romantisk_samboskap" in EXPECTED_RELATIONSHIP_TYPES
        assert "arbetsplats" in EXPECTED_RELATIONSHIP_TYPES
        assert "vanskap" in EXPECTED_RELATIONSHIP_TYPES
