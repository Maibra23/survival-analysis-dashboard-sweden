"""SCB Statistikdatabasen API client.

Fetches real Swedish aggregate statistics from the pxweb REST API
at https://api.scb.se/OV0104/v1/doris/ for calibrating the
simulation engine and overlaying on dashboard visualizations.

Tables:
    - Marriage/divorce counts (BE/BE0101/BE0101L/ManadGiftSkilsm)
    - Marriage duration at divorce (BE/BE0101/BE0101L/AktenskapVaraktighet)
    - Divorce by age group (BE/BE0101/BE0101L/CivilstandTypPar)
    - Education distribution (UF/UF0506/UF0506B/Utbildning)
"""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import requests

# Base URL for SCB pxweb API
BASE_URL = "https://api.scb.se/OV0104/v1/doris/sv/ssd"

# Cache settings
CACHE_DIR = Path(__file__).parent.parent / "data" / "raw"
CACHE_MAX_AGE_HOURS = 24

# Retry settings
MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 2


def _get_cache_path(filename: str) -> Path:
    """Return the cache file path for a given filename."""
    return CACHE_DIR / filename


def _is_cache_valid(filepath: Path) -> bool:
    """Check if cache file exists and is less than 24 hours old."""
    if not filepath.exists():
        return False

    mtime = datetime.fromtimestamp(filepath.stat().st_mtime)
    age_hours = (datetime.now() - mtime).total_seconds() / 3600
    return age_hours < CACHE_MAX_AGE_HOURS


def _load_from_cache(filepath: Path) -> pd.DataFrame:
    """Load DataFrame from cached CSV file."""
    return pd.read_csv(filepath)


