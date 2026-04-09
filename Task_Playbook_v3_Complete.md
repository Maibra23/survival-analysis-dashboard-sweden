# Task Playbook v3 — Fully Self-Contained
## Every Prompt Inlined | All 20 Audit Issues Fixed | 3 Domains Only

**Reference Document:** Survival Analysis Reference v4.0 (companion file)

**Rules:**
1. Copy each prompt into the specified tool (CC = assistant, CU = IDE)
2. Complete the verification gate BEFORE moving to the next task
3. If any gate check fails, fix it within the current task
4. No "same as v1" references exist — every prompt is complete

---

## Day 1: Foundation and Data Layer

---

### Task 1.1 — Scaffolding + PRD + Methodology

**Tool:** the assistant x1 | **Duration:** 50 min | **Dependencies:** None

**PROMPT:**

```
You are initializing a portfolio project called survival-analysis-dashboard-sweden.

SCOPE: THREE DOMAINS ONLY.
  1. Romantic relationships (romantisk): includes aktenskap (marriage) and samboskap (cohabitation) as sub-types
  2. Workplace relationships (arbetsplats): employment tenure
  3. Friendships (vanskap): simulated
  
NO team membership. NO Allsvenskan. NO lagmedlemskap. Do NOT create any files for these removed domains.

Create this EXACT file structure:

survival-analysis-dashboard-sweden/
├── .gitignore (Python, Streamlit, .env, __pycache__, .DS_Store, *.csv)
├── .streamlit/
│   └── config.toml
├── pyproject.toml (Python 3.10+, project name, description)
├── requirements.txt (lifelines, scikit-survival, pandas, numpy, plotly, streamlit, requests, scipy, pytest, pyyaml)
├── README.md
├── PRD.md
├── METHODOLOGY.md
├── PROJECT_MAP.md
├── config/
│   ├── __init__.py
│   ├── schema.yaml
│   ├── constants.py
│   ├── true_parameters.json (empty JSON object {} for now)
│   └── theme_tokens.py
├── data/
│   ├── raw/ (.gitkeep)
│   ├── simulated/ (.gitkeep)
│   └── processed/ (.gitkeep)
├── scripts/
│   ├── __init__.py
│   ├── scb_api.py (stub with docstring only)
│   ├── simulate_swedish.py (stub with docstring only)
│   ├── loader.py (stub with docstring only)
│   └── features.py (stub with docstring only)
├── models/
│   ├── __init__.py
│   ├── survival_models.py (stub with docstring only)
│   └── competing_risks.py (stub with docstring only)
├── dashboard/
│   ├── app.py (stub)
│   ├── components/
│   │   ├── __init__.py
│   │   └── theme.py
│   └── pages/
│       ├── __init__.py
│       ├── overview.py (stub)
│       ├── min_relation.py (stub)
│       ├── survival_curves.py (stub)
│       ├── hazard_rates.py (stub)
│       ├── competing_risks.py (stub)
│       ├── subgroup_comparison.py (stub)
│       ├── model_validation.py (stub)
│       ├── scb_overlay.py (stub)
│       └── advanced_explorer.py (stub)
├── notebooks/
│   └── 01_exploration.ipynb (empty with title cell)
├── tests/
│   ├── __init__.py
│   ├── test_simulation.py (stub)
│   ├── test_models.py (stub)
│   ├── test_loader.py (stub)
│   └── test_theme.py (stub)
└── docs/
    └── data_dictionary.md (stub)

FILE CONTENTS:

.streamlit/config.toml:
[theme]
primaryColor = "#1B4F72"
backgroundColor = "#FFFFFF"
secondaryBackgroundColor = "#F0F4F8"
textColor = "#1B2A4A"
font = "sans serif"

config/theme_tokens.py:
TOKENS = {
    "bg_primary":     {"light": "#FFFFFF", "dark": "#0E1117"},
    "bg_secondary":   {"light": "#F0F4F8", "dark": "#161B22"},
    "bg_tertiary":    {"light": "#F7FAFC", "dark": "#1A202C"},
    "text_primary":   {"light": "#1B2A4A", "dark": "#E2E8F0"},
    "text_secondary": {"light": "#666666", "dark": "#A0AEC0"},
    "text_tertiary":  {"light": "#AAAAAA", "dark": "#4A5568"},
    "border":         {"light": "#E0E0E0", "dark": "#2D3748"},
    "accent":         {"light": "#1B4F72", "dark": "#63B3ED"},
    "romantic":       {"light": "#1B4F72", "dark": "#63B3ED"},
    "workplace":      {"light": "#117864", "dark": "#68D391"},
    "friendship":     {"light": "#A93226", "dark": "#FC8181"},
    "success_bg":     {"light": "#E8F5E9", "dark": "#1C4532"},
    "success_text":   {"light": "#27AE60", "dark": "#68D391"},
    "danger_bg":      {"light": "#FFEBEE", "dark": "#4A1515"},
    "danger_text":    {"light": "#C0392B", "dark": "#FC8181"},
}

dashboard/components/theme.py must implement:
- Import TOKENS from config.theme_tokens
- render_theme_toggle() -> str: places a button in st.sidebar. If current theme is 'light', button label is "Morkt lage". If 'dark', label is "Ljust lage". On click, flips st.session_state.theme and calls st.rerun(). Returns current theme string.
- apply_theme(theme: str): injects CSS via st.markdown(f"<style>{css}</style>", unsafe_allow_html=True). CSS must override: [data-testid="stAppViewContainer"] background, [data-testid="stSidebar"] background, text colors.
- get_plotly_template(theme: str) -> dict: returns dict with paper_bgcolor, plot_bgcolor, font dict, xaxis gridcolor/linecolor, yaxis gridcolor/linecolor. Light: white bg, #E8E8E8 grid, #1B2A4A text. Dark: #0E1117 bg, #2D3748 grid, #E2E8F0 text.
- get_color(token: str, theme: str) -> str: returns TOKENS[token][theme].

config/schema.yaml must define:
  subject_id: string
  relationship_type: categorical
    values: [romantisk_aktenskap, romantisk_samboskap, arbetsplats, vanskap]
  start_date: date
  end_date: date
  event_observed: integer (0 or 1)
  event_type: string
  duration_months: float
  # Domain-specific covariates listed per domain (see SA Reference v4.0 Section 2)

PRD.md: problem statement, 3 domains, Min Relation as flagship, 8+1 dashboard pages, dual theme, systematic flaws F1-F8 referenced, deployment via Streamlit Cloud.

METHODOLOGY.md: research-paper style with sections: Data Sources, Assumptions, Preprocessing, Modeling (KM, Cox, CIF, conditional survival), Evaluation, Biases (8 types from SA Reference v4.0 Section 6, including 6.8 synthetic identifiability), Limitations, Interpretation.

PROJECT_MAP.md: Mermaid diagram with data layer (SCB API, simulation engine), processing layer (loader, features), modeling layer (survival_models, competing_risks), dashboard layer (8+1 pages), config layer (schema, tokens, true_params). Use different shapes per layer.

Git init, commit: "feat: project scaffolding with 3 domains and dual theme"
```

**VERIFICATION GATE — Task 1.1:**
- [ ] dashboard/components/theme.py exists and `python -c "from dashboard.components.theme import render_theme_toggle, apply_theme, get_plotly_template, get_color"` works
- [ ] config/theme_tokens.py has TOKENS dict with exactly 15 keys, each with "light" and "dark"
- [ ] theme.py imports TOKENS from config.theme_tokens (not hardcoded colors)
- [ ] get_plotly_template("dark") returns dict containing paper_bgcolor="#0E1117"
- [ ] .streamlit/config.toml has [theme] section with 5 values
- [ ] config/true_parameters.json exists (can be empty {})
- [ ] schema.yaml relationship_type values are exactly: romantisk_aktenskap, romantisk_samboskap, arbetsplats, vanskap
- [ ] `grep -r "allsvenskan\|lagmedlemskap\|team_membership\|Allsvenskan" . --include="*.py" --include="*.yaml" --include="*.md"` returns NOTHING
- [ ] All 9 dashboard page files exist in dashboard/pages/
- [ ] PRD.md mentions "dual theme" and lists all 8 dashboard pages by Swedish name
- [ ] METHODOLOGY.md has a Biases section listing 8 bias types (including Section 6.8 synthetic identifiability)
- [ ] All stub .py files are importable without errors

---

### Task 1.2 — SCB Open Data API Integration

**Tool:** the assistant x1 | **Duration:** 45 min | **Dependencies:** Task 1.1

**PROMPT:**

