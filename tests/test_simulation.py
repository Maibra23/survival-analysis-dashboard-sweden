"""Tests for scripts/simulate_swedish.py."""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class TestSimulatedDataFiles:
    """Tests for simulated data file integrity."""

    @pytest.fixture
    def data_dir(self):
        """Return path to simulated data directory."""
        return Path(__file__).resolve().parents[1] / "data" / "simulated"

    def test_romantic_csv_exists(self, data_dir):
        """Test that romantic.csv exists."""
        assert (data_dir / "romantic.csv").exists()

    def test_workplace_csv_exists(self, data_dir):
        """Test that workplace.csv exists."""
        assert (data_dir / "workplace.csv").exists()

    def test_friendships_csv_exists(self, data_dir):
        """Test that friendships.csv exists."""
        assert (data_dir / "friendships.csv").exists()

    def test_sensitivity_summary_exists(self, data_dir):
        """Test that sensitivity_summary.csv exists."""
        assert (data_dir / "sensitivity_summary.csv").exists()


class TestRomanticData:
    """Tests for romantic relationships data."""

    @pytest.fixture
    def romantic_df(self):
        """Load romantic relationships data."""
        path = Path(__file__).resolve().parents[1] / "data" / "simulated" / "romantic.csv"
        return pd.read_csv(path)

    def test_has_required_columns(self, romantic_df):
        """Test that required columns exist."""
        required = ["duration_months", "event_observed", "relationship_type", "event_type"]
        for col in required:
            assert col in romantic_df.columns, f"Missing column: {col}"

    def test_has_correct_relationship_types(self, romantic_df):
        """Test that only romantic relationship types are present."""
        valid_types = {"romantisk_aktenskap", "romantisk_samboskap"}
        actual_types = set(romantic_df["relationship_type"].unique())
        assert actual_types.issubset(valid_types)

    def test_record_count(self, romantic_df):
        """Test that record count is as expected."""
        assert len(romantic_df) == 10_000

    def test_duration_positive(self, romantic_df):
        """Test that durations are positive."""
        assert (romantic_df["duration_months"] >= 0).all()

    def test_event_observed_binary(self, romantic_df):
        """Test that event_observed is binary."""
        assert romantic_df["event_observed"].isin([0, 1]).all()

    def test_has_education_mismatch(self, romantic_df):
        """Test that education_mismatch column exists."""
        assert "education_mismatch" in romantic_df.columns


class TestWorkplaceData:
    """Tests for workplace relationships data."""

    @pytest.fixture
    def workplace_df(self):
        """Load workplace relationships data."""
        path = Path(__file__).resolve().parents[1] / "data" / "simulated" / "workplace.csv"
        return pd.read_csv(path)

    def test_has_required_columns(self, workplace_df):
        """Test that required columns exist."""
        required = ["duration_months", "event_observed", "relationship_type", "sector"]
        for col in required:
            assert col in workplace_df.columns, f"Missing column: {col}"

    def test_relationship_type_is_arbetsplats(self, workplace_df):
        """Test that all records are arbetsplats type."""
        assert (workplace_df["relationship_type"] == "arbetsplats").all()

    def test_record_count(self, workplace_df):
        """Test that record count is as expected."""
        assert len(workplace_df) == 10_000

    def test_sector_values(self, workplace_df):
        """Test that sector has valid values."""
        valid_sectors = {"offentlig", "privat"}
        actual_sectors = set(workplace_df["sector"].unique())
        assert actual_sectors.issubset(valid_sectors)


class TestFriendshipsData:
    """Tests for friendships data."""

    @pytest.fixture
    def friendships_df(self):
        """Load friendships data."""
        path = Path(__file__).resolve().parents[1] / "data" / "simulated" / "friendships.csv"
        return pd.read_csv(path)

    def test_has_required_columns(self, friendships_df):
        """Test that required columns exist."""
        required = ["duration_months", "event_observed", "relationship_type"]
        for col in required:
            assert col in friendships_df.columns, f"Missing column: {col}"

    def test_relationship_type_is_vanskap(self, friendships_df):
        """Test that all records are vanskap type."""
        assert (friendships_df["relationship_type"] == "vanskap").all()

    def test_record_count(self, friendships_df):
        """Test that record count is as expected."""
        assert len(friendships_df) == 10_000


class TestSensitivitySummary:
    """Tests for sensitivity analysis summary."""

    @pytest.fixture
    def sensitivity_df(self):
        """Load sensitivity summary data."""
        path = Path(__file__).resolve().parents[1] / "data" / "simulated" / "sensitivity_summary.csv"
        return pd.read_csv(path)

    def test_has_required_columns(self, sensitivity_df):
        """Test that required columns exist."""
        required = ["seed", "domain", "median_duration"]
        for col in required:
            assert col in sensitivity_df.columns, f"Missing column: {col}"

    def test_has_five_seeds(self, sensitivity_df):
        """Test that there are 5 unique seeds."""
        seeds = sensitivity_df["seed"].unique()
        assert len(seeds) == 5

    def test_has_three_domains(self, sensitivity_df):
        """Test that there are 3 domains."""
        domains = set(sensitivity_df["domain"].unique())
        expected = {"romantisk", "arbetsplats", "vanskap"}
        assert domains == expected

    def test_total_rows(self, sensitivity_df):
        """Test that total rows = 5 seeds * 3 domains = 15."""
        assert len(sensitivity_df) == 15

    def test_median_duration_positive(self, sensitivity_df):
        """Test that median durations are positive."""
        assert (sensitivity_df["median_duration"] > 0).all()
