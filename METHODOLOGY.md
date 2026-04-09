# Methodology

## 1. Data Sources

### 1.1 SCB Statistikdatabasen (Real Aggregate Data)

Real Swedish statistics are fetched from SCB's pxweb REST API to calibrate and validate simulation parameters:

- **Marriage and divorce counts** (BE/BE0101/BE0101A/ManadGiftSkilsm): Monthly counts by region, 2000-2024
- **Marriage duration at divorce** (BE/BE0101/BE0101A/AktenskapVaraktighet): Average duration by region, 1998-2024
- **Divorce by age group**: Distribution by age and sex
- **Education distribution** (UF/UF0506): Population education levels using SUN2000 classification

### 1.2 Simulated Individual-Level Data

Individual-level survival data is generated for three domains using parametric models calibrated to Swedish demographic patterns. The simulation engine produces datasets for:

- Romantic relationships (n=10,000): aktenskap and samboskap sub-types
- Workplace relationships (n=10,000): public and private sector
- Friendships (n=10,000): simulated with Weibull decreasing hazard

## 2. Assumptions

- **Stationarity:** Hazard parameters are assumed constant over the observation window (no calendar-time trends)
- **Proportional hazards:** Cox PH models assume covariate effects are multiplicative and constant over time
- **Independent censoring:** The censoring mechanism is assumed independent of the event process, conditional on covariates
- **Conditional covariate structure:** Covariates are generated with realistic dependencies (e.g., education influences age at marriage, which influences region)
- **Swedish demographic calibration:** Base rates and covariate distributions are calibrated to SCB published statistics where available

## 3. Preprocessing

- **Duration computation:** `duration_months` calculated from `start_date` and `end_date`
- **Categorical encoding:** Dummy variables created for all categorical covariates
- **Standardization:** Continuous covariates are z-score normalized only when `normalize=True` in `engineer_features` (default `False` for Cox PH, which is scale-invariant)
- **Interaction terms:** age x education, sector x foreign_born where applicable
- **Missing value handling:** Median imputation for numeric, mode for categorical variables
- **Schema validation:** All datasets validated against `config/schema.yaml` on load

## 4. Modeling

### 4.1 Kaplan-Meier Estimator

Non-parametric survival function estimation with Greenwood confidence intervals. Used as the baseline comparison for all parametric models and presented on the Overlevnadskurvor page.

### 4.2 Cox Proportional Hazards

Semi-parametric model estimating covariate effects (log-hazard ratios) on the event hazard:

$$h(t|X) = h_0(t) \cdot \exp(\beta^T X)$$

Fitted separately per domain. Model diagnostics include Schoenfeld residual tests for proportional hazards assumption.

### 4.3 Cumulative Incidence Functions (CIF)

For competing risks analysis, the Aalen-Johansen estimator computes cause-specific cumulative incidence:

$$F_k(t) = \int_0^t S(u^-)  dH_k(u)$$

where $H_k$ is the cause-specific cumulative hazard. This avoids the bias of naive Kaplan-Meier in the presence of competing events.

### 4.4 Conditional Survival

For the "Min Relation" flagship page, conditional survival probabilities are computed:

$$S(t | T > t_0, X) = \frac{S(t | X)}{S(t_0 | X)}$$

This allows users to see their updated survival probability given they have already survived to time $t_0$.

## 5. Evaluation

- **Concordance index (C-index):** Discrimination measure for Cox models; target > 0.65
- **Brier score:** Calibration measure at selected time points
- **Calibration plots:** Predicted vs. observed event probabilities in decile groups
- **True vs. estimated parameters:** Comparison of fitted log-HR against known simulation parameters stored in `config/true_parameters.json` (addresses flaw F1 — no circular calibration)
- **Multi-seed sensitivity:** Models re-fitted across 5 random seeds to assess estimation stability (addresses flaw F6)

## 6. Biases and Limitations

### 6.1 Recognized Bias Types

1. **Selection bias:** Simulated population may not represent the true Swedish population distribution; SCB aggregates used for calibration but individual heterogeneity is modeled
2. **Immortal time bias:** Observation windows are defined to start at the relationship event (marriage, employment start, friendship formation) with no guaranteed survival period before entry
3. **Informative censoring:** Censoring is generated independently of covariates in the simulation, but real-world censoring may be informative (e.g., healthier individuals less likely to be lost to follow-up)
4. **Left truncation:** Some relationships may have started before the observation window; the current simulation does not model delayed entry
5. **Measurement error:** Covariate values (especially self-reported items like contact frequency for friendships) are subject to measurement error not modeled in the simulation
6. **Time-varying covariates:** All covariates are measured at baseline; changes over time (e.g., having children, moving regions) are not captured
7. **Ecological fallacy:** SCB aggregate statistics describe population-level patterns; individual-level inferences should be made cautiously

### 6.8 Synthetic Data Identifiability Bias

Because simulation generates covariates that exactly match the model's assumed structure, Cox estimates are artificially well-behaved. Real data has measurement error, misspecification, and unmeasured confounders that simulation cannot reproduce. This means concordance indices and parameter recovery rates will be optimistically high compared to what would be observed with actual SCB microdata.

**Mitigation:** Document this explicitly in METHODOLOGY.md and the Modellvalidering dashboard view. Add a note: "Observera att simulerade data uppfyller modellens antaganden per design. Verkliga data fran SCB skulle sannolikt ge bredare konfidensintervall och lagre konkordansindex."

### 6.2 Limitations

- Simulated data, while calibrated to Swedish demographics, does not capture the full complexity of real individual-level data
- Proportional hazards assumption may be violated for some covariates
- Friendship domain is entirely simulated with no real-data calibration source
- No time-varying covariate support in the current modeling framework
- Single-cohort analysis; period and cohort effects are not distinguished

## 7. Interpretation

All results should be interpreted as illustrative of survival analysis methodology rather than as definitive statements about Swedish relationships. The dashboard is designed as a portfolio and educational tool demonstrating:

- Kaplan-Meier and Cox PH survival analysis
- Competing risks with cumulative incidence functions
- Conditional survival probability computation
- Model validation against known true parameters
- Integration of real public statistics (SCB) with simulated microdata

