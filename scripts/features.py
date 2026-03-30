"""Feature engineering for survival analysis models.

Transforms raw datasets into model-ready format:
    - Duration computation from dates
    - Categorical encoding (dummy variables)
    - Continuous standardization (z-score)
    - Interaction terms
    - Missing value imputation
    - Competing risks event encoding
"""
