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


def engineer_features(df, normalize=False):
    """Engineer features from a raw survival DataFrame.

    Parameters
    ----------
    df : pandas.DataFrame
        Input dataset.
    normalize : bool, default False
        If True, z-score standardize numeric covariates. If False (default),
        leave continuous covariates on raw scale — appropriate for Cox PH
        which is scale-invariant. Set True for parametric or regularized models.

    Returns
    -------
    tuple[pandas.DataFrame, list[str]]
        Enriched DataFrame and list of engineered feature column names.
    """
    pass