```
In the project survival-analysis-dashboard-sweden, implement scripts/scb_api.py as a complete SCB Statistikdatabasen client.

This module fetches REAL Swedish aggregate statistics used to calibrate the simulation engine. See SA Reference v4.0 Section 2 for exact table references.

Use the pxweb REST API at https://api.scb.se/OV0104/v1/doris/

Implement these 4 data pull functions:

1. fetch_marriage_divorce_counts() -> pd.DataFrame
   Table: BE/BE0101/BE0101A/ManadGiftSkilsm
   Content: Marriage and divorce counts by month and region, 2000-2024
   Save to: data/raw/scb_marriage_divorce_monthly.csv

2. fetch_marriage_duration() -> pd.DataFrame
   Table: BE/BE0101/BE0101A/AktenskapVaraktighet
   Content: Average marriage duration at divorce by region, 1998-2024
   Save to: data/raw/scb_marriage_duration.csv

3. fetch_divorce_by_age() -> pd.DataFrame
   Content: Divorces by age group and sex
   Save to: data/raw/scb_divorce_by_age.csv

4. fetch_education_distribution() -> pd.DataFrame
   Table: UF/UF0506
   Content: Population education level distribution (SUN2000)
   Save to: data/raw/scb_education_levels.csv

Each function must:
- Construct the JSON query body for pxweb API
- POST to the API endpoint
- Parse the JSON response into a pandas DataFrame
- Save CSV to data/raw/ with descriptive filename
- Return the DataFrame
- Implement retry logic (3 attempts with 2-second backoff)
- Check if cached CSV exists and is less than 24 hours old; if so, load from cache instead of re-fetching
- Handle network errors gracefully: if all retries fail AND no cache exists, raise a clear error; if cache exists, load it and print a warning

Also implement:
- fetch_all() that calls all 4 functions and returns a dict of DataFrames
- A __main__ block that runs fetch_all() and prints: row count, column names, and date range for each table

Add docstrings to every function explaining: what SCB table it fetches, what the data represents, and how it is used for simulation calibration.

Commit: "feat: SCB pxweb API integration with retry and caching"
```

**VERIFICATION GATE — Task 1.2:**
- [ ] scb_api.py runs without errors (or prints fallback warning if network blocked)
- [ ] At least 2 CSV files exist in data/raw/ (or clear fallback messages printed)
- [ ] Each function has a docstring mentioning the specific SCB table path
- [ ] Retry logic exists (not single-request)
- [ ] Cache check uses file modification time (not just existence)
- [ ] __main__ block prints summary for each table

---

### Task 1.3 — Simulation Engine (3 Domains)

**Tool:** the assistant x1 | **Duration:** 90 min | **Dependencies:** Task 1.2

This is the statistical core. Addresses flaws F1 (circular calibration), F4 (independent covariates), F6 (single seed).

**PROMPT:**

```
In survival-analysis-dashboard-sweden, implement scripts/simulate_swedish.py.

REFERENCE: SA Reference v4.0, Sections 2 (data sources) and 3 (simulation spec).

This module generates individual-level survival datasets for exactly 3 domains. It must implement 3 systematic flaw fixes.

PRE-STEP: Before generating simulated data, load the SCB migration
data to calibrate emigration competing-risk proportions.

If data/raw/scb_migration_marital.csv exists (from Task 1.2 or
a manual addition), read it and extract:
  - Annual emigration count for married individuals
  - Annual emigration count for unmarried/cohabiting individuals
  - Divide by total married/unmarried population to get
    emigration rate per year

Use these rates to set the emigration competing-risk proportion
in simulate_romantic() rather than the hardcoded values.

If the CSV does not exist, fall back to these SCB-sourced defaults:
  - Swedish emigration rate for married persons: approximately
    0.3% per year (source: SCB BE0101, approximately 3,000
    married emigrants per year out of ~1 million married couples)
  - For samboskap: approximately 0.5% per year (higher mobility
    among younger cohabiting population)

These rates translate to competing-risk event proportions:
  Aktenskap emigration: 0.04 (was 0.10 — reduced to match SCB)
  Samboskap emigration: 0.08 (was 0.15 — reduced to match SCB)

Adjust the other competing-risk proportions to compensate:
  Aktenskap: skilsmassa 0.84, dodsfall 0.12, emigration 0.04
  Samboskap: separation 0.60, converted_to_marriage 0.30, emigration 0.10

WORKPLACE COMPETING RISKS UPDATE:
Add two items to the event_type list:
  - foraldraledighet (parental leave exit): 0.05 proportion
  - visstid_utgang (fixed-term contract expiry): 0.08 proportion

Adjust other proportions:
  egen_uppsagning 0.30, arbetsgivare_uppsagning 0.12,
  pension 0.12, sjukskrivning 0.05,
  foraldraledighet 0.05, visstid_utgang 0.08,
  censored 0.28

Add one covariate:
  contract_type: choice(["tillsvidare", "visstid"], p=[0.82, 0.18])
  (82% permanent, 18% fixed-term — from SCB AKU)
  Log-HR for visstid: 0.50 (fixed-term contracts have ~1.6x exit rate)

Add this to config/true_parameters.json under "arbetsplats":
  "contract_visstid": 0.50

FUNCTION 1: simulate_romantic(n=10_000, seed=42) -> pd.DataFrame

Generate a dataset with TWO sub-types: aktenskap (70% of n) and samboskap (30% of n).

Aktenskap hazard: Piecewise exponential
  Breakpoints: [12, 36, 84, 180] months
  Hazard rates per interval: [0.005, 0.008, 0.006, 0.003, 0.002] per month

Samboskap hazard: Weibull(shape=0.9, scale=55 months)

CONDITIONAL COVARIATE GENERATION (F4 FIX — do NOT generate independently):
  Step 1: education_level = np.random.choice(
    ["grundskola", "gymnasium", "hogskola_kort", "hogskola_lang"],
    p=[0.12, 0.42, 0.22, 0.24])
  Step 2: age_at_marriage = conditioned on education:
    grundskola: Normal(28, 4) clipped [20, 60]
    gymnasium: Normal(31, 4) clipped [20, 60]
    hogskola_kort: Normal(34, 3) clipped [20, 60]
    hogskola_lang: Normal(37, 3) clipped [20, 60]
  Step 3: income_ratio = conditioned on education match (for couples):
    same education level: Beta(8, 3) scaled to [0.3, 1.0]
    different level: Beta(3, 5) scaled to [0.3, 1.0]
    (For simplicity, randomly assign partner education and compare)
  Step 4: region_type = conditioned on education:
    hogskola_lang: choice(["storstadsomrade","storre_stad","ovriga"], p=[0.55,0.30,0.15])
    gymnasium: p=[0.35, 0.35, 0.30]
    grundskola: p=[0.25, 0.30, 0.45]
  Step 5: has_children = Bernoulli(0.6)
  Step 6: same_sex_couple = Bernoulli(0.03)
  Step 7: foreign_born_either = Bernoulli(0.25)
  Step 8: marriage_order = choice([1, 2, 3], p=[0.75, 0.20, 0.05]) — aktenskap only

Covariate effects on hazard (multiply base hazard by exp(beta * x)):
  age_at_marriage: log-HR = -0.058 per year (protective)
  education_mismatch (binary): log-HR = 0.22 (risk)
  has_children: log-HR = -0.15 (protective)
  same_sex_couple: log-HR = 0.34 (risk, from Andersson et al.)
  foreign_born_either: log-HR = 0.18 (risk)
  region_storstadsomrade (binary): log-HR = -0.10 (slightly protective)
  marriage_order_2plus (binary): log-HR = 0.40 (risk)

Competing risks (event_type for those who experience event):
  Aktenskap: skilsmassa 0.84, dodsfall 0.12, emigration 0.04
  Samboskap: separation 0.60, converted_to_marriage 0.30, emigration 0.10
  Overall censoring rate: approximately 48% should be event_observed=0

Output columns: subject_id, relationship_type (romantisk_aktenskap or romantisk_samboskap),
  start_date, end_date, event_observed, event_type, duration_months,
  age_at_marriage, education_level, income_ratio, has_children,
  same_sex_couple, foreign_born_either, region_type, marriage_order

FUNCTION 2: simulate_workplace(n=10_000, seed=42) -> pd.DataFrame

Distribution: Exponential with gamma frailty, stratified by sector.
  Public sector (offentlig): lambda = 0.0104 (median ~8 years = 96 months)
  Private sector (privat): lambda = 0.0238 (median ~3.5 years = 42 months)
  Frailty: Gamma(shape=2, scale=0.5) multiplier on individual hazard

Covariates (conditional generation):
  sector: choice(["offentlig", "privat"], p=[0.33, 0.67])
  industry_sector_sni: choice(["tillverkning","handel","it_telekom","vard_omsorg","utbildning","offentlig_forvaltning","finans","bygg"])
    — distribution conditioned on sector
  education_level: same SUN2000 categories
  age_at_start: conditioned on education (hogskola implies older start)
  company_size: choice(["smafretag","mellanstort","storforetag"], p=[0.45,0.30,0.25])
  municipality_type: same 3 categories
  foreign_born: Bernoulli(0.20)
  contract_type: choice(["tillsvidare", "visstid"], p=[0.82, 0.18])
    (82% permanent, 18% fixed-term — from SCB AKU)

Covariate effects:
  sector_privat: log-HR = 0.35
  age_at_start: log-HR = -0.03 per year
  education_hogskola (kort or lang): log-HR = -0.20
  company_storforetag: log-HR = -0.15
  foreign_born: log-HR = 0.12
  contract_visstid (binary: 1 if contract_type is visstid): log-HR = 0.50

Competing risks (event_type for those who experience event):
  egen_uppsagning 0.30, arbetsgivare_uppsagning 0.12,
  pension 0.12, sjukskrivning 0.05, foraldraledighet 0.05, visstid_utgang 0.08
  Outcome mix (events + censored): the six event types above plus censored ~0.28 of all rows (tune simulation to hit ~47% event_observed=0 overall)
Censoring rate: approximately 47%

Output columns: subject_id, relationship_type (arbetsplats), start_date, end_date,
  event_observed, event_type, duration_months, sector, industry_sector_sni,
  education_level, age_at_start, company_size, municipality_type, foreign_born,
  contract_type

FUNCTION 3: simulate_friendships(n=10_000, seed=42) -> pd.DataFrame

Distribution: Weibull(shape=0.8, scale=72 months) — decreasing hazard

Covariates:
  geographic_proximity: choice(["samma_kommun","samma_lan","annat_lan"], p=[0.50,0.30,0.20])
  contact_frequency: Poisson(2) per week, clipped [0, 14]
  friendship_origin: choice(["skola","arbete","foreningsliv","online","granne"], p=[0.30,0.25,0.20,0.15,0.10])
  age_at_formation: Normal(25, 10) clipped [10, 70]

Covariate effects:
  geographic_annat_lan: log-HR = 0.45
  contact_frequency: log-HR = -0.15 per contact/week
  origin_foreningsliv: log-HR = -0.20 (protective)
  age_at_formation: log-HR = -0.02 per year

Competing risks: distance_drift 0.50, conflict 0.20, life_transition 0.30
Censoring rate: approximately 50%

Output columns: subject_id, relationship_type (vanskap), start_date, end_date,
  event_observed, event_type, duration_months, geographic_proximity,
  contact_frequency, friendship_origin, age_at_formation

TRUE PARAMETER STORAGE (F1 FIX):
After defining the log-HR values above, write them to config/true_parameters.json:
{
  "romantisk": {
    "age_at_marriage": -0.058,
    "education_mismatch": 0.22,
    "has_children": -0.15,
    "same_sex_couple": 0.34,
    "foreign_born_either": 0.18,
    "region_storstadsomrade": -0.10,
    "marriage_order_2plus": 0.40
  },
  "arbetsplats": {
    "sector_privat": 0.35,
    "age_at_start": -0.03,
    "education_hogskola": -0.20,
    "company_storforetag": -0.15,
    "foreign_born": 0.12,
    "contract_visstid": 0.50
  },
  "vanskap": {
    "geographic_annat_lan": 0.45,
    "contact_frequency": -0.15,
    "origin_foreningsliv": -0.20,
    "age_at_formation": -0.02
  }
}

MULTI-SEED SENSITIVITY (F6 FIX):
Implement run_sensitivity(seeds=[42, 123, 456, 789, 2026]):
  For each seed, call generate_all_datasets(seed=seed)
  Compute per domain: median_duration, event_rate, mean_age
  Save summary to data/simulated/sensitivity_summary.csv
  Columns: seed, domain, median_duration, event_rate, mean_age

UTILITY:
generate_all_datasets(seed=42) -> dict:
  (Implementation: `DEFAULT_SIM_N = 10_000` in `simulate_swedish.py` — same value for all domains.)
  Calls simulate_romantic(n=10_000, seed=seed),
        simulate_workplace(n=10_000, seed=seed),
        simulate_friendships(n=10_000, seed=seed)
  Saves to data/simulated/romantic.csv, workplace.csv, friendships.csv
  Returns {"romantisk": df_romantic, "arbetsplats": df_workplace, "vanskap": df_friendships}

__main__ block: call generate_all_datasets(), run_sensitivity(), print summary per domain.

Commit: "feat: simulation engine with conditional covariates (F4), true params (F1), multi-seed (F6)"
```

