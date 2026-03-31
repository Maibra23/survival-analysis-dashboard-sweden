# Dashboard Guide

Complete documentation for the Swedish Survival Analysis Dashboard, covering both user and developer perspectives.

## Table of Contents

1. [Overview (Oversikt)](#1-overview-oversikt)
2. [Min Relation](#2-min-relation)
3. [Survival Curves (Overlevnadskurvor)](#3-survival-curves-overlevnadskurvor)
4. [Hazard Rates (Riskfunktioner)](#4-hazard-rates-riskfunktioner)
5. [Competing Risks (Konkurrerande risker)](#5-competing-risks-konkurrerande-risker)
6. [Subgroup Comparison (Undergruppsjamforelse)](#6-subgroup-comparison-undergruppsjamforelse)
7. [Model Validation (Modellvalidering)](#7-model-validation-modellvalidering)
8. [SCB Overlay (SCB Aggregatdata)](#8-scb-overlay-scb-aggregatdata)
9. [Advanced Explorer (Avancerad utforskare)](#9-advanced-explorer-avancerad-utforskare)
10. [Cross-Page Architecture](#10-cross-page-architecture)
11. [Glossary](#11-glossary)

---

## 1. Overview (Oversikt)

### User Perspective

The Overview page provides a quick snapshot of survival statistics across three relationship domains:
- **Romantisk** (Romantic): Marriages and cohabitation
- **Arbetsplats** (Workplace): Employment relationships
- **Vanskap** (Friendship): Friendships

**What you see:**
- Three metric cards showing N (sample size), median survival (months), and event rate
- A clean Kaplan-Meier survival curve comparing all three domains
- A CTA button to test your own relationship

**How to use:**
- Compare survival curves to understand which relationship types last longest
- Use the "Testa din relation" button to navigate to the personalized calculator

### Developer Perspective

**File:** `dashboard/pages/overview.py` (~161 lines)

**Data Flow:**
```mermaid
graph LR
    A[load_all_domains] --> B[_fit_km_all_domains]
    B --> C[fit_kaplan_meier per domain]
    C --> D[Metric cards + Chart]
```

**Key Functions:**
- `_load_all()`: Cached data loader
- `_fit_km_all_domains()`: Fits KM models for all 3 domains, returns dict with kmf, n, events, event_rate, median

**Caching Strategy:**
- `@st.cache_data` for data loading (serializable)
- `@st.cache_resource` for model objects (non-serializable)

---

## 2. Min Relation

### User Perspective

The flagship feature: a 3-step wizard to predict your relationship's survival probability.

**Step 1 - Domain Selection:**
- Choose: Romantic, Workplace, or Friendship
- Each domain has different relevant factors

**Step 2 - Input Characteristics:**
- Romantic: Age at marriage, education, children, region, same-sex couple, foreign-born, marriage order
- Workplace: Sector, company size, contract type, age, education
- Friendship: Geographic proximity, origin, contact frequency, age

**Step 3 - Results:**
- Personalized survival curve with 95% CI
- Comparison against population median
- Key milestones (5-year, 10-year survival probabilities)
- What-if scenario sliders to see impact of changes

**How to interpret:**
- Higher curve = better survival probability
- CI band shows uncertainty
- Hazard ratio changes (what-if) show % risk increase/decrease

### Developer Perspective

**File:** `dashboard/pages/min_relation.py` (~641 lines)

**Architecture:**
```mermaid
graph TB
    subgraph Step 1
        S1[Domain selector]
    end
    subgraph Step 2
        S2[Dynamic form based on domain]
        S2 --> CV[Covariate dict]
    end
    subgraph Step 3
        CV --> COX[Cox model prediction]
        COX --> CURVE[Survival curve]
        COX --> POP[Population comparison]
        CV --> WHAT[What-if scenarios]
    end
```

**Key Calculations:**

1. **Survival Prediction:**
```python
# Cox model predicts survival function
curve = predict_survival_curve(cox_model, covariates)
# Returns DataFrame with time and survival_probability columns
```

2. **Population Comparison:**
```python
# Calculate median for user vs population
user_median = _find_median(curve)
pop_median = kmf.median_survival_time_
```

3. **What-if Scenarios:**
```python
# Change one covariate, predict new curve
modified_covs = covs.copy()
modified_covs[covariate] = new_value
new_curve = predict_survival_curve(cox, modified_covs)
```

**Session State:**
- `min_relation_step`: Current wizard step (1-3)
- `min_relation_domain`: Selected domain
- `min_relation_covariates`: User inputs

---

## 3. Survival Curves (Overlevnadskurvor)

### User Perspective

Detailed Kaplan-Meier survival analysis with confidence intervals.

**Features:**
- Domain selector (multi-select)
- Toggle confidence interval bands
- Median survival markers (dashed horizontal/vertical lines)
- Time horizon slider

**How to read:**
- Y-axis: Probability that relationship still exists
- X-axis: Time in months
- Steep drops = periods of high relationship dissolution
- Flattening curve = relationships become more stable over time

### Developer Perspective

**File:** `dashboard/pages/survival_curves.py` (~345 lines)

**Statistical Method: Kaplan-Meier Estimator**

```
S(t) = Product over all event times tj <= t of:
       (1 - dj/nj)

Where:
- dj = number of events at time tj
- nj = number at risk just before tj
```

**Confidence Interval:** Greenwood's formula for variance, then exponential transformation.

**Key Components:**
```mermaid
graph LR
    A[_prepare_domain_df] --> B[fit_kaplan_meier]
    B --> C[kmf.survival_function_]
    B --> D[kmf.confidence_interval_]
    C --> E[Main curve trace]
    D --> F[CI band trace]
```

**Example Calculation:**
```
Time 0:  100 relationships at risk, 0 events  -> S(0) = 1.0
Time 12: 95 at risk, 5 events                 -> S(12) = 1.0 * (1 - 5/95) = 0.947
Time 24: 80 at risk, 10 events                -> S(24) = 0.947 * (1 - 10/80) = 0.829
```

---

## 4. Hazard Rates (Riskfunktioner)

### User Perspective

Shows the instantaneous risk of dissolution at each time point.

**Features:**
- Domain selector
- Bandwidth slider (controls smoothing)
- Annotation markers for peak risk periods
- Piecewise overlay for romantic domain (shows simulation model)

**How to interpret:**
- High peak = many dissolutions at that time
- Decreasing curve = relationships stabilize over time
- Flat curve = constant risk regardless of duration

### Developer Perspective

**File:** `dashboard/pages/hazard_rates.py` (~263 lines)

**Statistical Method: Nelson-Aalen Estimator with Kernel Smoothing**

```
H(t) = Sum over all event times tj <= t of:
       dj/nj

Hazard rate h(t) = dH(t)/dt (estimated via kernel smoothing)
```

**Relationship to Survival:**
```
h(t) = -d/dt[log S(t)]
S(t) = exp(-H(t))
```

**Piecewise Overlay (Romantic Domain):**
```python
ROMANTIC_PIECEWISE_BREAKPOINTS = [0, 12, 36, 84, 180, 360]
ROMANTIC_PIECEWISE_HAZARDS = [0.005, 0.008, 0.006, 0.003, 0.002]
```
Shows the simulation model's underlying hazard structure.

**Bandwidth Parameter:**
- Lower bandwidth = more detail, more noise
- Higher bandwidth = smoother curve, less detail
- Default: 5.0 (good balance)

---

## 5. Competing Risks (Konkurrerande risker)

### User Perspective

Analyzes situations where relationships can end for multiple mutually exclusive reasons.

**Features:**
- Domain selector
- Stacked CIF (Cumulative Incidence Function) chart
- Summary table with 5-year and 10-year CIF per cause
- Cause-specific hazard ratio analysis

**How to interpret:**
- Each colored area = probability of ending for that specific cause
- Areas stack but never exceed 1.0 (total probability)
- Cause-specific HR: factors that increase/decrease risk for one cause

### Developer Perspective

**File:** `dashboard/pages/competing_risks.py` (~356 lines)

**Statistical Method: Aalen-Johansen Estimator**

```
CIF_k(t) = Cumulative probability of cause k by time t

CIF_k(t) = Sum over all times tj <= t of:
           S(tj-) * (dk,j / nj)

Where:
- S(tj-) = overall survival just before tj
- dk,j = events of cause k at time tj
- nj = at risk at time tj
```

**Why Not Kaplan-Meier?**
```mermaid
graph LR
    A[KM treats other causes as censoring] --> B[Overestimates each cause's risk]
    C[CIF accounts for competition] --> D[Correct marginal probabilities]
```

**Cause-Specific Cox Model:**
```python
# Treats other causes as censoring
cox = fit_cause_specific_cox(df, duration_col, event_type_col, covariates, cause)
# Returns CoxPHFitter with HR for that specific cause
```

**Data Requirement:** `event_type` column with cause labels (e.g., "conflict", "distance", "other")

---

## 6. Subgroup Comparison (Undergruppsjamforelse)

### User Perspective

Compare survival curves between different subgroups using stratified analysis.

**Features:**
- Domain selector
- Subgroup variable selector (e.g., region type, sector, geographic proximity)
- Stratified KM curves with CI bands
- Summary table with N, median, and CI per group
- Log-rank test result with p-value interpretation

**How to interpret:**
- p < 0.05: Statistically significant difference between groups
- p >= 0.05: No significant difference detected
- Median difference shows practical significance

### Developer Perspective

**File:** `dashboard/pages/subgroup_comparison.py` (~312 lines)

**Statistical Method: Log-Rank Test**

```
H0: All groups have the same survival function
H1: At least one group differs

Test statistic = (O - E)^2 / Var(O - E)
Where O = observed events, E = expected under H0
```

**Available Subgroups:**
```python
SUBGROUP_VARS = {
    "romantisk": {
        "Regiontyp": "region_type",
        "Samkonat par": "same_sex_couple",
        "Giftesordning": "marriage_order",
        "Utrikes fodd": "foreign_born_either",
    },
    "arbetsplats": {
        "Sektor": "sector",
        "Foretagsstorlek": "company_size",
        "Anstallningsform": "contract_type",
    },
    "vanskap": {
        "Geografisk narhet": "geographic_proximity",
        "Hur ni blev vanner": "friendship_origin",
    },
}
```

**Example Interpretation:**
```
Region comparison: p = 0.003
- Storstad median: 84 months
- Landsbygd median: 102 months
- Difference: 18 months
- Conclusion: Statistically significant; rural relationships last longer
```

---

## 7. Model Validation (Modellvalidering)

### User Perspective

Validates model accuracy by comparing estimated parameters to known true values (possible because data is simulated).

**Features:**
- Coverage probability summary (% of parameters within 95% CI)
- Scatter plot: True vs Estimated log(HR) with error bars
- Styled validation table (green = within CI, red = outside CI)
- Sensitivity analysis strip plot (stability across simulation seeds)

**How to interpret:**
- Coverage > 85%: Good model
- Coverage 70-85%: Acceptable
- Coverage < 70%: Systematic problems
- Points near diagonal = good recovery

### Developer Perspective

**File:** `dashboard/pages/model_validation.py` (~348 lines)

**Validation Process:**
```mermaid
graph TB
    A[true_parameters.json] --> B[Known log HR per covariate]
    C[Cox model summary] --> D[Estimated log HR + CI]
    B --> E[Compare: is truth in CI?]
    D --> E
    E --> F[Coverage = % within CI]
```

**Key File:** `config/true_parameters.json`
```json
{
  "romantisk": {
    "age_at_marriage": -0.02,
    "education_mismatch": 0.15,
    ...
  }
}
```

**Sensitivity Analysis:**
- Runs simulation with 5 different seeds
- Compares median duration across seeds
- Narrow spread = stable results

---

## 8. SCB Overlay (SCB Aggregatdata)

### User Perspective

Compares simulated data with real aggregate statistics from Statistics Sweden (SCB).

**Features:**
- Education distribution comparison (simulated vs SCB)
- Divorce by age group heatmap
- Monthly marriage/divorce trends
- Average marriage duration over time

**How to interpret:**
- Close bars in education chart = good calibration
- Heatmap darkness = more divorces in that cell
- Trends show real-world patterns (seasonality, COVID impact)

### Developer Perspective

**File:** `dashboard/pages/scb_overlay.py` (~347 lines)

**Data Sources:**
```mermaid
graph LR
    A[SCB API] --> B[scb_education_levels.csv]
    A --> C[scb_divorce_by_age.csv]
    A --> D[scb_marriage_divorce_monthly.csv]
    A --> E[scb_marriage_duration.csv]
```

**SCB Education Code Mapping:**
```python
scb_code_map = {
    1: "Grundskola",  # Primary school
    2: "Grundskola",
    3: "Gymnasium",   # High school
    4: "Gymnasium",
    5: "Hogskola kort",  # Short university
    6: "Hogskola lang",  # Long university
}
```

**Data Path:** `data/raw/scb_*.csv`

---

## 9. Advanced Explorer (Avancerad utforskare)

### User Perspective

Deep-dive analysis tools for power users.

**Features:**
- **Forest Plot:** All hazard ratios with CI for a domain
- **PH Diagnostics:** Schoenfeld residual test for proportional hazards assumption
- **Model Comparison:** AIC comparison of nested models

**How to interpret:**
- Forest plot: HR crossing 1.0 = not significant
- PH test: p < 0.05 = PH assumption violated for that covariate
- AIC: Lower = better model fit

### Developer Perspective

**File:** `dashboard/pages/advanced_explorer.py` (~530 lines)

**Forest Plot Implementation:**
```python
hr_df = compute_hazard_ratios(cox)
# Columns: covariate, hr, hr_lower, hr_upper
# Plot: horizontal bars with CI whiskers
```

**Proportional Hazards Test:**
```python
from lifelines.statistics import proportional_hazard_test
results = proportional_hazard_test(cox, df)
# Returns p-value per covariate
```

**AIC Calculation:**
```
AIC = 2k - 2*log(L)
Where:
- k = number of parameters
- L = maximized likelihood
```

**Model Comparison:**
```python
models = [
    ("Base", ["age_at_marriage"]),
    ("+ Education", ["age_at_marriage", "education_mismatch"]),
    ("Full", all_covariates),
]
# Compare AIC across models
```

---

## 10. Cross-Page Architecture

### Shared Components

```mermaid
graph TB
    subgraph Shared
        THEME[theme.py<br/>get_color, get_plotly_template]
        LOADER[loader.py<br/>load_all_domains]
        MODELS[survival_models.py<br/>fit_*, predict_*, validate_*]
    end
    
    subgraph Pages
        P1[overview.py]
        P2[min_relation.py]
        P3[survival_curves.py]
        P4[hazard_rates.py]
        P5[competing_risks.py]
        P6[subgroup_comparison.py]
        P7[model_validation.py]
        P8[scb_overlay.py]
        P9[advanced_explorer.py]
    end
    
    THEME --> P1
    THEME --> P2
    THEME --> P3
    THEME --> P4
    THEME --> P5
    THEME --> P6
    THEME --> P7
    THEME --> P8
    THEME --> P9
    
    LOADER --> P1
    LOADER --> P2
    LOADER --> P3
    LOADER --> P4
    LOADER --> P5
    LOADER --> P6
    LOADER --> P7
    LOADER --> P8
    
    MODELS --> P1
    MODELS --> P2
    MODELS --> P3
    MODELS --> P5
    MODELS --> P6
    MODELS --> P7
    MODELS --> P9
```

### Caching Strategy

| Decorator | Use Case | Example |
|-----------|----------|---------|
| `@st.cache_data` | DataFrames, serializable | `_load_all()` |
| `@st.cache_resource` | Model objects | `_fit_km_all_domains()` |

### Theme System

```python
# Get color for current theme
color = get_color("romantic", theme)  # Returns hex color

# Get Plotly template
template = get_plotly_template(theme)  # Returns dict for fig.update_layout()

# RGBA conversion for transparency
rgba = hex_to_rgba(color, 0.3)  # Returns "rgba(r,g,b,0.3)"
```

### Common Patterns

**Domain filtering:**
```python
def _filter_domain_raw(df_all, domain):
    if domain == "romantisk":
        mask = df_all["relationship_type"].str.startswith("romantisk_")
    elif domain == "arbetsplats":
        mask = df_all["relationship_type"] == "arbetsplats"
    elif domain == "vanskap":
        mask = df_all["relationship_type"] == "vanskap"
    return df_all.loc[mask].copy()
```

**Plotly chart config:**
```python
config = {
    "toImageButtonOptions": {
        "format": "png",
        "filename": "chart_name",
        "height": 600,
        "width": 1000,
        "scale": 2,
    }
}
```

---

## 11. Glossary

| Term | Swedish | Definition |
|------|---------|------------|
| Survival Function | Overlevnadsfunktion | S(t) = P(T > t), probability of surviving past time t |
| Hazard Rate | Riskfunktion | h(t) = instantaneous failure rate at time t |
| Kaplan-Meier | Kaplan-Meier | Non-parametric survival estimator |
| Cox PH Model | Cox-modell | Semi-parametric regression for survival |
| Hazard Ratio | Riskkvot (RK) | exp(beta), multiplicative effect on hazard |
| Confidence Interval | Konfidensintervall (KI) | Range likely to contain true value |
| Log-Rank Test | Log-rank-test | Hypothesis test comparing survival curves |
| CIF | Kumulativ incidens | Cumulative probability of specific cause |
| Proportional Hazards | Proportionella risker | Assumption that HR is constant over time |
| Concordance Index | Konkordansindex | C-index, model discrimination (0.5-1.0) |
| Censoring | Censurering | Incomplete observation (still ongoing) |
| Event | Handelse | Relationship dissolution |

---

## Appendix: Data Schema

### Relationship Types

| Type | Domain | Description |
|------|--------|-------------|
| romantisk_aktenskap | Romantic | Marriage |
| romantisk_samboskap | Romantic | Cohabitation |
| arbetsplats | Workplace | Employment |
| vanskap | Friendship | Friendship |

### Core Columns

| Column | Type | Description |
|--------|------|-------------|
| relationship_type | str | One of the 4 types above |
| duration_months | float | Time to event or censoring |
| event_observed | int | 1 = ended, 0 = ongoing (censored) |
| event_type | str | Cause of ending (for competing risks) |

### Domain-Specific Covariates

**Romantic:**
- age_at_marriage, education_mismatch, has_children, same_sex_couple
- foreign_born_either, region_storstadsomrade, marriage_order_2plus

**Workplace:**
- sector_privat, age_at_start, education_hogskola, company_storforetag
- foreign_born, contract_visstid

**Friendship:**
- geographic_annat_lan, contact_frequency, origin_foreningsliv
- age_at_formation
