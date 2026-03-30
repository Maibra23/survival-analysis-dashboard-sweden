"""Feature engineering for survival analysis models.

Transforms raw datasets into model-ready format:
    - Duration computation from dates
    - Categorical encoding (dummy variables)
    - Optional continuous standardization (z-score) when normalize=True
    - Interaction terms
    - Missing value imputation
    - Competing risks event encoding

Normalization: use normalize=True only for parametric or regularized models.
Cox proportional hazards is scale-invariant; engineer_features defaults to
normalize=False so continuous covariates stay on their raw scale for Cox.
"""

from typing import List, Tuple

import numpy as np
import pandas as pd


# Categorical columns that should be dummy-encoded
CATEGORICAL_COLUMNS = [
    "education_level",
    "region_type",
    "sector",
    "industry_sector_sni",
    "company_size",
    "municipality_type",
    "geographic_proximity",
    "friendship_origin",
    "contract_type",
]

# Numeric columns that may be z-score normalized
NUMERIC_COLUMNS = [
    "age_at_marriage",
    "income_ratio",
    "age_at_start",
    "contact_frequency",
    "age_at_formation",
    "marriage_order",
]

# Binary columns (already 0/1, no transformation needed)
BINARY_COLUMNS = [
    "has_children",
    "same_sex_couple",
    "foreign_born_either",
    "foreign_born",
    "education_mismatch",
]

# Columns to exclude from feature output
EXCLUDE_FROM_FEATURES = [
    "subject_id",
    "relationship_type",
    "start_date",
    "end_date",
    "event_observed",
    "event_type",
    "duration_months",
]


def _impute_missing(df: pd.DataFrame) -> pd.DataFrame:
    """Impute missing values: median for numeric, mode for categorical.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame with potential missing values.

    Returns
    -------
    pd.DataFrame
        DataFrame with missing values imputed.
    """
    df = df.copy()

    # Impute numeric columns with median
    for col in NUMERIC_COLUMNS + BINARY_COLUMNS:
        if col in df.columns and df[col].isna().any():
            median_val = df[col].median()
            df[col] = df[col].fillna(median_val)

    # Impute categorical columns with mode
    for col in CATEGORICAL_COLUMNS:
        if col in df.columns and df[col].isna().any():
            mode_val = df[col].mode()
            if len(mode_val) > 0:
                df[col] = df[col].fillna(mode_val.iloc[0])

    return df