**VERIFICATION GATE — Task 1.3:**
- [ ] Exactly 3 CSV files in data/simulated/: romantic.csv, workplace.csv, friendships.csv
- [ ] config/true_parameters.json populated with log-HR values for all 3 domains
- [ ] Emigration proportion for aktenskap is approximately 0.04 (not 0.10)
- [ ] Emigration proportion for samboskap is approximately 0.08-0.10 (not 0.15)
- [ ] Workplace event_type includes foraldraledighet and visstid_utgang
- [ ] contract_type covariate exists in workplace.csv with values tillsvidare/visstid
- [ ] config/true_parameters.json arbetsplats section includes contract_visstid: 0.50
- [ ] data/simulated/sensitivity_summary.csv exists with 5 seeds x 3 domains = 15 rows
- [ ] `python -c "import pandas as pd; df=pd.read_csv('data/simulated/romantic.csv'); print(df[['age_at_marriage','education_level']].corr())"` shows non-zero correlation
- [ ] relationship_type values in romantic.csv are only: romantisk_aktenskap, romantisk_samboskap
- [ ] relationship_type in workplace.csv is only: arbetsplats
- [ ] relationship_type in friendships.csv is only: vanskap
- [ ] Event rates: romantic ~45-55%, workplace ~47-57%, friendships ~45-55%
- [ ] Median durations: romantic ~80-140 months, workplace ~36-60 months, friendships ~48-84 months
- [ ] Re-running with seed=42 produces identical output (check first 5 rows)
- [ ] No allsvenskan/team/lagmedlemskap code anywhere

---

### Task 1.4 — Dataset Loader and Feature Engineering

**Tool:** the assistant x1 | **Duration:** 45 min | **Dependencies:** Task 1.3

**PROMPT:**

```
In survival-analysis-dashboard-sweden, implement scripts/loader.py and scripts/features.py.

IMPORTANT: This project has 3 domains only: romantisk, arbetsplats, vanskap.
The relationship_type values are: romantisk_aktenskap, romantisk_samboskap, arbetsplats, vanskap.
There is NO allsvenskan source. Source options are: "simulated" and "scb_aggregate" only.

loader.py must implement:

1. load_dataset(source: str, relationship_type: str) -> pd.DataFrame
   - source accepts: "simulated", "scb_aggregate"
   - relationship_type accepts: "romantisk", "arbetsplats", "vanskap", or "all"
   - If "romantisk": loads data/simulated/romantic.csv (contains both aktenskap and samboskap)
   - If "arbetsplats": loads data/simulated/workplace.csv
   - If "vanskap": loads data/simulated/friendships.csv
   - If "all": loads all 3 and concatenates
   - Validates columns against config/schema.yaml
   - Raises ValueError with clear message if file not found (suggest running simulate_swedish.py first)
   - Returns clean DataFrame

2. load_all_domains() -> pd.DataFrame
   - Calls load_dataset("simulated", "all")
   - Returns concatenated DataFrame with relationship_type column
   - The returned DataFrame has exactly 4 unique relationship_type values:
     romantisk_aktenskap, romantisk_samboskap, arbetsplats, vanskap

3. load_scb_aggregates() -> dict[str, pd.DataFrame]
   - Loads all CSV files from data/raw/ that start with "scb_"
   - Returns dict mapping filename (without path/extension) to DataFrame
   - Used by the SCB overlay dashboard page

features.py must implement:

1. engineer_features(df: pd.DataFrame, normalize: bool = False) -> tuple[pd.DataFrame, list[str]]
   - Computes duration_months from start_date and end_date if not already present
   - Creates binary dummy variables for categorical covariates
   - Standardizes numeric covariates (z-score: subtract mean, divide by std) ONLY when normalize=True.
     Default normalize=False: Cox PH is scale-invariant, so z-score normalization is unnecessary and omitted by default.
     Set normalize=True for parametric or regularized models when scaling is needed.
   - Docstring must state: normalize is for parametric/regularized models; Cox omits normalization by default.
   - Creates interaction terms: age x education_level, sector x foreign_born (where applicable)
   - Handles missing values: impute median for numeric, mode for categorical
   - Returns (enriched_df, feature_names_list)

2. prepare_survival_data(df: pd.DataFrame, relationship_type: str) -> tuple[np.ndarray, np.ndarray, pd.DataFrame]
   - Filters df to the specified relationship_type
   - Returns (T, E, X):
     T = duration_months array
     E = event_observed array
     X = covariate DataFrame (only numeric/dummy columns, no IDs or dates)

3. prepare_competing_risks(df: pd.DataFrame, relationship_type: str) -> pd.DataFrame
   - Filters to specified type
   - Encodes event_type as integers: 0 = censored, 1 = first cause, 2 = second cause, etc.
   - Returns DataFrame with duration_months, event_code, and covariates

Add type hints and docstrings to all functions.
Commit: "feat: dataset loader (3 domains) and feature engineering"
```

**VERIFICATION GATE — Task 1.4:**
- [ ] `load_all_domains()` returns DataFrame with exactly 4 unique relationship_type values
- [ ] `load_dataset("simulated", "romantisk")` loads romantic.csv successfully
- [ ] `load_dataset("simulated", "nonexistent")` raises ValueError with helpful message
- [ ] `engineer_features(df)` returns DataFrame with more columns than input (dummies added)
- [ ] Default `engineer_features(df)` leaves continuous covariates on raw scale (no z-score unless normalize=True)
- [ ] `prepare_survival_data(df, "arbetsplats")` returns tuple of (T, E, X) with T.shape == E.shape
- [ ] No NaN values in output of engineer_features()
- [ ] No reference to "allsvenskan" in either file

---

### Task 1.5 — PROJECT_MAP Update

**Tool:** the assistant x1 | **Duration:** 15 min | **Dependencies:** All Day 1 tasks

**PROMPT:**

```
Update PROJECT_MAP.md to reflect the actual state after Day 1.

Mermaid diagram must show 3 data sources (SCB API, simulation engine for 3 domains, no Allsvenskan), processing layer (loader, features), modeling layer (stubs), dashboard layer (8+1 pages, stubs), config layer.

Add status table: each file with [DONE] or [STUB].

Commit: "docs: update PROJECT_MAP after Day 1"
```

