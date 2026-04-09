"""Swedish relationship survival data simulation engine.

Generates individual-level survival datasets for three domains:
    1. Romantic relationships (aktenskap + samboskap)
    2. Workplace relationships (employment tenure)
    3. Friendships (simulated)

Implements conditional covariate generation (F4 fix),
true parameter storage (F1 fix), and multi-seed sensitivity (F6 fix).

Reference: SA Reference v4.0, Sections 2-3.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import TypedDict

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
DATA_RAW_DIR = PROJECT_ROOT / "data" / "raw"
DATA_SIMULATED_DIR = PROJECT_ROOT / "data" / "simulated"

# Migration CSV path (from Task 1.2)
SCB_MIGRATION_CSV = DATA_RAW_DIR / "scb_migration_marital.csv"

# Time conversion constant
DAYS_PER_MONTH: float = 30.44

# Default cohort size per simulated domain (romantic, workplace, friendships)
DEFAULT_SIM_N: int = 10_000


class TrueParameters(TypedDict):
    """Type definition for true parameter storage."""

    romantisk: dict[str, float]
    arbetsplats: dict[str, float]
    vanskap: dict[str, float]


# True log-HR parameters for all domains (F1 fix)
TRUE_PARAMS: TrueParameters = {
    "romantisk": {
        "age_at_marriage": -0.058,
        "education_mismatch": 0.22,
        "has_children": -0.15,
        "same_sex_couple": 0.34,
        "foreign_born_either": 0.18,
        "region_storstadsomrade": -0.10,
        "marriage_order_2plus": 0.40,
    },
    "arbetsplats": {
        "sector_privat": 0.35,
        "age_at_start": -0.03,
        "education_hogskola": -0.20,
        "company_storforetag": -0.15,
        "foreign_born": 0.12,
        "contract_visstid": 0.50,
    },
    "vanskap": {
        "geographic_annat_lan": 0.45,
        "contact_frequency": -0.15,
        "origin_foreningsliv": -0.20,
        "age_at_formation": -0.02,
    },
}


def load_emigration_rates() -> tuple[float, float]:
    """Load emigration rates from SCB data or use fallback defaults.

    Returns:
        Tuple of (aktenskap_emigration_prop, samboskap_emigration_prop)
    """
    if SCB_MIGRATION_CSV.exists():
        try:
            df = pd.read_csv(SCB_MIGRATION_CSV)
            # Extract annual emigration counts by marital status
            married_emigrants = df[df["marital_status"] == "married"][
                "emigration_count"
            ].sum()
            unmarried_emigrants = df[df["marital_status"] == "unmarried"][
                "emigration_count"
            ].sum()
            married_pop = df[df["marital_status"] == "married"]["population"].sum()
            unmarried_pop = df[df["marital_status"] == "unmarried"]["population"].sum()

            # Calculate annual rates
            married_rate = (
                married_emigrants / married_pop if married_pop > 0 else 0.003
            )
            unmarried_rate = (
                unmarried_emigrants / unmarried_pop if unmarried_pop > 0 else 0.005
            )

            # Convert annual rates to competing-risk proportions
            # Scale factor based on observation that ~0.3% annual = 0.04 proportion
            aktenskap_prop = min(0.10, married_rate * 13.3)
            samboskap_prop = min(0.15, unmarried_rate * 16.0)

            logger.info(
                "Loaded emigration rates from SCB data: "
                f"aktenskap={aktenskap_prop:.3f}, samboskap={samboskap_prop:.3f}"
            )
            return aktenskap_prop, samboskap_prop
        except (pd.errors.ParserError, pd.errors.EmptyDataError, OSError) as e:
            logger.warning("Could not parse SCB migration CSV: %s. Using defaults.", e)
        except KeyError as e:
            logger.warning("Expected column missing in SCB CSV: %s. Using defaults.", e)

    # Fallback defaults (SCB BE0101 sourced)
    # Swedish emigration rate for married persons: ~0.3% per year
    # For samboskap: ~0.5% per year (higher mobility among younger cohabiting)
    logger.info("Using default emigration rates (SCB BE0101)")
    return 0.04, 0.10


def _piecewise_exponential_sample(
    rng: np.random.Generator,
    breakpoints: list[int],
    hazard_rates: list[float],
    covariate_multiplier: float = 1.0,
) -> float:
    """Sample from piecewise exponential distribution.

    Args:
        rng: Random number generator
        breakpoints: Time points where hazard changes [t1, t2, ...]
        hazard_rates: Hazard rate for each interval (len = len(breakpoints) + 1)
        covariate_multiplier: exp(beta * x) multiplier on hazard

    Returns:
        Sampled survival time in months
    """
    intervals = [0] + breakpoints + [float("inf")]
    cumulative_time = 0.0

    for i in range(len(hazard_rates)):
        interval_start = intervals[i]
        interval_end = intervals[i + 1]
        interval_length = interval_end - interval_start

        # Adjusted hazard for this interval
        h = hazard_rates[i] * covariate_multiplier

        if h <= 0:
            cumulative_time += interval_length
            continue

        # Sample exponential waiting time
        u = rng.uniform()
        wait_time = -np.log(u) / h

        if wait_time < interval_length:
            return cumulative_time + wait_time
        cumulative_time += interval_length

    return cumulative_time


def _generate_conditional_covariates_romantic(
    rng: np.random.Generator, n: int
) -> pd.DataFrame:
    """Generate conditionally dependent covariates for romantic domain (F4 fix).

    Step 1: education_level
    Step 2: age_at_marriage conditioned on education
    Step 3: income_ratio conditioned on education match
    Step 4: region_type conditioned on education
    Step 5-8: Independent covariates
    """
    # Step 1: Education level (SUN2000)
    education_probs = [0.12, 0.42, 0.22, 0.24]
    education_levels = ["grundskola", "gymnasium", "hogskola_kort", "hogskola_lang"]
    education = rng.choice(education_levels, size=n, p=education_probs)

    # Step 2: Age at marriage conditioned on education
    age_params = {
        "grundskola": (28, 4),
        "gymnasium": (31, 4),
        "hogskola_kort": (34, 3),
        "hogskola_lang": (37, 3),
    }
    age_at_marriage = np.zeros(n)
    for edu in education_levels:
        mask = education == edu
        mean, std = age_params[edu]
        age_at_marriage[mask] = np.clip(
            rng.normal(mean, std, size=mask.sum()), 20, 60
        )

    # Step 3: Income ratio conditioned on education match
    # Generate partner education
    partner_education = rng.choice(education_levels, size=n, p=education_probs)
    education_match = education == partner_education

    income_ratio = np.zeros(n)
    # Same education: Beta(8, 3) scaled to [0.3, 1.0]
    same_edu_mask = education_match
    income_ratio[same_edu_mask] = (
        rng.beta(8, 3, size=same_edu_mask.sum()) * 0.7 + 0.3
    )
    # Different education: Beta(3, 5) scaled to [0.3, 1.0]
    diff_edu_mask = ~education_match
    income_ratio[diff_edu_mask] = (
        rng.beta(3, 5, size=diff_edu_mask.sum()) * 0.7 + 0.3
    )

    # Step 4: Region type conditioned on education
    region_probs = {
        "hogskola_lang": [0.55, 0.30, 0.15],
        "hogskola_kort": [0.45, 0.30, 0.25],
        "gymnasium": [0.35, 0.35, 0.30],
        "grundskola": [0.25, 0.30, 0.45],
    }
    region_types = ["storstadsomrade", "storre_stad", "ovriga"]
    region_type = np.empty(n, dtype=object)
    for edu in education_levels:
        mask = education == edu
        region_type[mask] = rng.choice(
            region_types, size=mask.sum(), p=region_probs[edu]
        )

    # Step 5: has_children
    has_children = rng.random(n) < 0.6

    # Step 6: same_sex_couple
    same_sex_couple = rng.random(n) < 0.03

    # Step 7: foreign_born_either
    foreign_born_either = rng.random(n) < 0.25

    # Education mismatch indicator
    education_mismatch = ~education_match

    return pd.DataFrame(
        {
            "education_level": education,
            "age_at_marriage": age_at_marriage,
            "income_ratio": income_ratio,
            "region_type": region_type,
            "has_children": has_children.astype(int),
            "same_sex_couple": same_sex_couple.astype(int),
            "foreign_born_either": foreign_born_either.astype(int),
            "education_mismatch": education_mismatch.astype(int),
        }
    )


def simulate_romantic(n: int = DEFAULT_SIM_N, seed: int = 42) -> pd.DataFrame:
    """Generate romantic relationship survival data.

    Two sub-types:
        - Aktenskap (70%): Piecewise exponential hazard
        - Samboskap (30%): Weibull(shape=0.9, scale=55 months)

    Args:
        n: Number of observations
        seed: Random seed for reproducibility

    Returns:
        DataFrame with survival data and covariates
    """
    rng = np.random.default_rng(seed)

    # Load emigration rates
    aktenskap_emig_prop, samboskap_emig_prop = load_emigration_rates()

    # Competing risk proportions (updated per SCB data)
    aktenskap_events = {
        "skilsmassa": 0.84,
        "dodsfall": 0.12,
        "emigration": aktenskap_emig_prop,
    }
    # Normalize to sum to 1
    aktenskap_total = sum(aktenskap_events.values())
    aktenskap_events = {k: v / aktenskap_total for k, v in aktenskap_events.items()}

    samboskap_events = {
        "separation": 0.60,
        "converted_to_marriage": 0.30,
        "emigration": samboskap_emig_prop,
    }
    samboskap_total = sum(samboskap_events.values())
    samboskap_events = {k: v / samboskap_total for k, v in samboskap_events.items()}

    # Piecewise exponential parameters for aktenskap
    # Target median ~80-140 months
    aktenskap_breakpoints = [12, 36, 84, 180]
    aktenskap_hazards = [0.003, 0.005, 0.004, 0.002, 0.001]

    # Weibull parameters for samboskap
    # Target median ~80-140 months (same overall romantic target)
    samboskap_shape = 0.9
    samboskap_scale = 120

    # Split into aktenskap (70%) and samboskap (30%)
    n_aktenskap = int(n * 0.70)
    n_samboskap = n - n_aktenskap

    # Generate covariates
    covariates_aktenskap = _generate_conditional_covariates_romantic(rng, n_aktenskap)
    covariates_samboskap = _generate_conditional_covariates_romantic(rng, n_samboskap)

    # Add marriage_order for aktenskap only
    covariates_aktenskap["marriage_order"] = rng.choice(
        [1, 2, 3], size=n_aktenskap, p=[0.75, 0.20, 0.05]
    )
    covariates_samboskap["marriage_order"] = 1  # Not applicable for samboskap

    params = TRUE_PARAMS["romantisk"]
    records = []
    base_date = datetime(2010, 1, 1)

    # Generate aktenskap records
    for i in range(n_aktenskap):
        cov = covariates_aktenskap.iloc[i]

        # Compute covariate effect multiplier
        log_hr = (
            params["age_at_marriage"] * (cov["age_at_marriage"] - 30)
            + params["education_mismatch"] * cov["education_mismatch"]
            + params["has_children"] * cov["has_children"]
            + params["same_sex_couple"] * cov["same_sex_couple"]
            + params["foreign_born_either"] * cov["foreign_born_either"]
            + params["region_storstadsomrade"]
            * (1 if cov["region_type"] == "storstadsomrade" else 0)
            + params["marriage_order_2plus"] * (1 if cov["marriage_order"] >= 2 else 0)
        )
        hr_multiplier = np.exp(log_hr)

        # Sample survival time
        duration = _piecewise_exponential_sample(
            rng, aktenskap_breakpoints, aktenskap_hazards, hr_multiplier
        )

        # Determine censoring (target ~50% events)
        max_follow_up = 240  # 20 years max
        censored = duration > max_follow_up or rng.random() < 0.15

        if censored:
            duration = min(duration, rng.uniform(12, max_follow_up))
            event_observed = 0
            event_type = "censored"
        else:
            event_observed = 1
            event_type = rng.choice(
                list(aktenskap_events.keys()),
                p=list(aktenskap_events.values()),
            )

        start_date = base_date + timedelta(days=int(rng.integers(0, 3650)))
        end_date = start_date + timedelta(days=int(duration * DAYS_PER_MONTH))

        records.append(
            {
                "subject_id": f"ROM_{i + 1:05d}",
                "relationship_type": "romantisk_aktenskap",
                "start_date": start_date.strftime("%Y-%m-%d"),
                "end_date": end_date.strftime("%Y-%m-%d"),
                "event_observed": event_observed,
                "event_type": event_type,
                "duration_months": round(duration, 1),
                "age_at_marriage": round(cov["age_at_marriage"], 1),
                "education_level": cov["education_level"],
                "income_ratio": round(cov["income_ratio"], 3),
                "education_mismatch": cov["education_mismatch"],
                "has_children": cov["has_children"],
                "same_sex_couple": cov["same_sex_couple"],
                "foreign_born_either": cov["foreign_born_either"],
                "region_type": cov["region_type"],
                "marriage_order": cov["marriage_order"],
            }
        )

    # Generate samboskap records
    for i in range(n_samboskap):
        cov = covariates_samboskap.iloc[i]

        # Compute covariate effect multiplier (similar to aktenskap)
        log_hr = (
            params["age_at_marriage"] * (cov["age_at_marriage"] - 30)
            + params["education_mismatch"] * cov["education_mismatch"]
            + params["has_children"] * cov["has_children"]
            + params["same_sex_couple"] * cov["same_sex_couple"]
            + params["foreign_born_either"] * cov["foreign_born_either"]
            + params["region_storstadsomrade"]
            * (1 if cov["region_type"] == "storstadsomrade" else 0)
        )
        hr_multiplier = np.exp(log_hr)

        # Sample Weibull survival time with covariate adjustment
        u = rng.uniform()
        adjusted_scale = samboskap_scale / (hr_multiplier ** (1 / samboskap_shape))
        duration = adjusted_scale * (-np.log(u)) ** (1 / samboskap_shape)

        # Censoring (target ~50% events)
        max_follow_up = 180  # 15 years max for samboskap
        censored = duration > max_follow_up or rng.random() < 0.15

        if censored:
            duration = min(duration, rng.uniform(6, max_follow_up))
            event_observed = 0
            event_type = "censored"
        else:
            event_observed = 1
            event_type = rng.choice(
                list(samboskap_events.keys()),
                p=list(samboskap_events.values()),
            )

        start_date = base_date + timedelta(days=int(rng.integers(0, 3650)))
        end_date = start_date + timedelta(days=int(duration * DAYS_PER_MONTH))

        records.append(
            {
                "subject_id": f"ROM_{n_aktenskap + i + 1:05d}",
                "relationship_type": "romantisk_samboskap",
                "start_date": start_date.strftime("%Y-%m-%d"),
                "end_date": end_date.strftime("%Y-%m-%d"),
                "event_observed": event_observed,
                "event_type": event_type,
                "duration_months": round(duration, 1),
                "age_at_marriage": round(cov["age_at_marriage"], 1),
                "education_level": cov["education_level"],
                "income_ratio": round(cov["income_ratio"], 3),
                "education_mismatch": cov["education_mismatch"],
                "has_children": cov["has_children"],
                "same_sex_couple": cov["same_sex_couple"],
                "foreign_born_either": cov["foreign_born_either"],
                "region_type": cov["region_type"],
                "marriage_order": cov["marriage_order"],
            }
        )

    return pd.DataFrame(records)


def _generate_conditional_covariates_workplace(
    rng: np.random.Generator, n: int
) -> pd.DataFrame:
    """Generate conditionally dependent covariates for workplace domain."""
    # Sector distribution
    sector = rng.choice(["offentlig", "privat"], size=n, p=[0.33, 0.67])

    # Industry conditioned on sector
    public_industries = [
        "vard_omsorg",
        "utbildning",
        "offentlig_forvaltning",
    ]
    private_industries = [
        "tillverkning",
        "handel",
        "it_telekom",
        "finans",
        "bygg",
    ]

    # Vectorized industry assignment
    public_mask = sector == "offentlig"
    industry = np.empty(n, dtype=object)
    industry[public_mask] = rng.choice(public_industries, size=public_mask.sum())
    industry[~public_mask] = rng.choice(private_industries, size=(~public_mask).sum())

    # Education level
    education_probs = [0.12, 0.42, 0.22, 0.24]
    education_levels = ["grundskola", "gymnasium", "hogskola_kort", "hogskola_lang"]
    education = rng.choice(education_levels, size=n, p=education_probs)

    # Age at start conditioned on education
    age_params = {
        "grundskola": (22, 5),
        "gymnasium": (24, 4),
        "hogskola_kort": (27, 4),
        "hogskola_lang": (30, 4),
    }
    age_at_start = np.zeros(n)
    for edu in education_levels:
        mask = education == edu
        mean, std = age_params[edu]
        age_at_start[mask] = np.clip(rng.normal(mean, std, size=mask.sum()), 18, 65)

    # Company size
    company_size = rng.choice(
        ["smafretag", "mellanstort", "storforetag"],
        size=n,
        p=[0.45, 0.30, 0.25],
    )

    # Municipality type conditioned on education (similar to romantic)
    region_probs = {
        "hogskola_lang": [0.55, 0.30, 0.15],
        "hogskola_kort": [0.45, 0.30, 0.25],
        "gymnasium": [0.35, 0.35, 0.30],
        "grundskola": [0.25, 0.30, 0.45],
    }
    region_types = ["storstadsomrade", "storre_stad", "ovriga"]
    municipality_type = np.empty(n, dtype=object)
    for edu in education_levels:
        mask = education == edu
        municipality_type[mask] = rng.choice(
            region_types, size=mask.sum(), p=region_probs[edu]
        )

    # Foreign born
    foreign_born = rng.random(n) < 0.20

    # Contract type (SCB AKU: 82% permanent, 18% fixed-term)
    contract_type = rng.choice(
        ["tillsvidare", "visstid"], size=n, p=[0.82, 0.18]
    )

    return pd.DataFrame(
        {
            "sector": sector,
            "industry_sector_sni": industry,
            "education_level": education,
            "age_at_start": age_at_start,
            "company_size": company_size,
            "municipality_type": municipality_type,
            "foreign_born": foreign_born.astype(int),
            "contract_type": contract_type,
        }
    )


def simulate_workplace(n: int = DEFAULT_SIM_N, seed: int = 42) -> pd.DataFrame:
    """Generate workplace survival data.

    Distribution: Exponential with gamma frailty, stratified by sector.
        - Public sector (offentlig): lambda = 0.0104 (median ~8 years)
        - Private sector (privat): lambda = 0.0238 (median ~3.5 years)

    Args:
        n: Number of observations
        seed: Random seed for reproducibility

    Returns:
        DataFrame with survival data and covariates
    """
    rng = np.random.default_rng(seed)

    # Competing risk proportions (updated with foraldraledighet and visstid_utgang)
    # These are relative proportions among events (normalized to sum to 1)
    event_probs_raw = {
        "egen_uppsagning": 0.30,
        "arbetsgivare_uppsagning": 0.12,
        "pension": 0.12,
        "sjukskrivning": 0.05,
        "foraldraledighet": 0.05,
        "visstid_utgang": 0.08,
    }
    # Normalize to sum to 1
    total = sum(event_probs_raw.values())
    event_probs = {k: v / total for k, v in event_probs_raw.items()}

    # Base hazard rate - single rate for both sectors
    # Sector effect comes entirely from the covariate (sector_privat log-HR = 0.35)
    # This avoids double-counting (was: different lambda + covariate effect)
    # Target overall median ~36-60 months with mixed sector population
    lambda_base = 0.012  # Median ~58 months before covariate adjustment

    # Generate covariates
    covariates = _generate_conditional_covariates_workplace(rng, n)

    params = TRUE_PARAMS["arbetsplats"]
    records = []
    base_date = datetime(2010, 1, 1)

    for i in range(n):
        cov = covariates.iloc[i]

        # Base hazard (same for all - sector effect via covariate)
        base_lambda = lambda_base

        # Gamma frailty (shape=4, scale=0.25) - reduced variance for better coefficient recovery
        # Mean = 1, Variance = 0.25 (reduced from 0.5 to minimize coefficient attenuation)
        frailty = rng.gamma(4, 0.25)

        # Covariate effect
        is_hogskola = cov["education_level"] in ["hogskola_kort", "hogskola_lang"]
        is_storforetag = cov["company_size"] == "storforetag"
        is_visstid = cov["contract_type"] == "visstid"

        log_hr = (
            params["sector_privat"] * (1 if cov["sector"] == "privat" else 0)
            + params["age_at_start"] * (cov["age_at_start"] - 30)
            + params["education_hogskola"] * (1 if is_hogskola else 0)
            + params["company_storforetag"] * (1 if is_storforetag else 0)
            + params["foreign_born"] * cov["foreign_born"]
            + params["contract_visstid"] * (1 if is_visstid else 0)
        )
        hr_multiplier = np.exp(log_hr)

        # Adjusted hazard
        adjusted_lambda = base_lambda * frailty * hr_multiplier

        # Sample exponential survival time
        u = rng.uniform()
        duration = -np.log(u) / adjusted_lambda if adjusted_lambda > 0 else 600

        # Censoring (target ~47-57% events)
        max_follow_up = 360  # 30 years max
        censored = duration > max_follow_up or rng.random() < 0.42

        if censored:
            duration = min(duration, rng.uniform(6, max_follow_up))
            event_observed = 0
            event_type = "censored"
        else:
            event_observed = 1
            event_type = rng.choice(
                list(event_probs.keys()),
                p=list(event_probs.values()),
            )

        start_date = base_date + timedelta(days=int(rng.integers(0, 3650)))
        end_date = start_date + timedelta(days=int(duration * DAYS_PER_MONTH))

        records.append(
            {
                "subject_id": f"WRK_{i + 1:05d}",
                "relationship_type": "arbetsplats",
                "start_date": start_date.strftime("%Y-%m-%d"),
                "end_date": end_date.strftime("%Y-%m-%d"),
                "event_observed": event_observed,
                "event_type": event_type,
                "duration_months": round(duration, 1),
                "sector": cov["sector"],
                "industry_sector_sni": cov["industry_sector_sni"],
                "education_level": cov["education_level"],
                "age_at_start": round(cov["age_at_start"], 1),
                "company_size": cov["company_size"],
                "municipality_type": cov["municipality_type"],
                "foreign_born": cov["foreign_born"],
                "contract_type": cov["contract_type"],
            }
        )

    return pd.DataFrame(records)


def simulate_friendships(n: int = DEFAULT_SIM_N, seed: int = 42) -> pd.DataFrame:
    """Generate friendship survival data.

    Distribution: Weibull(shape=0.8, scale=72 months) — decreasing hazard

    Args:
        n: Number of observations
        seed: Random seed for reproducibility

    Returns:
        DataFrame with survival data and covariates
    """
    rng = np.random.default_rng(seed)

    # Weibull parameters
    shape = 0.8
    scale = 72

    # Competing risk proportions
    event_probs = {
        "distance_drift": 0.50,
        "conflict": 0.20,
        "life_transition": 0.30,
    }

    params = TRUE_PARAMS["vanskap"]
    records = []
    base_date = datetime(2010, 1, 1)

    for i in range(n):
        # Generate covariates
        geographic_proximity = rng.choice(
            ["samma_kommun", "samma_lan", "annat_lan"],
            p=[0.50, 0.30, 0.20],
        )
        contact_frequency = int(np.clip(rng.poisson(2), 0, 14))
        friendship_origin = rng.choice(
            ["skola", "arbete", "foreningsliv", "online", "granne"],
            p=[0.30, 0.25, 0.20, 0.15, 0.10],
        )
        age_at_formation = np.clip(rng.normal(25, 10), 10, 70)

        # Covariate effect
        is_annat_lan = geographic_proximity == "annat_lan"
        is_foreningsliv = friendship_origin == "foreningsliv"

        log_hr = (
            params["geographic_annat_lan"] * (1 if is_annat_lan else 0)
            + params["contact_frequency"] * contact_frequency
            + params["origin_foreningsliv"] * (1 if is_foreningsliv else 0)
            + params["age_at_formation"] * (age_at_formation - 25)
        )
        hr_multiplier = np.exp(log_hr)

        # Weibull sample with covariate adjustment
        u = rng.uniform()
        adjusted_scale = scale / (hr_multiplier ** (1 / shape))
        duration = adjusted_scale * (-np.log(u)) ** (1 / shape)

        # Censoring (target ~45-55% events)
        max_follow_up = 240  # 20 years
        censored = duration > max_follow_up or rng.random() < 0.42

        if censored:
            duration = min(duration, rng.uniform(6, max_follow_up))
            event_observed = 0
            event_type = "censored"
        else:
            event_observed = 1
            event_type = rng.choice(
                list(event_probs.keys()),
                p=list(event_probs.values()),
            )

        start_date = base_date + timedelta(days=int(rng.integers(0, 3650)))
        end_date = start_date + timedelta(days=int(duration * DAYS_PER_MONTH))

        records.append(
            {
                "subject_id": f"FRD_{i + 1:05d}",
                "relationship_type": "vanskap",
                "start_date": start_date.strftime("%Y-%m-%d"),
                "end_date": end_date.strftime("%Y-%m-%d"),
                "event_observed": event_observed,
                "event_type": event_type,
                "duration_months": round(duration, 1),
                "geographic_proximity": geographic_proximity,
                "contact_frequency": contact_frequency,
                "friendship_origin": friendship_origin,
                "age_at_formation": round(age_at_formation, 1),
            }
        )

    return pd.DataFrame(records)


def save_true_parameters() -> None:
    """Save true log-HR parameters to config file (F1 fix)."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    config_path = CONFIG_DIR / "true_parameters.json"
    with open(config_path, "w") as f:
        json.dump(TRUE_PARAMS, f, indent=2)
    logger.info(f"Saved true parameters to {config_path}")