def _create_dummies(df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
    """Create dummy variables for categorical columns.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame with categorical columns.

    Returns
    -------
    tuple[pd.DataFrame, list[str]]
        DataFrame with dummies added and list of new dummy column names.
    """
    df = df.copy()
    dummy_cols = []

    # Find which categorical columns are present
    cat_cols_present = [col for col in CATEGORICAL_COLUMNS if col in df.columns]

    if cat_cols_present:
        # Create dummies with drop_first=True to avoid multicollinearity
        dummies = pd.get_dummies(
            df[cat_cols_present],
            columns=cat_cols_present,
            drop_first=True,
            dtype=int,
        )
        dummy_cols = list(dummies.columns)

        # Drop original categorical columns and add dummies
        df = df.drop(columns=cat_cols_present)
        df = pd.concat([df, dummies], axis=1)

    return df, dummy_cols


def _normalize_numeric(df: pd.DataFrame, columns: List[str]) -> pd.DataFrame:
    """Z-score normalize specified numeric columns.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame with numeric columns.
    columns : list[str]
        List of column names to normalize.

    Returns
    -------
    pd.DataFrame
        DataFrame with normalized columns.
    """
    df = df.copy()

    for col in columns:
        if col in df.columns:
            mean_val = df[col].mean()
            std_val = df[col].std()
            if std_val > 0:
                df[col] = (df[col] - mean_val) / std_val
            else:
                df[col] = 0.0

    return df


def _create_interaction_terms(df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
    """Create interaction terms between relevant features.

    Creates:
    - age x education_level interactions (using age_at_marriage or age_at_start)
    - sector x foreign_born interactions (arbetsplats domain only)

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame with feature columns.

    Returns
    -------
    tuple[pd.DataFrame, list[str]]
        DataFrame with interactions added and list of interaction column names.
    """
    df = df.copy()
    interaction_cols = []

    # Determine which age column to use
    age_col = None
    if "age_at_marriage" in df.columns:
        age_col = "age_at_marriage"
    elif "age_at_start" in df.columns:
        age_col = "age_at_start"

    # Create age x education interactions
    if age_col is not None:
        education_dummies = [col for col in df.columns if col.startswith("education_level_")]
        for edu_col in education_dummies:
            interaction_name = f"{age_col}_x_{edu_col}"
            df[interaction_name] = df[age_col] * df[edu_col]
            interaction_cols.append(interaction_name)

    # Create sector x foreign_born interactions (arbetsplats domain)
    if "foreign_born" in df.columns:
        sector_dummies = [col for col in df.columns if col.startswith("sector_")]
        for sector_col in sector_dummies:
            interaction_name = f"{sector_col}_x_foreign_born"
            df[interaction_name] = df[sector_col] * df["foreign_born"]
            interaction_cols.append(interaction_name)

    return df, interaction_cols


def engineer_features(
    df: pd.DataFrame, normalize: bool = False
) -> Tuple[pd.DataFrame, List[str]]:
    """Engineer features from a raw survival DataFrame.

    Transforms raw data into model-ready format by:
    1. Computing duration_months from dates if not present
    2. Imputing missing values (median for numeric, mode for categorical)
    3. Creating dummy variables for categorical covariates
    4. Optionally z-score normalizing numeric covariates
    5. Creating interaction terms (age x education, sector x foreign_born)

    Parameters
    ----------
    df : pd.DataFrame
        Input dataset with survival analysis columns.
    normalize : bool, default False
        If True, z-score standardize numeric covariates (subtract mean, divide
        by std). If False (default), leave continuous covariates on raw scale.
        
        Use normalize=False (default) for Cox proportional hazards, which is
        scale-invariant. Set normalize=True for parametric or regularized
        models (e.g., penalized Cox, AFT models) where scaling improves
        convergence and coefficient comparability.

    Returns
    -------
    tuple[pd.DataFrame, list[str]]
        - enriched_df: DataFrame with engineered features
        - feature_names: list of all engineered feature column names
    """
    df = df.copy()

    # Step 1: Compute duration_months if not present
    if "duration_months" not in df.columns:
        if "start_date" in df.columns and "end_date" in df.columns:
            df["start_date"] = pd.to_datetime(df["start_date"])
            df["end_date"] = pd.to_datetime(df["end_date"])
            # Average days per month = 30.44
            df["duration_months"] = (
                (df["end_date"] - df["start_date"]).dt.days / 30.44
            )

    # Step 2: Impute missing values
    df = _impute_missing(df)

    # Step 3: Create dummy variables
    df, dummy_cols = _create_dummies(df)

    # Step 4: Optionally normalize numeric columns
    numeric_cols_present = [col for col in NUMERIC_COLUMNS if col in df.columns]
    if normalize:
        df = _normalize_numeric(df, numeric_cols_present)

    # Step 5: Create interaction terms
    df, interaction_cols = _create_interaction_terms(df)

    # Build feature names list (exclude non-feature columns)
    feature_names = []

    # Add numeric columns
    for col in numeric_cols_present:
        if col in df.columns:
            feature_names.append(col)

    # Add binary columns
    for col in BINARY_COLUMNS:
        if col in df.columns:
            feature_names.append(col)

    # Add dummy columns
    feature_names.extend(dummy_cols)

    # Add interaction columns
    feature_names.extend(interaction_cols)

    return df, feature_names


def _filter_by_relationship_type(df: pd.DataFrame, relationship_type: str) -> pd.DataFrame:
    """Filter DataFrame by relationship_type.

    Supports both exact matches (e.g., "arbetsplats") and domain-level
    matches (e.g., "romantisk" matches both aktenskap and samboskap).

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame with relationship_type column.
    relationship_type : str
        Type to filter by. Can be:
        - Exact: "romantisk_aktenskap", "romantisk_samboskap", "arbetsplats", "vanskap"
        - Domain: "romantisk" (matches both aktenskap and samboskap)

    Returns
    -------
    pd.DataFrame
        Filtered DataFrame.

    Raises
    ------
    ValueError
        If no rows match the specified relationship_type.
    """
    if "relationship_type" not in df.columns:
        raise ValueError("DataFrame must have a 'relationship_type' column.")

    # Check if it's a domain-level filter (romantisk) or exact match
    if relationship_type == "romantisk":
        mask = df["relationship_type"].str.startswith("romantisk_")
    else:
        mask = df["relationship_type"] == relationship_type

    filtered = df[mask].copy()

    if len(filtered) == 0:
        available = df["relationship_type"].unique().tolist()
        raise ValueError(
            f"No rows found for relationship_type '{relationship_type}'. "
            f"Available types: {available}"
        )

    return filtered


def prepare_survival_data(
    df: pd.DataFrame, relationship_type: str
) -> Tuple[np.ndarray, np.ndarray, pd.DataFrame]:
    """Prepare data for survival analysis models.

    Filters the DataFrame to the specified relationship_type, engineers
    features, and returns arrays suitable for survival models.

    Parameters
    ----------
    df : pd.DataFrame
        Input DataFrame with survival data.
    relationship_type : str
        Type to filter by. Accepts:
        - Exact types: "romantisk_aktenskap", "romantisk_samboskap", "arbetsplats", "vanskap"
        - Domain: "romantisk" (includes both aktenskap and samboskap)

    Returns
    -------
    tuple[np.ndarray, np.ndarray, pd.DataFrame]
        - T: duration_months array (time to event/censoring)
        - E: event_observed array (1 = event, 0 = censored)
        - X: covariate DataFrame with only numeric/dummy feature columns
    """
    # Filter to specified relationship type
    filtered_df = _filter_by_relationship_type(df, relationship_type)

    # Engineer features
    enriched_df, feature_names = engineer_features(filtered_df)

    # Extract T (duration) and E (event indicator)
    T = enriched_df["duration_months"].values.astype(np.float64)
    E = enriched_df["event_observed"].values.astype(np.int32)

    # Build covariate matrix X with only feature columns
    available_features = [col for col in feature_names if col in enriched_df.columns]
    X = enriched_df[available_features].copy()

    return T, E, X


def prepare_competing_risks(
    df: pd.DataFrame, relationship_type: str
) -> pd.DataFrame:
    """Prepare data for competing risks analysis.

    Filters the DataFrame to the specified relationship_type, encodes
    event_type as integers, engineers features, and returns a DataFrame
    suitable for competing risks models (e.g., Fine-Gray, cause-specific hazards).

    Parameters
    ----------
    df : pd.DataFrame
        Input DataFrame with survival data.
    relationship_type : str
        Type to filter by. Accepts:
        - Exact types: "romantisk_aktenskap", "romantisk_samboskap", "arbetsplats", "vanskap"
        - Domain: "romantisk" (includes both aktenskap and samboskap)

    Returns
    -------
    pd.DataFrame
        DataFrame with columns:
        - duration_months: time to event/censoring
        - event_code: integer encoding (0 = censored, 1..N = competing causes)
        - [covariate columns]: all engineered features
    """
    # Filter to specified relationship type
    filtered_df = _filter_by_relationship_type(df, relationship_type)

    # Get unique event types (excluding censored)
    event_types = filtered_df["event_type"].unique()
    non_censored_types = sorted([et for et in event_types if et != "censored"])

    # Create event_code mapping: 0 = censored, 1..N = causes
    event_code_map = {"censored": 0}
    for i, event in enumerate(non_censored_types, start=1):
        event_code_map[event] = i

    # Add event_code column
    filtered_df = filtered_df.copy()
    filtered_df["event_code"] = filtered_df["event_type"].map(event_code_map)

    # Engineer features
    enriched_df, feature_names = engineer_features(filtered_df)

    # Build result DataFrame with duration, event_code, and features
    result_cols = ["duration_months", "event_code"]
    available_features = [col for col in feature_names if col in enriched_df.columns]
    result_cols.extend(available_features)

    result = enriched_df[result_cols].copy()

    return result