---

## Day 2: Modeling and Dashboard Core

---

### Task 2.1 — Survival Models with Diagnostics

**Tool:** the assistant x1 | **Duration:** 90 min | **Dependencies:** Tasks 1.3, 1.4
**Flaw fixes:** F1 (validation), F2 (PH diagnostics), F3 (conditional survival)

**PROMPT:**

```
In survival-analysis-dashboard-sweden, implement models/survival_models.py.

REFERENCE: SA Reference v4.0 Section 4 for complete function specifications.

This module implements 11 functions. The project has 3 domains: romantisk, arbetsplats, vanskap.

IMPORTS NEEDED:
import numpy as np
import pandas as pd
import json
from pathlib import Path
from lifelines import KaplanMeierFitter, CoxPHFitter, NelsonAalenFitter
from lifelines.statistics import logrank_test

FUNCTION 1: fit_kaplan_meier(T, E, label=None) -> KaplanMeierFitter
  Fits KM on duration array T with event indicators E.
  Handles edge cases: empty T, all censored (E all 0), all events (E all 1).
  Returns fitted KMF.

FUNCTION 2: fit_kaplan_meier_by_group(df, duration_col, event_col, group_col) -> dict[str, KaplanMeierFitter]
  Fits separate KM for each unique value in group_col.
  Returns dict mapping group name to fitted KMF.

FUNCTION 3: fit_cox_ph(df, duration_col, event_col, covariate_cols) -> CoxPHFitter
  Fits Cox PH model. Prints concordance index.
  covariate_cols is a list of column names (must be numeric or dummy-encoded).
  Returns fitted CoxPHFitter.

FUNCTION 4: compute_hazard_ratios(cox_model) -> pd.DataFrame
  Extracts from cox_model.summary_:
  Returns DataFrame with columns: covariate, hazard_ratio, ci_lower, ci_upper, p_value, log_hr
  Sorted by absolute log_hr descending.

FUNCTION 5: predict_survival_curve(cox_model, covariate_dict) -> pd.DataFrame
  Creates a single-row DataFrame from covariate_dict.
  Calls cox_model.predict_survival_function() and predict_percentile() etc.
  Returns DataFrame: [time, survival_probability, ci_lower, ci_upper]

FUNCTION 6: run_log_rank_test(df, duration_col, event_col, group_col) -> dict
  Groups df by group_col (must have exactly 2 groups, or iterate pairwise).
  Returns {"test_statistic": float, "p_value": float, "interpretation": str}
  Interpretation in Swedish: "Statistiskt signifikant skillnad (p < 0.05)" or "Ingen signifikant skillnad"

FUNCTION 7: fit_all_domains(datasets_dict) -> dict
  Takes dict from loader.load_all_domains() grouped by domain.
  For each of the 3 domains: fits KM, fits Cox, runs PH check, runs validation.
  Returns nested dict: {domain: {"km": fitted_km, "cox": fitted_cox, "hr": hr_df, "ph": ph_results, "validation": validation_df}}

FUNCTION 8: check_and_handle_ph_violation(cox_model, df, duration_col, event_col, covariate_cols) -> dict [F2 FIX]
  Runs cox_model.check_assumptions(p_value_threshold=0.05, show_plots=False).
  Captures results. For each covariate, records: name, test p-value, violated (bool).
  If any violation:
    a) Fits stratified Cox using the MOST violated covariate as strata
    b) Fits piecewise Cox by splitting into 3 intervals: [0,36), [36,120), [120+) months
       For each interval, fit separate CoxPHFitter on that time window
  Returns {
    "ph_test_results": DataFrame [covariate, p_value, violated],
    "any_violation": bool,
    "stratified_model": CoxPHFitter or None,
    "piecewise_models": list[CoxPHFitter] or None (length 3),
    "recommendation": str (e.g., "PH violated for marriage_order_2plus. Using stratified model.")
  }

FUNCTION 9: predict_conditional_survival(cox_model, covariate_dict, already_survived_months, horizon_months=12) -> dict [F3 FIX]
  THIS IS THE MOST IMPORTANT FUNCTION. It powers the Min Relation personal calculator.
  
  Computes P(T > t+s | T > t) = S(t+s) / S(t)
  where t = already_survived_months, s varies from 0 to some max horizon.
  
  Steps:
  1. Create covariate row from covariate_dict
  2. Get full survival function from cox_model.predict_survival_function(covariate_row)
  3. Evaluate S(t) = survival function at already_survived_months
  4. For a range of future times s = [0, 6, 12, 24, 36, 60, 120, 180, 240]:
     Compute S(t+s) / S(t)
  5. Handle edge case: if S(t) < 0.001, cap conditional probability at 0.99
     (relationship has survived far beyond median, remaining risk is very low)
  6. Compute confidence intervals by applying the same ratio to the CI bounds
  
  Returns {
    "conditional_probability": float (at horizon_months),
    "ci_lower": float,
    "ci_upper": float,
    "survival_curve_conditional": pd.DataFrame with columns
      [months_from_now, probability, ci_lower, ci_upper],
    "milestones": {6: prob, 12: prob, 36: prob, 60: prob, 120: prob}
  }

FUNCTION 10: validate_against_truth(fitted_cox_models_dict) -> pd.DataFrame [F1 FIX]
  Loads config/true_parameters.json.
  For each domain in ["romantisk", "arbetsplats", "vanskap"]:
    Gets the fitted Cox model from fitted_cox_models_dict
    For each covariate in the true_parameters:
      Extracts estimated log-HR and 95% CI from the Cox summary
      Computes: abs_error = |estimated - true|
      Checks: truth_in_ci = (true >= ci_lower) and (true <= ci_upper)
  Returns DataFrame: [domain, covariate, true_log_hr, estimated_log_hr,
    estimated_ci_lower, estimated_ci_upper, abs_error, truth_in_ci]

FUNCTION 11: (utility) get_domain_covariates(domain: str) -> list[str]
  Returns the list of covariate column names for the specified domain.
  romantisk: ["age_at_marriage", "education_mismatch", "has_children", "same_sex_couple", "foreign_born_either", "region_storstadsomrade", "marriage_order_2plus"]
  arbetsplats: ["sector_privat", "age_at_start", "education_hogskola", "company_storforetag", "foreign_born", "contract_visstid"]
  vanskap: ["geographic_annat_lan", "contact_frequency", "origin_foreningsliv", "age_at_formation"]
  NOTE: arbetsplats has 6 covariates (dummy-encoded names after feature engineering). These must match exactly what features.py produces.

Add a __main__ block that:
  from scripts.loader import load_all_domains
  from scripts.features import engineer_features, prepare_survival_data
  Loads data, engineers features, fits all domains, prints:
    Concordance index per domain
    Top 3 hazard ratios per domain
    PH violation status per domain
    Validation summary (% of true params within CI)

Commit: "feat: survival models with PH diagnostics (F2), conditional survival (F3), validation (F1)"
```

**VERIFICATION GATE — Task 2.1:**
- [ ] All 3 domains fit KM without errors
- [ ] All 3 domains fit Cox PH and print concordance index > 0.55
- [ ] check_and_handle_ph_violation runs and returns valid dict structure
- [ ] predict_conditional_survival(model, covs, 60, 12) returns probability in [0, 1]
- [ ] predict_conditional_survival differs from predict_survival_curve (conditional != unconditional)
- [ ] predict_conditional_survival(model, covs, 360, 12) does NOT return NaN (edge case: 30yr marriage)
- [ ] validate_against_truth returns DataFrame where >= 80% of truth_in_ci is True
- [ ] get_domain_covariates("romantisk") returns exactly 7 covariate names
- [ ] get_domain_covariates("arbetsplats") returns exactly 6 covariate names
- [ ] No reference to allsvenskan in the file

---

### Task 2.2 — Competing Risks Module

**Tool:** the assistant x1 | **Duration:** 60 min | **Dependencies:** Task 2.1

**PROMPT:**

```
In survival-analysis-dashboard-sweden, implement models/competing_risks.py.

3 domains. Competing risk event types per domain:
  romantisk_aktenskap: skilsmassa, dodsfall, emigration
  romantisk_samboskap: separation, converted_to_marriage, emigration
  arbetsplats: egen_uppsagning, arbetsgivare_uppsagning, pension, sjukskrivning, foraldraledighet, visstid_utgang
  vanskap: distance_drift, conflict, life_transition

IMPORTS:
import numpy as np
import pandas as pd
from lifelines import KaplanMeierFitter, CoxPHFitter

FUNCTION 1: compute_cumulative_incidence(df, duration_col, event_type_col, cause_of_interest, competing_causes) -> pd.DataFrame
  Computes CIF using Aalen-Johansen estimator.
  If lifelines does not support CIF natively, implement from first principles:
    1. Compute overall survival S(t) using KM treating ALL events as events
    2. Compute cause-specific hazard h_k(t) for cause_of_interest
    3. CIF_k(t) = sum over t_i <= t of [h_k(t_i) * S(t_i-1)]
  Returns DataFrame: [time, cumulative_incidence, ci_lower, ci_upper]
  Handle sparse causes gracefully (if < 10 events, warn but do not crash).

FUNCTION 2: compute_all_cifs(df, duration_col, event_type_col) -> dict[str, pd.DataFrame]
  For each unique non-censored event_type, computes CIF.
  Returns dict mapping event_type string to CIF DataFrame.
  Used for stacked area chart in dashboard.

FUNCTION 3: fit_cause_specific_cox(df, duration_col, event_type_col, covariate_cols, cause) -> CoxPHFitter
  Treats only the specified cause as events.
  All other event types AND censored observations are treated as censored (event=0).
  Fits and returns CoxPHFitter.

FUNCTION 4: compare_competing_risks_by_group(df, duration_col, event_type_col, group_col) -> dict
  For each group, computes all CIFs.
  Returns nested dict: {group_value: {event_type: CIF_DataFrame}}

Add docstrings explaining:
  - Why standard KM overestimates event probabilities when competing risks exist
    (KM treats competing events as censored, inflating the apparent rate of each cause)
  - The difference between cause-specific hazard (rate of cause k among those still at risk)
    and subdistribution hazard (Fine-Gray model, rate of cause k accounting for competing events)
  - When to use each approach

Commit: "feat: competing risks with CIF estimation for 3 domains"
```

