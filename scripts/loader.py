"""Dataset loader for survival analysis data.

Loads simulated and SCB aggregate datasets, validates against
config/schema.yaml, and provides unified access across all three
domains: romantisk, arbetsplats, vanskap.
"""

from pathlib import Path
from typing import Dict, Optional

import pandas as pd
import yaml

# Project root directory (parent of scripts/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Data directories
DATA_DIR = PROJECT_ROOT / "data"
SIMULATED_DIR = DATA_DIR / "simulated"
RAW_DIR = DATA_DIR / "raw"
CONFIG_DIR = PROJECT_ROOT / "config"
SCHEMA_PATH = CONFIG_DIR / "schema.yaml"

# Valid sources and domains
VALID_SOURCES = ("simulated", "scb_aggregate")
VALID_DOMAINS = ("romantisk", "arbetsplats", "vanskap", "all")

# Domain to filename mapping
DOMAIN_FILE_MAP = {
    "romantisk": "romantic.csv",
    "arbetsplats": "workplace.csv",
    "vanskap": "friendships.csv",
}

# Expected relationship_type values
EXPECTED_RELATIONSHIP_TYPES = {
    "romantisk_aktenskap",
    "romantisk_samboskap",
    "arbetsplats",
    "vanskap",
}


def _load_schema() -> dict:
    """Load and return the schema from config/schema.yaml."""
    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(
            f"Schema file not found at {SCHEMA_PATH}. "
            "Ensure config/schema.yaml exists."
        )
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _validate_common_fields(df: pd.DataFrame, schema: dict) -> None:
    """Validate that common_fields from schema are present in DataFrame.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame to validate.
    schema : dict
        Loaded schema dictionary.

    Raises
    ------
    ValueError
        If required common fields are missing from DataFrame.
    """
    common_fields = schema.get("common_fields", {})
    required_cols = set(common_fields.keys())
    actual_cols = set(df.columns)
    missing = required_cols - actual_cols
    if missing:
        raise ValueError(
            f"DataFrame missing required common fields: {sorted(missing)}. "
            f"Found columns: {sorted(actual_cols)}"
        )


def load_dataset(source: str, relationship_type: str) -> pd.DataFrame:
    """Load a survival analysis dataset.

    Parameters
    ----------
    source : str
        Data source. Must be one of: "simulated", "scb_aggregate".
    relationship_type : str
        Domain to load. Must be one of: "romantisk", "arbetsplats", "vanskap", "all".
        - "romantisk": loads romantic.csv (contains both aktenskap and samboskap)
        - "arbetsplats": loads workplace.csv
        - "vanskap": loads friendships.csv
        - "all": loads all 3 and concatenates

    Returns
    -------
    pd.DataFrame
        Loaded and validated DataFrame.

    Raises
    ------
    ValueError
        If source or relationship_type is invalid, or if data files are missing.
    """
    # Validate source
    if source not in VALID_SOURCES:
        raise ValueError(
            f"Invalid source '{source}'. Must be one of: {VALID_SOURCES}"
        )

    # Validate relationship_type
    if relationship_type not in VALID_DOMAINS:
        raise ValueError(
            f"Invalid relationship_type '{relationship_type}'. "
            f"Must be one of: {VALID_DOMAINS}"
        )

    # Handle scb_aggregate source
    if source == "scb_aggregate":
        scb_data = load_scb_aggregates()
        if not scb_data:
            raise ValueError(
                "No SCB aggregate files found in data/raw/. "
                "Run 'python scripts/scb_api.py' to fetch SCB data."
            )
        # Return concatenated SCB data or specific if relationship_type matches
        return pd.concat(scb_data.values(), ignore_index=True)

    # Handle simulated source
    schema = _load_schema()

    if relationship_type == "all":
        # Load all domains and concatenate
        dfs = []
        for domain, filename in DOMAIN_FILE_MAP.items():
            filepath = SIMULATED_DIR / filename
            try:
                df = pd.read_csv(filepath)
                dfs.append(df)
            except FileNotFoundError:
                raise ValueError(
                    f"Data file not found: {filepath}. "
                    "Please run 'python scripts/simulate_swedish.py' first to generate simulated data."
                )
        result = pd.concat(dfs, ignore_index=True)
    else:
        # Load single domain
        filename = DOMAIN_FILE_MAP[relationship_type]
        filepath = SIMULATED_DIR / filename
        try:
            result = pd.read_csv(filepath)
        except FileNotFoundError:
            raise ValueError(
                f"Data file not found: {filepath}. "
                "Please run 'python scripts/simulate_swedish.py' first to generate simulated data."
            )

    # Validate common fields
    _validate_common_fields(result, schema)

    return result


def load_all_domains() -> pd.DataFrame:
    """Load all simulated domains and return concatenated DataFrame.

    Convenience function that loads all three domains (romantisk, arbetsplats,
    vanskap) and returns them concatenated. The resulting DataFrame will have
    exactly 4 unique relationship_type values: romantisk_aktenskap,
    romantisk_samboskap, arbetsplats, vanskap.

    Returns
    -------
    pd.DataFrame
        Concatenated DataFrame with all domains and relationship types.

    Raises
    ------
    ValueError
        If data files are missing or relationship_type values are unexpected.
    """
    df = load_dataset("simulated", "all")

    # Verify expected relationship types
    actual_types = set(df["relationship_type"].unique())
    if actual_types != EXPECTED_RELATIONSHIP_TYPES:
        missing = EXPECTED_RELATIONSHIP_TYPES - actual_types
        extra = actual_types - EXPECTED_RELATIONSHIP_TYPES
        msg = "Unexpected relationship_type values in loaded data."
        if missing:
            msg += f" Missing: {sorted(missing)}."
        if extra:
            msg += f" Unexpected: {sorted(extra)}."
        raise ValueError(msg)

    return df


def load_scb_aggregates() -> Dict[str, pd.DataFrame]:
    """Load all SCB aggregate CSV files from data/raw/.

    Loads all CSV files from data/raw/ that start with "scb_" and returns
    them as a dictionary mapping filename (without path/extension) to DataFrame.

    Returns
    -------
    dict[str, pd.DataFrame]
        Dictionary mapping filename stem (e.g., "scb_divorce_by_age") to DataFrame.
        Returns empty dict if no SCB files are found.
    """
    scb_files = sorted(RAW_DIR.glob("scb_*.csv"))
    result = {}

    for filepath in scb_files:
        try:
            df = pd.read_csv(filepath)
            # Use stem (filename without extension) as key
            result[filepath.stem] = df
        except Exception as e:
            # Log warning but continue loading other files
            print(f"Warning: Could not load {filepath}: {e}")

    return result