def generate_all_datasets(seed: int = 42) -> dict[str, pd.DataFrame]:
    """Generate all three domain datasets.

    Args:
        seed: Random seed for reproducibility

    Returns:
        Dictionary mapping domain names to DataFrames
    """
    DATA_SIMULATED_DIR.mkdir(parents=True, exist_ok=True)

    # Generate datasets
    df_romantic = simulate_romantic(n=DEFAULT_SIM_N, seed=seed)
    df_workplace = simulate_workplace(n=DEFAULT_SIM_N, seed=seed)
    df_friendships = simulate_friendships(n=DEFAULT_SIM_N, seed=seed)

    # Save to CSV
    df_romantic.to_csv(DATA_SIMULATED_DIR / "romantic.csv", index=False)
    df_workplace.to_csv(DATA_SIMULATED_DIR / "workplace.csv", index=False)
    df_friendships.to_csv(DATA_SIMULATED_DIR / "friendships.csv", index=False)

    # Save true parameters
    save_true_parameters()

    return {
        "romantisk": df_romantic,
        "arbetsplats": df_workplace,
        "vanskap": df_friendships,
    }


def run_sensitivity(
    seeds: list[int] | None = None,
) -> pd.DataFrame:
    """Run multi-seed sensitivity analysis (F6 fix).

    Args:
        seeds: List of random seeds to test

    Returns:
        DataFrame with summary statistics per seed and domain
    """
    if seeds is None:
        seeds = [42, 123, 456, 789, 2026]

    results = []

    for seed in seeds:
        datasets = generate_all_datasets(seed=seed)

        for domain, df in datasets.items():
            median_duration = df["duration_months"].median()
            event_rate = df["event_observed"].mean()

            # Calculate mean age based on domain
            if domain == "romantisk":
                mean_age = df["age_at_marriage"].mean()
            elif domain == "arbetsplats":
                mean_age = df["age_at_start"].mean()
            else:
                mean_age = df["age_at_formation"].mean()

            results.append(
                {
                    "seed": seed,
                    "domain": domain,
                    "median_duration": round(median_duration, 2),
                    "event_rate": round(event_rate, 4),
                    "mean_age": round(mean_age, 2),
                }
            )

    summary_df = pd.DataFrame(results)
    summary_df.to_csv(
        DATA_SIMULATED_DIR / "sensitivity_summary.csv", index=False
    )
    logger.info(f"Saved sensitivity summary to {DATA_SIMULATED_DIR}")

    return summary_df