**VERIFICATION GATE — Task 2.2:**
- [ ] compute_all_cifs returns dict with correct event types per domain (arbetsplats includes six causes: egen_uppsagning, arbetsgivare_uppsagning, pension, sjukskrivning, foraldraledighet, visstid_utgang)
- [ ] CIF values are in [0, 1] and sum to <= 1.0 across all causes at any time point
- [ ] fit_cause_specific_cox works for at least the top 2 causes per domain
- [ ] Docstrings explain KM overestimation in competing risks context

---

### Task 2.3 — Streamlit Skeleton with Theme Toggle

**Tool:** IDE x1 | **Duration:** 50 min | **Dependencies:** Task 1.1 | **Parallel with:** Tasks 2.1, 2.2

**PROMPT:**

```
In survival-analysis-dashboard-sweden, implement the Streamlit app skeleton with working theme toggle.

CRITICAL: The theme toggle must work BEFORE any page content renders.

dashboard/app.py must:
1. Add project root to sys.path:
   import sys
   from pathlib import Path
   sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

2. Import and apply theme FIRST:
   from dashboard.components.theme import render_theme_toggle, apply_theme
   import streamlit as st
   st.set_page_config(page_title="Overlevnadsanalys | Svenska Relationer", layout="wide", page_icon="📊")
   theme = render_theme_toggle()
   apply_theme(theme)

3. Implement sidebar navigation to 9 pages:
   Page files are in dashboard/pages/:
     overview.py, min_relation.py, survival_curves.py, hazard_rates.py,
     competing_risks.py, subgroup_comparison.py, model_validation.py,
     scb_overlay.py, advanced_explorer.py

4. Use st.sidebar.radio or manual page routing:
   pages = {
     "Oversikt": "overview",
     "Min Relation": "min_relation",
     "Overlevnadskurvor": "survival_curves",
     "Riskfunktioner": "hazard_rates",
     "Konkurrerande Risker": "competing_risks",
     "Undergruppsjamforelse": "subgroup_comparison",
     "Modellvalidering": "model_validation",
     "SCB Aggregatdata": "scb_overlay",
     "Avancerad Analys": "advanced_explorer",
   }

5. Each page module must have a render() function that app.py calls.

For EVERY page stub in dashboard/pages/, the stub must:
1. Start with sys.path insert (same as app.py)
2. Import theme functions:
   from dashboard.components.theme import render_theme_toggle, apply_theme, get_plotly_template, get_color
3. Define a render() function that:
   a) Gets theme: theme = render_theme_toggle(); apply_theme(theme)
   b) Shows page title with st.title("Swedish Page Name")
   c) Shows placeholder: st.info("Denna sida ar under utveckling.")
4. NO hardcoded hex colors. All colors via get_color(token, theme).

Test: run `streamlit run dashboard/app.py`, verify:
  - All 9 pages navigable from sidebar
  - Theme toggle button visible in sidebar (label: "Morkt lage")
  - Pressing toggle switches background from white to dark (#0E1117)
  - Pressing again switches back
  - Navigate to 3 different pages with dark theme active — it persists
```