def _save_to_cache(df: pd.DataFrame, filepath: Path) -> None:
    """Save DataFrame to CSV cache file."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(filepath, index=False)


def _make_request(url: str, query: dict[str, Any]) -> dict[str, Any]:
    """
    Make a POST request to SCB API with retry logic.

    Args:
        url: Full API endpoint URL
        query: JSON query body for pxweb API

    Returns:
        JSON response as dictionary

    Raises:
        requests.RequestException: If all retries fail
    """
    last_exception = None

    for attempt in range(MAX_RETRIES):
        try:
            response = requests.post(
                url,
                json=query,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            last_exception = e
            if attempt < MAX_RETRIES - 1:
                print(f"Request failed (attempt {attempt + 1}/{MAX_RETRIES}): {e}")
                time.sleep(RETRY_DELAY_SECONDS)

    raise last_exception  # type: ignore[misc]


def _parse_scb_response_to_dataframe(data: dict[str, Any]) -> pd.DataFrame:
    """
    Parse SCB pxweb API response into a pandas DataFrame.

    The pxweb API returns data with:
    - columns: list of column definitions with code, text, type
    - data: list of rows with key (dimension values) and values (content values)

    Args:
        data: JSON response from SCB API

    Returns:
        DataFrame with dimension columns and value columns
    """
    columns = data.get("columns", [])
    rows_data = data.get("data", [])

    if not columns or not rows_data:
        return pd.DataFrame()

    # Separate dimension columns (type 'd' or 't') from content columns (type 'c')
    dim_cols = [c for c in columns if c.get("type") in ("d", "t")]
    content_cols = [c for c in columns if c.get("type") == "c"]

    # Build column names
    all_col_names = [c["text"] for c in dim_cols] + [c["text"] for c in content_cols]

    # Parse rows
    rows: list[list[Any]] = []
    for row_data in rows_data:
        key_values = row_data.get("key", [])
        content_values = row_data.get("values", [])
        rows.append(key_values + content_values)

    return pd.DataFrame(rows, columns=all_col_names)


def fetch_marriage_divorce_counts() -> pd.DataFrame:
    """
    Fetch marriage and divorce counts by month and region from SCB.

    SCB Table: BE/BE0101/BE0101L/ManadGiftSkilsm

    Content: Monthly counts of marriages (gifta) and divorces (skilsmassa)
    for the whole country (Riket) from 2000-2024.

    Simulation calibration use: These counts establish baseline rates for
    the piecewise exponential hazard model in simulate_romantic(). The
    monthly granularity allows seasonal adjustment.

    Returns:
        DataFrame with columns for region, month, content type, year, and count
    """
    cache_path = _get_cache_path("scb_marriage_divorce_monthly.csv")

    if _is_cache_valid(cache_path):
        print("Loading marriage/divorce counts from cache...")
        return _load_from_cache(cache_path)

    url = f"{BASE_URL}/BE/BE0101/BE0101L/ManadGiftSkilsm"

    # Query for marriage and divorce counts, whole country, last 5 years
    query = {
        "query": [
            {
                "code": "Region",
                "selection": {
                    "filter": "item",
                    "values": ["00"]  # Whole country (Riket)
                }
            },
            {
                "code": "Manad",
                "selection": {
                    "filter": "item",
                    "values": ["01", "02", "03", "04", "05", "06",
                               "07", "08", "09", "10", "11", "12"]
                }
            },
            {
                "code": "ContentsCode",
                "selection": {
                    "filter": "item",
                    "values": ["0000052L", "0000052M"]  # Marriages, Divorces
                }
            },
            {
                "code": "Tid",
                "selection": {
                    "filter": "item",
                    "values": ["2019", "2020", "2021", "2022", "2023", "2024"]
                }
            }
        ],
        "response": {
            "format": "json"
        }
    }

    try:
        data = _make_request(url, query)
        df = _parse_scb_response_to_dataframe(data)
        _save_to_cache(df, cache_path)
        print(f"Saved marriage/divorce counts to {cache_path}")
        return df
    except requests.RequestException as e:
        if cache_path.exists():
            print(f"WARNING: API request failed ({e}), loading from stale cache")
            return _load_from_cache(cache_path)
        raise RuntimeError(
            f"Failed to fetch marriage/divorce counts from SCB API "
            f"and no cache exists: {e}"
        ) from e


def fetch_marriage_duration() -> pd.DataFrame:
    """
    Fetch average marriage duration at divorce by region from SCB.

    SCB Table: BE/BE0101/BE0101L/AktenskapVaraktighet

    Content: Average duration (in years) of marriages at the time of
    divorce or death, for the whole country, 1998-2024.

    Simulation calibration use: Provides the scale parameter for the
    Weibull model and validates the piecewise exponential breakpoints.
    A Swedish marriage that ends in divorce lasts approximately 11-12
    years on average, which should be reflected in simulated data.

    Returns:
        DataFrame with columns for region, reason, year, and average duration
    """
    cache_path = _get_cache_path("scb_marriage_duration.csv")

    if _is_cache_valid(cache_path):
        print("Loading marriage duration from cache...")
        return _load_from_cache(cache_path)

    url = f"{BASE_URL}/BE/BE0101/BE0101L/AktenskapVaraktighet"

    # First get table metadata to find the variable codes
    try:
        meta_response = requests.get(url, timeout=30)
        meta_response.raise_for_status()
        metadata = meta_response.json()

        # Find variable codes
        variables = metadata.get("variables", [])
        var_codes = {v["code"]: v for v in variables}

        # Build query
        query_parts = []

        if "Region" in var_codes:
            query_parts.append({
                "code": "Region",
                "selection": {
                    "filter": "item",
                    "values": ["00"]  # Whole country
                }
            })

        # Get time values for last 10 years
        if "Tid" in var_codes:
            time_values = var_codes["Tid"]["values"][-10:]  # Last 10 years
            query_parts.append({
                "code": "Tid",
                "selection": {
                    "filter": "item",
                    "values": time_values
                }
            })

        query = {
            "query": query_parts,
            "response": {"format": "json"}
        }

        data = _make_request(url, query)
        df = _parse_scb_response_to_dataframe(data)
        _save_to_cache(df, cache_path)
        print(f"Saved marriage duration to {cache_path}")
        return df

    except requests.RequestException as e:
        if cache_path.exists():
            print(f"WARNING: API request failed ({e}), loading from stale cache")
            return _load_from_cache(cache_path)
        raise RuntimeError(
            f"Failed to fetch marriage duration from SCB API "
            f"and no cache exists: {e}"
        ) from e


def fetch_divorce_by_age() -> pd.DataFrame:
    """
    Fetch divorce counts by age group and sex from SCB.

    SCB Table: BE/BE0101/BE0101L/CivilstandTypPar

    Content: Number of newly divorced persons per year, broken down by
    age group (5-year intervals) and sex, allowing analysis of divorce
    risk by life stage.

    Simulation calibration use: Calibrates the age_at_marriage covariate
    effect in the hazard model. Younger marriages have higher divorce
    rates, which should be reflected in the simulated hazard ratios.

    Returns:
        DataFrame with columns for region, civil status, age group, sex, year, and count
    """
    cache_path = _get_cache_path("scb_divorce_by_age.csv")

    if _is_cache_valid(cache_path):
        print("Loading divorce by age from cache...")
        return _load_from_cache(cache_path)

    url = f"{BASE_URL}/BE/BE0101/BE0101L/CivilstandTypPar"

    # Query for divorced individuals by age and sex
    query = {
        "query": [
            {
                "code": "Region",
                "selection": {
                    "filter": "item",
                    "values": ["00"]  # Whole country
                }
            },
            {
                "code": "Civilstand",
                "selection": {
                    "filter": "item",
                    "values": ["SK"]  # Divorced
                }
            },
            {
                "code": "TypPar",
                "selection": {
                    "filter": "item",
                    "values": ["TKP"]  # Opposite-sex couples (most common)
                }
            },
            {
                "code": "Alder",
                "selection": {
                    "filter": "item",
                    "values": ["-19", "20-24", "25-29", "30-34", "35-39",
                               "40-44", "45-49", "50-54", "55-59", "60-64"]
                }
            },
            {
                "code": "Kon",
                "selection": {
                    "filter": "item",
                    "values": ["1", "2"]  # Men, Women
                }
            },
            {
                "code": "Tid",
                "selection": {
                    "filter": "item",
                    "values": ["2019", "2020", "2021", "2022", "2023", "2024"]
                }
            }
        ],
        "response": {
            "format": "json"
        }
    }

    try:
        data = _make_request(url, query)
        df = _parse_scb_response_to_dataframe(data)
        _save_to_cache(df, cache_path)
        print(f"Saved divorce by age to {cache_path}")
        return df
    except requests.RequestException as e:
        if cache_path.exists():
            print(f"WARNING: API request failed ({e}), loading from stale cache")
            return _load_from_cache(cache_path)
        raise RuntimeError(
            f"Failed to fetch divorce by age from SCB API "
            f"and no cache exists: {e}"
        ) from e


def fetch_education_distribution() -> pd.DataFrame:
    """
    Fetch population education level distribution from SCB.

    SCB Table: UF/UF0506/UF0506B/Utbildning

    Content: Distribution of Swedish population ages 16-74 by highest
    completed education level (SUN2000 classification):
    - 1: Pre-upper secondary < 9 years (maps to grundskola)
    - 2: Pre-upper secondary 9-10 years (maps to grundskola)
    - 3: Upper secondary <= 2 years (maps to gymnasium)
    - 4: Upper secondary 3 years (maps to gymnasium)
    - 5: Post-secondary < 3 years (maps to hogskola_kort)
    - 6: Post-secondary >= 3 years (maps to hogskola_lang)

    Simulation calibration use: Sets the marginal distribution for
    education_level covariate generation. The simulation uses:
    grundskola=12%, gymnasium=42%, hogskola_kort=22%, hogskola_lang=24%
    which should approximate real SCB statistics.

    Returns:
        DataFrame with columns for region, age, education level, sex, year, and count
    """
    cache_path = _get_cache_path("scb_education_levels.csv")

    if _is_cache_valid(cache_path):
        print("Loading education distribution from cache...")
        return _load_from_cache(cache_path)

    url = f"{BASE_URL}/UF/UF0506/UF0506B/Utbildning"

    # Query for education levels, whole country, aggregated ages, recent year
    query = {
        "query": [
            {
                "code": "Region",
                "selection": {
                    "filter": "item",
                    "values": ["00"]  # Whole country
                }
            },
            {
                "code": "Alder",
                "selection": {
                    "filter": "item",
                    "values": ["25", "30", "35", "40", "45", "50"]  # Working-age adults
                }
            },
            {
                "code": "UtbildningsNiva",
                "selection": {
                    "filter": "item",
                    "values": ["1", "2", "3", "4", "5", "6"]  # All education levels
                }
            },
            {
                "code": "Kon",
                "selection": {
                    "filter": "item",
                    "values": ["1", "2"]  # Men, Women
                }
            },
            {
                "code": "Tid",
                "selection": {
                    "filter": "item",
                    "values": ["2023", "2024"]  # Recent years
                }
            }
        ],
        "response": {
            "format": "json"
        }
    }

    try:
        data = _make_request(url, query)
        df = _parse_scb_response_to_dataframe(data)
        _save_to_cache(df, cache_path)
        print(f"Saved education distribution to {cache_path}")
        return df
    except requests.RequestException as e:
        if cache_path.exists():
            print(f"WARNING: API request failed ({e}), loading from stale cache")
            return _load_from_cache(cache_path)
        raise RuntimeError(
            f"Failed to fetch education distribution from SCB API "
            f"and no cache exists: {e}"
        ) from e


def fetch_all() -> dict[str, pd.DataFrame]:
    """
    Fetch all SCB datasets and return as a dictionary.

    Calls all four data pull functions and returns the results
    in a dictionary keyed by descriptive names.

    Returns:
        Dictionary with keys:
        - 'marriage_divorce': Monthly marriage/divorce counts
        - 'marriage_duration': Average marriage duration at divorce
        - 'divorce_by_age': Divorces by age group and sex
        - 'education': Education level distribution
    """
    results: dict[str, pd.DataFrame] = {}

    print("=" * 60)
    print("Fetching SCB data...")
    print("=" * 60)

    print("\n[1/4] Marriage/divorce counts...")
    results["marriage_divorce"] = fetch_marriage_divorce_counts()

    print("\n[2/4] Marriage duration...")
    results["marriage_duration"] = fetch_marriage_duration()

    print("\n[3/4] Divorce by age...")
    results["divorce_by_age"] = fetch_divorce_by_age()

    print("\n[4/4] Education distribution...")
    results["education"] = fetch_education_distribution()

    print("\n" + "=" * 60)
    print("All SCB data fetched successfully!")
    print("=" * 60)

    return results


def _print_summary(name: str, df: pd.DataFrame) -> None:
    """Print summary statistics for a DataFrame."""
    print(f"\n{'='*60}")
    print(f"Table: {name}")
    print(f"{'='*60}")
    print(f"Rows: {len(df)}")
    print(f"Columns: {', '.join(df.columns)}")

    # Try to find date-related columns for date range
    date_cols = [c for c in df.columns if c.lower() in ("tid", "time", "year", "month", "date")]
    if date_cols:
        col = date_cols[0]
        values = df[col].dropna().unique()
        if len(values) > 0:
            print(f"Date range ({col}): {min(values)} to {max(values)}")

    # Show first few rows
    print("\nFirst 3 rows:")
    print(df.head(3).to_string())


if __name__ == "__main__":
    print("SCB Statistikdatabasen API Client")
    print("Fetching Swedish aggregate statistics for simulation calibration")
    print()

    try:
        data = fetch_all()

        for name, df in data.items():
            _print_summary(name, df)

        print("\n" + "=" * 60)
        print("Summary complete. CSV files saved to data/raw/")
        print("=" * 60)

    except Exception as e:
        print(f"\nERROR: {e}")
        print("\nFallback: Check if cached CSV files exist in data/raw/")

        cache_dir = Path(__file__).parent.parent / "data" / "raw"
        csv_files = list(cache_dir.glob("scb_*.csv"))

        if csv_files:
            print(f"Found {len(csv_files)} cached files:")
            for f in csv_files:
                print(f"  - {f.name}")
        else:
            print("No cached files found.")
