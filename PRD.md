# Product Requirements Document — Survival Analysis Dashboard Sweden

## Problem Statement

Understanding relationship durations — whether romantic partnerships, employment, or friendships — is valuable for social science research, policy planning, and personal insight. Sweden's excellent public statistics (SCB) provide a unique opportunity to calibrate survival models against real data. This project builds an interactive dashboard that applies survival analysis methods to three relationship domains using Swedish demographic parameters.

## Scope: Three Domains

### 1. Romantiska relationer (Romantic Relationships)

- **Sub-types:** Aktenskap (marriage) and Samboskap (cohabitation)
- **Data:** Simulated individual-level data calibrated to SCB marriage/divorce statistics
- **Key covariates:** Age at marriage, education level, income ratio, children, same-sex couple status, foreign-born status, region type, marriage order
- **Hazard models:** Piecewise exponential (aktenskap), Weibull (samboskap)
- **Competing risks:** Skilsmassa, dodsfall, emigration (aktenskap); separation, conversion to marriage, emigration (samboskap)

### 2. Arbetsplatsrelationer (Workplace Relationships)

- **Focus:** Employment tenure / job duration
- **Data:** Simulated with gamma frailty, stratified by public/private sector
- **Key covariates:** Sector, industry (SNI), education, age at start, company size, municipality type, foreign-born status, contract type (tillsvidare/visstid)
- **Competing risks:** Egen uppsagning, arbetsgivare uppsagning, pension, sjukskrivning, foraldraledighet, visstid_utgang (fixed-term end)

### 3. Vanskaprelationer (Friendships)

- **Focus:** Friendship duration (simulated)
- **Data:** Weibull model with decreasing hazard
- **Key covariates:** Geographic proximity, contact frequency, friendship origin, age at formation
- **Competing risks:** Distance drift, conflict, life transition

## Flagship Feature: Min Relation

"Min Relation" is the interactive centerpiece of the dashboard. Users input their own covariate values (e.g., age, education, region) and receive personalized survival curve estimates with confidence intervals. This page demonstrates conditional survival probability and makes the statistical concepts tangible.

## Dashboard Pages (8 + 1)

1. **Oversikt** — Summary metrics, domain comparison, key findings
2. **Min Relation** — Interactive personal survival calculator (flagship)
3. **Overlevnadskurvor** — Kaplan-Meier survival curves with confidence intervals
4. **Riskfunktioner** — Hazard rate plots (baseline and covariate-adjusted)
5. **Konkurrerande risker** — Cumulative incidence functions per event type
6. **Subgruppsjamforelse** — Log-rank tests and stratified survival by covariates
7. **Modellvalidering** — Goodness-of-fit, calibration plots, true vs. estimated parameters
8. **SCB-overlagring** — Real SCB aggregate data overlaid on simulated survival curves
9. **Avancerad utforskare** — Free-form covariate filtering and custom visualizations

## Dual Theme

The dashboard supports light and dark themes with a sidebar toggle. All components — including Plotly charts, CSS overrides, and metric cards — adapt to the selected theme using centralized design tokens.

## Systematic Flaw Awareness

The implementation addresses known methodological pitfalls documented in the SA Reference v4.0:

- **F1 — Circular calibration:** True parameters stored separately in `config/true_parameters.json`, never derived from model output
- **F2 — Immortal time bias:** Observation windows carefully defined; no guaranteed survival periods
- **F3 — Informative censoring:** Censoring mechanism independent of covariates
- **F4 — Independent covariates:** Conditional covariate generation (education → age → income → region)
- **F5 — Competing risks ignored:** Cumulative incidence functions alongside Kaplan-Meier
- **F6 — Single seed:** Multi-seed sensitivity analysis across 5 seeds
- **F7 — No validation:** Model validation page with calibration and discrimination metrics
- **F8 — Missing confidence intervals:** All estimates include 95% confidence bands

## Deployment

Deployed on **Streamlit Community Cloud** with the repository connected to GitHub.

**Live URL:** https://survival-analysis-dashboard-s-mmtuysxr3fsdxqsrk7bcqbe.streamlit.app/

No database required — all data is generated on-the-fly or loaded from pre-simulated CSV files.

## Technology Stack

- **Python 3.10+**
- **Streamlit** — Dashboard framework
- **lifelines** — Kaplan-Meier, Cox PH, competing risks
- **scikit-survival** — Additional survival models
- **Plotly** — Interactive visualizations
- **pandas / numpy / scipy** — Data processing
- **SCB pxweb API** — Real Swedish statistics