**VERIFICATION GATE — Task 2.3:**
- [ ] `streamlit run dashboard/app.py` launches without errors
- [ ] Theme toggle button visible in sidebar labeled "Morkt lage"
- [ ] Pressing toggle changes page background to #0E1117
- [ ] Pressing again changes back to white
- [ ] Theme persists across page navigation (check at least 3 pages)
- [ ] All 9 page stubs load without errors in both themes
- [ ] Sidebar background changes with theme (light: #F0F4F8, dark: #161B22)
- [ ] `grep -rn "\"#" dashboard/pages/ --include="*.py"` shows NO hardcoded hex (only theme function calls)

---

### Task 2.4 — Survival Curves and Hazard Rate Views

**Tool:** IDE x1 | **Duration:** 80 min | **Dependencies:** Tasks 2.1, 2.3

**PROMPT:**

```
In survival-analysis-dashboard-sweden, implement dashboard/pages/survival_curves.py and dashboard/pages/hazard_rates.py.

Both files must start with:
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import streamlit as st
import plotly.graph_objects as go
from dashboard.components.theme import render_theme_toggle, apply_theme, get_plotly_template, get_color
from scripts.loader import load_all_domains
from scripts.features import prepare_survival_data
from models.survival_models import fit_kaplan_meier_by_group, check_and_handle_ph_violation, fit_cox_ph
from config.theme_tokens import TOKENS

survival_curves.py render() function:
1. Theme setup at top: theme = render_theme_toggle(); apply_theme(theme)
2. st.title("Overlevnadskurvor")
3. Load data: df = load_all_domains() (cached with @st.cache_data)
4. st.multiselect for choosing domains to display (default: all 3)
5. Fit KM curves per selected domain using fit_kaplan_meier_by_group
6. Create Plotly figure:
   - One KM curve per domain, colored using get_color("romantic", theme), get_color("workplace", theme), get_color("friendship", theme)
   - 95% CI bands as semi-transparent fill: opacity 0.08 in light, 0.12 in dark
   - CI bands are MANDATORY, always visible, NOT toggleable
   - X-axis: "Tid (manader)"
   - Y-axis: "Overlevnadssannolikhet"
   - Apply get_plotly_template(theme) via fig.update_layout(**get_plotly_template(theme))
7. st.plotly_chart(fig, use_container_width=True)
8. Summary table below chart:
   Domain | Median overlevnad (man) | 1 ar (%) | 5 ar (%) | Handelserat (%)
9. st.expander("Diagnostik"): show PH test results from check_and_handle_ph_violation
   If violated: "Obs: Proportional hazards-antagandet ar brutet for [covariate]."
10. All labels in Swedish.

hazard_rates.py render() function:
1. Same theme setup
2. st.title("Riskfunktioner")
3. Load data, fit NelsonAalenFitter per domain
4. st.slider("Bandbredd", 1.0, 20.0, 5.0) for kernel smoothing bandwidth
5. Plotly figure with smoothed hazard curves per domain
   - Y-axis: "Riskfunktion h(t)"
   - X-axis: "Tid (manader)"
   - Apply theme template
6. When PH is violated for a domain, show BOTH:
   - Smoothed Nelson-Aalen curve (continuous)
   - Piecewise step function overlay (from piecewise Cox intervals)
7. Add annotation markers for peak risk periods:
   - "Vanligaste skilsmassoperioden" at peak romantic hazard
   - "Provanstallningsperiod" at early workplace peak (0-12 months)
8. All Swedish labels.

Cache data loading with @st.cache_data. Cache model fitting with @st.cache_resource.
```

**VERIFICATION GATE — Task 2.4:**
- [ ] Survival curves render for all 3 domains with visible CI bands
- [ ] CI bands are always visible (no toggle to hide them)
- [ ] Multiselect allows showing 1, 2, or 3 domains
- [ ] Toggle to dark: chart background becomes #0E1117, grid becomes #2D3748
- [ ] Domain colors change appropriately in dark mode
- [ ] Hazard rate bandwidth slider works
- [ ] PH violation annotation visible for romantic domain
- [ ] All axis labels are in Swedish

---

### Task 2.5 — Min Relation Personal Calculator

**Tool:** IDE x1 + assistant x1 | **Duration:** 90 min | **Dependencies:** Tasks 2.1, 2.3
**This is the FLAGSHIP FEATURE.**

**PROMPT:**

```
In survival-analysis-dashboard-sweden, implement dashboard/pages/min_relation.py.

REFERENCE: SA Reference v4.0 Sections 4.2 (conditional survival), 5 (flaws F3, F5, F7), 6.7 (feedback loop bias).

File must start with:
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import streamlit as st
import plotly.graph_objects as go
import numpy as np
from dashboard.components.theme import render_theme_toggle, apply_theme, get_plotly_template, get_color
from models.survival_models import predict_conditional_survival, compute_hazard_ratios, fit_cox_ph
from scripts.loader import load_dataset
from scripts.features import engineer_features, prepare_survival_data
from config.theme_tokens import TOKENS

def render():
    theme = render_theme_toggle()
    apply_theme(theme)

    st.title("Min Relation")
    st.caption("Berakna sannolikheten att din relation varar")

    # Disclaimer
    st.info("Detta ar en statistisk uppskattning baserad pa simulerade svenska populationsdata. Varje relation ar unik och kan inte reduceras till en siffra.")

    # ============ STEP 1: Domain Selection ============
    st.subheader("Steg 1: Valj relationstyp")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        romantic_selected = st.button("Romantisk relation", use_container_width=True, key="btn_romantic")
    with col2:
        workplace_selected = st.button("Arbetsplats", use_container_width=True, key="btn_workplace")
    with col3:
        friendship_selected = st.button("Vanskap", use_container_width=True, key="btn_friendship")
    
    # Track selection in session state
    if romantic_selected: st.session_state.min_rel_domain = "romantisk"
    if workplace_selected: st.session_state.min_rel_domain = "arbetsplats"
    if friendship_selected: st.session_state.min_rel_domain = "vanskap"
    
    if "min_rel_domain" not in st.session_state:
        st.info("Valj en relationstyp ovan.")
        return
    
    domain = st.session_state.min_rel_domain

    # ============ STEP 2: Domain-Specific Questions ============
    st.subheader("Steg 2: Beskriv din relation")
    
    user_inputs = {}
    
    if domain == "romantisk":
        user_inputs["subtype"] = st.radio("Ar ni gifta eller sambor?", ["Gifta (aktenskap)", "Sambor (samboskap)"])
        user_inputs["already_months"] = st.slider("Hur lange har ni varit tillsammans? (manader)", 0, 480, 60, help="Visas som ar och manader nedan")
        years = user_inputs["already_months"] // 12
        months_remaining = user_inputs["already_months"] % 12
        st.caption(f"= {years} ar och {months_remaining} manader")
        user_inputs["age"] = st.slider("Hur gammal var du nar relationen borjade?", 20, 60, 32)
        user_inputs["edu_match"] = st.radio("Har ni liknande utbildningsniva?", ["Ja", "Nej"])
        user_inputs["children"] = st.radio("Har ni barn tillsammans?", ["Ja", "Nej"])
        user_inputs["region"] = st.selectbox("Bor ni i...", ["Storstadsomrade", "Storre stad", "Landsbygd"])
        user_inputs["first"] = st.radio("Ar det ditt forsta aktenskap/samboskap?", ["Ja", "Nej"])
    
    elif domain == "arbetsplats":
        user_inputs["already_months"] = st.slider("Hur lange har du jobbat har? (manader)", 0, 480, 24)
        years = user_inputs["already_months"] // 12
        months_remaining = user_inputs["already_months"] % 12
        st.caption(f"= {years} ar och {months_remaining} manader")
        user_inputs["sector"] = st.radio("Sektor", ["Offentlig", "Privat"])
        user_inputs["industry"] = st.selectbox("Bransch", ["Tillverkning", "Handel", "IT/Telekom", "Vard/Omsorg", "Utbildning", "Offentlig forvaltning", "Finans", "Bygg"])
        user_inputs["company_size"] = st.radio("Foretagsstorlek", ["Litet (1-49)", "Medelstort (50-249)", "Stort (250+)"])
        user_inputs["age_start"] = st.slider("Hur gammal var du nar du borjade?", 18, 65, 30)
        user_inputs["contract"] = st.radio(
            "Har du en tillsvidareanstallning eller visstidsanstallning?",
            ["Tillsvidare (fast)", "Visstid (tidsbegransad)"])
    
    elif domain == "vanskap":
        user_inputs["already_months"] = st.slider("Hur lange har ni varit vanner? (manader)", 0, 480, 36)
        years = user_inputs["already_months"] // 12
        months_remaining = user_inputs["already_months"] % 12
        st.caption(f"= {years} ar och {months_remaining} manader")
        user_inputs["frequency"] = st.selectbox("Hur ofta ses ni?", ["Dagligen", "Varje vecka", "Varje manad", "Sallan"])
        user_inputs["origin"] = st.selectbox("Hur blev ni vanner?", ["Skola", "Arbete", "Forening/klubb", "Online", "Granne"])
        user_inputs["same_city"] = st.radio("Bor ni i samma stad?", ["Ja", "Nej"])

    # ============ STEP 3: Compute and Display Results ============
    if st.button("Berakna", type="primary", use_container_width=True):
        # Map user inputs to Cox model covariates (user never sees variable names)
        covariate_dict = _map_inputs_to_covariates(domain, user_inputs)
        
        # Load domain data and fit model (cached)
        cox_model = _get_fitted_model(domain)
        
        # CONDITIONAL SURVIVAL (F3 fix) — this is the critical computation
        result = predict_conditional_survival(
            cox_model=cox_model,
            covariate_dict=covariate_dict,
            already_survived_months=user_inputs["already_months"],
            horizon_months=12
        )
        
        # RESULT: Big number with CI (F5 fix)
        prob = result["conditional_probability"]
        ci_lo = result["ci_lower"]
        ci_hi = result["ci_upper"]
        
        color = get_color("success_text", theme) if prob > 0.7 else (get_color("danger_text", theme) if prob < 0.4 else get_color("text_primary", theme))
        
        st.markdown(f"""
        <div style="text-align:center; padding:20px; background:{get_color('bg_tertiary', theme)}; border-radius:12px; margin:16px 0;">
            <p style="color:{get_color('text_secondary', theme)}; margin:0 0 4px;">Sannolikhet att relationen varar minst 12 manader till:</p>
            <p style="font-size:42px; font-weight:500; color:{color}; margin:0;">{prob:.0%}</p>
            <p style="color:{get_color('text_secondary', theme)}; font-size:13px;">(95% konfidensintervall: {ci_lo:.0%} — {ci_hi:.0%})</p>
            <p style="color:{get_color('text_tertiary', theme)}; font-size:12px; margin-top:8px;">Villkorat pa att relationen redan har varat {user_inputs['already_months']} manader</p>
        </div>
        """, unsafe_allow_html=True)
        
        # SURVIVAL CURVE: Personal vs population
        curve_df = result["survival_curve_conditional"]
        pop_km = _get_population_km(domain)
        
        fig = go.Figure()
        # Population average (gray dashed)
        fig.add_trace(go.Scatter(x=pop_km["time"], y=pop_km["survival"], mode="lines", name="Populationsgenomsnitt", line=dict(color=get_color("text_tertiary", theme), dash="dash")))
        # Personal curve (accent solid)
        accent = get_color("accent", theme)
        fig.add_trace(go.Scatter(x=curve_df["months_from_now"], y=curve_df["probability"], mode="lines", name="Din relation", line=dict(color=accent, width=2.5)))
        # CI band
        ci_opacity = 0.12 if theme == "dark" else 0.08
        fig.add_trace(go.Scatter(x=list(curve_df["months_from_now"])+list(curve_df["months_from_now"][::-1]), y=list(curve_df["ci_upper"])+list(curve_df["ci_lower"][::-1]), fill="toself", fillcolor=f"rgba({int(accent[1:3],16)},{int(accent[3:5],16)},{int(accent[5:7],16)},{ci_opacity})", line=dict(color="rgba(0,0,0,0)"), name="95% KI", showlegend=True))
        # "Du ar har" vertical line
        fig.add_vline(x=0, line_dash="dot", line_color=get_color("text_secondary", theme), annotation_text="Du ar har")
        fig.update_layout(**get_plotly_template(theme), xaxis_title="Manader fran nu", yaxis_title="Sannolikhet", yaxis_range=[0, 1.05])
        st.plotly_chart(fig, use_container_width=True)
        
        # RISK FACTOR BREAKDOWN
        st.subheader("Vad paverkar mest?")
        hr_df = compute_hazard_ratios(cox_model)
        for _, row in hr_df.iterrows():
            # Map covariate names back to Swedish labels
            label = _covariate_to_swedish(row["covariate"])
            hr = row["hazard_ratio"]
            if hr < 1:
                st.markdown(f"**{label}** — <span style='color:{get_color(\"success_text\", theme)}'>Skyddande (HR: {hr:.2f})</span>", unsafe_allow_html=True)
            else:
                st.markdown(f"**{label}** — <span style='color:{get_color(\"danger_text\", theme)}'>Riskfaktor (HR: {hr:.2f})</span>", unsafe_allow_html=True)
        
        # MILESTONES TABLE
        st.subheader("Tidshorisonter")
        milestones = result["milestones"]
        milestone_data = []
        for horizon, prob_val in milestones.items():
            milestone_data.append({"Tidshorisont": f"{horizon} manader", "Sannolikhet": f"{prob_val:.0%}"})
        st.table(milestone_data)
        
        # WHAT-IF SCENARIOS
        with st.expander("Vad hander om...?"):
            st.caption("Klicka for att se hur forandringar paverkar sannolikheten")
            # Implement 2-3 what-if toggles that modify covariate_dict and recompute
            # Show delta: "+8 procentenheter" or "-12 procentenheter"
        
        # METHODOLOGY
        with st.expander("Hur beraknas detta?"):
            st.markdown("Vi anvander en Cox proportional hazards-modell kalibrerad mot SCB:s officiella statistik. Sannolikheten ar **villkorad** pa att er relation redan har varat den tid du angav.")
        
        # FEEDBACK LOOP CAVEAT (F7 fix — the TikTok problem)
        st.caption("*Obs: Modellen tar inte hansyn till sannolikheten att din partner hittar denna kalkylator och att det paverkar er relation. Vissa saker ligger bortom statistikens rackvidd.*")

# Helper functions (define outside render):
def _map_inputs_to_covariates(domain, inputs):
    """Map Swedish UI answers to Cox model covariate names."""
    # Must return a dict with keys matching get_domain_covariates(domain)
    # from models/survival_models.py
    if domain == "romantisk":
        return {
            "age_at_marriage": inputs["age"],
            "education_mismatch": 1 if inputs["edu_match"] == "Nej" else 0,
            "has_children": 1 if inputs["children"] == "Ja" else 0,
            "same_sex_couple": 0,  # not asked in form, default to 0
            "foreign_born_either": 0,  # not asked, default
            "region_storstadsomrade": 1 if inputs["region"] == "Storstadsomrade" else 0,
            "marriage_order_2plus": 0 if inputs["first"] == "Ja" else 1,
        }
    elif domain == "arbetsplats":
        return {
            "sector_privat": 1 if inputs["sector"] == "Privat" else 0,
            "age_at_start": inputs["age_start"],
            "education_hogskola": 0,  # simplified
            "company_storforetag": 1 if "Stort" in inputs["company_size"] else 0,
            "foreign_born": 0,
            "contract_visstid": 1 if "Visstid" in inputs["contract"] else 0,
        }
    elif domain == "vanskap":
        freq_map = {"Dagligen": 7, "Varje vecka": 2, "Varje manad": 0.5, "Sallan": 0.1}
        return {
            "geographic_annat_lan": 0 if inputs["same_city"] == "Ja" else 1,
            "contact_frequency": freq_map.get(inputs["frequency"], 2),
            "origin_foreningsliv": 1 if inputs["origin"] == "Forening/klubb" else 0,
            "age_at_formation": 25,  # default, could add to form
        }

@st.cache_resource
def _get_fitted_model(domain):
    """Load data and fit Cox model for the specified domain."""
    from scripts.loader import load_dataset
    from scripts.features import engineer_features, prepare_survival_data
    from models.survival_models import fit_cox_ph, get_domain_covariates
    df = load_dataset("simulated", domain)
    df_eng, _ = engineer_features(df)
    covs = get_domain_covariates(domain)
    return fit_cox_ph(df_eng, "duration_months", "event_observed", covs)

def _covariate_to_swedish(cov_name):
    """Map internal covariate names to Swedish display labels."""
    mapping = {
        "age_at_marriage": "Alder vid giftermalet",
        "education_mismatch": "Olika utbildningsniva",
        "has_children": "Har barn",
        "same_sex_couple": "Samkonat par",
        "foreign_born_either": "Utrikes fodd",
        "region_storstadsomrade": "Storstadsomrade",
        "marriage_order_2plus": "Omgifte",
        "sector_privat": "Privat sektor",
        "age_at_start": "Alder vid anstallning",
        "education_hogskola": "Hogre utbildning",
        "company_storforetag": "Stort foretag",
        "foreign_born": "Utrikes fodd",
        "contract_visstid": "Visstidsanstallning",
        "geographic_annat_lan": "Olika stad",
        "contact_frequency": "Kontaktfrekvens",
        "origin_foreningsliv": "Vanner via forening",
        "age_at_formation": "Alder vid vanskap",
    }
    return mapping.get(cov_name, cov_name)
```

**VERIFICATION GATE — Task 2.5 (CRITICAL):**
- [ ] All 3 domain buttons render and are clickable
- [ ] Clicking "Romantisk relation" shows romantic-specific questions; others hidden
- [ ] Clicking "Arbetsplats" shows workplace-specific questions; others hidden
- [ ] Clicking "Vanskap" shows friendship-specific questions; others hidden
- [ ] "Hur lange" slider is present for EVERY domain (this is the conditioning time)
- [ ] Clicking "Berakna" does NOT crash for any domain
- [ ] Big number shows CI: "XX% (95% KI: XX% — XX%)"
- [ ] Personal survival curve starts at 100% at x=0 (conditional, not unconditional)
- [ ] "Du ar har" vertical line is at x=0
- [ ] Risk factor labels are in Swedish, not variable names
- [ ] Milestones table has at least 5 rows
- [ ] Feedback loop caveat text is present at bottom of results
- [ ] No NaN or infinity for any input combination
- [ ] Edge case: set "Hur lange" to 360 months (30 years), click Berakna — result is plausible, not NaN
- [ ] DARK THEME: toggle to dark, result box background changes
- [ ] DARK THEME: big number text color changes
- [ ] DARK THEME: chart background is #0E1117
- [ ] DARK THEME: risk factor colors use dark theme tokens

---

## Day 3: Polish, Deploy, Document

Remaining tasks (3.1 through 3.6) follow the same pattern. Each prompt is in the SA Reference v4.0.
For brevity, key points:

### Task 3.1 — Competing Risks + Subgroup Views (CU, 90 min)

**PROMPT:**

```
In survival-analysis-dashboard-sweden, implement dashboard/pages/competing_risks.py and dashboard/pages/subgroup_comparison.py.

Both files must start with:
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import streamlit as st
import plotly.graph_objects as go
from dashboard.components.theme import get_color, get_plotly_template, hex_to_rgba
from scripts.loader import load_all_domains
from models.survival_models import _prepare_domain_df, get_domain_covariates

competing_risks.py render() function:
1. theme = st.session_state.get("theme", "light")
2. st.title("Konkurrerande risker")
3. Domain selector: st.selectbox("Valj doman", ["romantisk","arbetsplats","vanskap"])
4. Load data, filter by domain.
5. Import compute_all_cifs from models.competing_risks. Compute CIF for all event types.
6. Create stacked area CIF chart using Plotly (go.Scatter with stackgroup).
   Color each cause differently. Apply get_plotly_template(theme).
7. Display CIF summary table: Orsak | CIF vid 5 ar | CIF vid 10 ar
8. CIF vs KM explanation note (Visual 9):
   st.info("Till skillnad fran en vanlig overlevnadskurva tar denna analys
   hansyn till att relationer kan avslutas av flera olika orsaker. Om vi
   ignorerade konkurrerande orsaker skulle vi overskatta risken for varje
   enskild orsak.")
9. Cause-specific hazard ratio dropdown (Visual 8):
   st.subheader("Riskfaktorer per orsak")
   cause_options = list of event types (excluding "censored")
   selected_cause = st.selectbox("Valj orsak", cause_options)
   Import fit_cause_specific_cox from models.competing_risks.
   Fit cause-specific Cox, extract hazard ratios.
   Display as horizontal bar chart: bars right (red) for HR>1, left (green) for HR<1.
   Each bar labeled with Swedish covariate name and HR value.
   st.caption("Denna analys visar vilka faktorer som okar eller minskar risken
   for just denna specifika orsak, jamfort med alla andra orsaker.")
10. All Swedish labels. Theme aware.

subgroup_comparison.py render() function:
1. theme = st.session_state.get("theme", "light")
2. st.title("Undergruppsjamforelse")
3. Domain-specific grouping variables (Visual 10):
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
     }
   }
4. domain = st.selectbox("Valj doman", ["romantisk","arbetsplats","vanskap"])
5. group_label = st.selectbox("Jamfor efter", list(SUBGROUP_VARS[domain].keys()))
6. group_col = SUBGROUP_VARS[domain][group_label]
7. Filter data by domain, fit KM per group using fit_kaplan_meier_by_group.
8. Overlaid KM curves per subgroup, colored distinctly. CI bands.
9. Below chart: table with "Grupp | N | Median (man) | 95% KI"
10. Import run_log_rank_test. Display:
    "Log-rank p-varde: X.XXXX"
    "Skillnad i median overlevnad: XX manader"
    If p < 0.05: st.success("Statistiskt signifikant skillnad")
    else: st.info("Ingen signifikant skillnad pavisad")
11. All Swedish labels. Theme aware.
```

**VERIFICATION GATE — Task 3.1:**
- [ ] CIF stacked area chart renders for all 3 domains
- [ ] CIF explanation note present
- [ ] Cause-specific HR dropdown shows bar chart per cause
- [ ] Subgroup KM curves render per selected grouping variable
- [ ] Log-rank test p-value displayed
- [ ] All labels Swedish, both themes work

---

### Task 3.2 — Model Validation + SCB Overlay (CU, 90 min)

**PROMPT:**

```
In survival-analysis-dashboard-sweden, implement dashboard/pages/model_validation.py and dashboard/pages/scb_overlay.py.

Both files must start with:
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from dashboard.components.theme import get_color, get_plotly_template, hex_to_rgba

model_validation.py render() function:
1. theme = st.session_state.get("theme", "light")
2. st.title("Modellvalidering")
3. Load data, fit all domains using fit_all_domains.
4. Coverage probability summary (Visual 11):
   Import validate_against_truth. Compute validation_df.
   total = len(validation_df)
   covered = validation_df["truth_in_ci"].sum()
   pct = covered / total * 100
   If pct > 85: st.success(f"Av {total} parametrar faller {covered} ({pct:.0f}%) inom det skattade 95%-konfidensintervallet.")
   elif pct > 70: st.warning(f"Av {total} parametrar faller {covered} ({pct:.0f}%) inom KI. Nagot lagre an forvantat.")
   else: st.error(f"Av {total} parametrar faller bara {covered} ({pct:.0f}%) inom KI. Modellen kan ha systematiska problem.")
5. True vs estimated scatter plot: x=true_log_hr, y=estimated_log_hr, diagonal line.
6. Display validation_df as styled table: green row if truth_in_ci, red if not.
7. Sensitivity strip plot (Visual 12):
   Load data/simulated/sensitivity_summary.csv.
   Create strip/box plot with 3 columns (one per domain).
   Within each: dots per seed showing median_duration.
   Horizontal line at seed=42 value.
   fig.update_layout(title="Stabilitet over 5 simuleringar", yaxis_title="Median varaktighet (manader)")
   st.caption("Varje punkt representerar en oberoende simulering. Smal spridning innebar att resultaten ar stabila.")
8. All Swedish labels. Theme aware.

scb_overlay.py render() function:
1. theme = st.session_state.get("theme", "light")
2. st.title("SCB Aggregatdata")
3. Load SCB data from data/raw/ files.
4. Education distribution comparison (Visual 13):
   Load data/raw/scb_education_levels.csv.
   Aggregate by utbildningsniva, compute proportions for SCB.
   Load simulated data, compute education_level value_counts normalized.
   Map utbildningsniva codes to: ["Grundskola","Gymnasium","Hogskola kort","Hogskola lang"]
   Grouped bar chart: "SCB verklig" vs "Simulerad".
   st.caption("Kalla: SCB Utbildningsregistret (UF0506). Simuleringens utbildningsfordelning kalibrerad mot verkliga svenska proportioner.")
5. Divorce-by-age heatmap (Visual 14):
   Load data/raw/scb_divorce_by_age.csv.
   Pivot: rows=age groups, columns=year, values=count.
   Create Heatmap with colorscale from bg_secondary to accent.
   fig.update_layout(title="Skilsmassor per aldersgrupp och ar", xaxis_title="Ar", yaxis_title="Aldersgrupp")
   st.caption("Morkare farg innebar fler skilsmassor. Aldersgruppen 35-49 ar har konsekvent hogst skilsmassotal.")
6. Display additional SCB charts from marriage_divorce_monthly and marriage_duration CSV files.
7. All Swedish labels. Theme aware.
```

**VERIFICATION GATE — Task 3.2:**
- [ ] Coverage summary shows colored box at top
- [ ] True vs estimated scatter plot renders
- [ ] Sensitivity strip plot shows 5 dots per domain
- [ ] Education grouped bars show SCB vs simulated
- [ ] Divorce heatmap renders with age groups
- [ ] All labels Swedish, both themes work

---

### Task 3.3 — Overview + Advanced Explorer (CU, 80 min)

**PROMPT:**

```
In survival-analysis-dashboard-sweden, implement dashboard/pages/overview.py and dashboard/pages/advanced_explorer.py.

Both files must start with:
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import streamlit as st
import plotly.graph_objects as go
from dashboard.components.theme import get_color, get_plotly_template, hex_to_rgba

overview.py render() function:
1. theme = st.session_state.get("theme", "light")
2. st.title("Oversikt")
3. Metric cards: 3 columns showing key stats per domain (N, median, event rate).
4. Hero chart (Visual 15):
   Load data, fit KM per domain (cached).
   Simple Plotly figure with 3 KM curves, no CI bands (clean landing page).
   Domain colors from theme. Height 300px, compact margins.
   st.plotly_chart(fig, use_container_width=True)
   st.caption("Overlevnadskurvor for tre svenska relationsdomaner. Klicka pa 'Overlevnadskurvor' i menyn for detaljerad analys.")
5. Data scale summary (Visual 16):
   total_n = len(load_all_domains())
   st.markdown(f"Baserat pa **{total_n:,}** simulerade relationer kalibrerade mot SCB:s officiella statistik.")
6. CTA button: "Testa din relation" linking to Min Relation page.
7. All Swedish labels. Theme aware.

advanced_explorer.py render() function (Visual 17):
1. theme = st.session_state.get("theme", "light")
2. st.title("Avancerad Analys")
3. domain = st.selectbox("Valj doman", ["romantisk","arbetsplats","vanskap"])

Section A: Forest Plot
  Load fitted Cox model. Import compute_hazard_ratios.
  Create horizontal forest plot:
    Point (dot) at HR value per covariate.
    Horizontal line from ci_lower to ci_upper.
    Vertical reference line at HR=1.0.
    Green if HR<1, red if HR>1.
    Sort by absolute effect size (largest at top).
    Title: "Riskkvotdiagram (Forest plot)"
  st.expander("Vad visar detta?"): explanation of HR interpretation.

Section B: Schoenfeld Diagnostics
  Import check_and_handle_ph_violation.
  Display ph_test_results as table: Kovariat | Schoenfeld p-varde | Brutet?
  Red row if violated. Warning if any violation.
  Explanation of PH assumption.

Section C: Model Comparison (AIC)
  from lifelines import WeibullAFTFitter, LogNormalAFTFitter, LogLogisticAFTFitter
  Fit each parametric model, extract AIC.
  Bar chart: 3 bars. Highlight lowest (best) in accent color.
  st.caption: "Lagre AIC innebar battre anpassning."

Section D: Raw Covariate Sliders
  For each covariate in get_domain_covariates(domain):
    If numeric: st.slider with domain-appropriate range.
    If binary: st.checkbox.
  Import predict_survival_curve.
  Compute unconditional predicted curve. Display with CI bands.
  st.caption: "Detta ar den ovillkorliga overlevnadskurvan fran tid noll."

4. All Swedish labels. Theme aware.
```

**VERIFICATION GATE — Task 3.3:**
- [ ] Overview hero chart shows 3 clean KM curves
- [ ] Data scale summary shows total N
- [ ] Forest plot renders with HR dots and CI lines
- [ ] Schoenfeld table renders per domain
- [ ] AIC bar chart shows 3 parametric models
- [ ] Raw sliders produce unconditional survival curve
- [ ] Both themes work

---

### Task 3.4 — Swedish UI Polish + Dark Theme QA (CU, 60 min)

**PROMPT:**

```
In survival-analysis-dashboard-sweden, perform final UI polish across all pages.

Export buttons (Visual 18):
On every page with a Plotly chart, enable the modebar download:
  st.plotly_chart(fig, use_container_width=True,
    config={"toImageButtonOptions": {
      "format": "png", "filename": "overlevnadskurva",
      "height": 600, "width": 1000, "scale": 2}})

Loading spinners (Visual 18):
Wrap every model fitting or data loading call in:
  with st.spinner("Beraknar..."):
Domain-specific spinner messages:
  "Anpassar overlevnadsmodell..."
  "Beraknar kumulativa incidenser..."
  "Laddar SCB-data..."
  "Validerar modellparametrar..."

Error states (Visual 18):
At the top of every page that loads data:
  try:
    df = load_all_domains()
  except (FileNotFoundError, ValueError) as e:
    st.error("Simulerad data saknas. Kor forst: python scripts/simulate_swedish.py")
    st.stop()

Data dictionary in sidebar (Visual 19):
In app.py sidebar, after page navigation, add:
  with st.sidebar.expander("Datakatalog"):
    st.markdown("**Relationstyper:** romantisk_aktenskap, romantisk_samboskap, arbetsplats, vanskap")
    st.markdown("**Tidsmatning:** manader fran relationsstart")
    st.markdown("**Handelse:** 1 = relation avslutad, 0 = pagar")
    st.markdown("**Kalla:** Simulerad data kalibrerad mot SCB")

Full localization pass:
  Ensure NO English text visible in the UI.
  Check every st.title, st.subheader, st.caption, button label, axis label.
  Replace any remaining English with Swedish equivalents.

12-point dark theme QA:
  For EVERY page, toggle dark theme and verify:
  1. Background changes to #0E1117
  2. Sidebar background changes to #161B22
  3. Text is readable (light on dark)
  4. Charts have dark background
  5. Chart text is light colored
  6. CI bands visible in dark theme
  7. Badges colors adjust
  8. Tables are readable
  9. Risk bars visible
  10. Buttons are visible
  11. Expanders are readable
  12. No hardcoded hex colors in any page file
```

**VERIFICATION GATE — Task 3.4:**
- [ ] Export button visible on all chart pages
- [ ] Loading spinners appear during model fitting
- [ ] Error state shown when data missing
- [ ] Data dictionary in sidebar expander
- [ ] No English text in UI
- [ ] 12-point dark theme QA passes on all 9 pages

---

### Task 3.5 — Documentation + Testing (CC, 60 min)
Finalize README, METHODOLOGY, data dictionary. Write tests for simulation, models, loader, theme. Mock st.session_state for theme tests.

### Task 3.6 — Deployment (CC, 30 min)
Pin requirements. Verify both themes. Push. Deploy. Tag v1.0.0.

---

## FINAL PROJECT GATE

- [ ] All 9 pages render without errors in LIGHT theme
- [ ] All 9 pages render without errors in DARK theme
- [ ] Theme toggle works on every page and persists across navigation
- [ ] Min Relation uses conditional survival (not unconditional)
- [ ] Min Relation shows CI on every probability
- [ ] Min Relation feedback loop caveat present
- [ ] Model validation shows true vs estimated comparison
- [ ] CI bands visible on all survival curves in both themes
- [ ] All 8 biases documented in METHODOLOGY.md
- [ ] All 8 flaws documented in PRD.md
- [ ] pytest passes with 0 failures
- [ ] PROJECT_MAP.md reflects final architecture
- [ ] No English text visible in Swedish UI
- [ ] No hardcoded hex colors in dashboard/ files (all from theme tokens)
- [ ] No allsvenskan/team membership references in any file
- [ ] `grep -r "allsvenskan\|lagmedlemskap" . --include="*.py"` returns NOTHING
- [ ] App loads in under 5 seconds locally