def print_summary(datasets: dict[str, pd.DataFrame]) -> None:
    """Print summary statistics for each domain."""
    print("\n" + "=" * 60)
    print("SIMULATION SUMMARY")
    print("=" * 60)

    for domain, df in datasets.items():
        print(f"\n{domain.upper()}")
        print("-" * 40)
        print(f"  Records: {len(df)}")
        print(f"  Relationship types: {df['relationship_type'].unique().tolist()}")
        print(f"  Event rate: {df['event_observed'].mean():.2%}")
        print(f"  Median duration: {df['duration_months'].median():.1f} months")

        # Event type distribution
        event_dist = df[df["event_observed"] == 1]["event_type"].value_counts()
        print("  Event types:")
        for event, count in event_dist.items():
            pct = count / len(df[df["event_observed"] == 1]) * 100
            print(f"    - {event}: {count} ({pct:.1f}%)")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("Generating survival datasets...")

    # Generate all datasets with seed=42
    datasets = generate_all_datasets(seed=42)
    print_summary(datasets)

    # Run sensitivity analysis
    print("\n" + "=" * 60)
    print("RUNNING MULTI-SEED SENSITIVITY ANALYSIS")
    print("=" * 60)
    sensitivity_df = run_sensitivity()
    print("\nSensitivity Summary:")
    print(sensitivity_df.to_string(index=False))

    # Regenerate seed=42 datasets to ensure CSV files match verification
    print("\nRegenerating seed=42 datasets for reproducibility...")
    datasets = generate_all_datasets(seed=42)

    # Verification checks
    print("\n" + "=" * 60)
    print("VERIFICATION CHECKS")
    print("=" * 60)

    # Check emigration proportions
    romantic_df = datasets["romantisk"]
    aktenskap_events = romantic_df[
        (romantic_df["relationship_type"] == "romantisk_aktenskap")
        & (romantic_df["event_observed"] == 1)
    ]
    aktenskap_emig = (aktenskap_events["event_type"] == "emigration").mean()
    print(f"  Aktenskap emigration proportion: {aktenskap_emig:.3f} (target: ~0.04)")

    samboskap_events = romantic_df[
        (romantic_df["relationship_type"] == "romantisk_samboskap")
        & (romantic_df["event_observed"] == 1)
    ]
    samboskap_emig = (samboskap_events["event_type"] == "emigration").mean()
    print(f"  Samboskap emigration proportion: {samboskap_emig:.3f} (target: ~0.10)")

    # Check workplace event types
    workplace_df = datasets["arbetsplats"]
    wp_events = workplace_df[workplace_df["event_observed"] == 1]["event_type"].unique()
    print(f"  Workplace event types: {wp_events.tolist()}")
    print(
        f"  contract_type values: {workplace_df['contract_type'].unique().tolist()}"
    )

    # Check correlation (F4 fix validation)
    print("\n  Education-Age correlation (romantic):")
    corr = romantic_df[["age_at_marriage", "education_level"]].copy()
    corr["edu_numeric"] = corr["education_level"].map(
        {"grundskola": 1, "gymnasium": 2, "hogskola_kort": 3, "hogskola_lang": 4}
    )
    correlation = corr["age_at_marriage"].corr(corr["edu_numeric"])
    print(f"    Pearson r = {correlation:.3f} (should be positive)")

    print("\n" + "=" * 60)
    print("SIMULATION COMPLETE")
    print("=" * 60)
