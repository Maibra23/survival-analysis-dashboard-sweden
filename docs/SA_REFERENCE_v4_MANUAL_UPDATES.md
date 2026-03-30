# Survival Analysis Reference v4 — manual edits (Word)

The canonical file is `Survival_Analysis_Reference_v4.docx` (binary). Apply these text edits in Word; do not regenerate the whole document from scratch.

## Section 2.2 — Workplace Variable Map

Add one row:

| Variable | Type | Source | Notes | Values / effect |
|----------|------|--------|-------|----------------|
| contract_type | Categorical | SCB AKU (open) | AM0401. 82% tillsvidare, 18% visstid. | 2 values: tillsvidare, visstid. HR for visstid: 1.6 (log-HR 0.50). |

## Section 2.1 — Romantic Variable Map

On the row that describes event rates / competing risks for emigration (or add a note cell): 

Emigration proportion is calibrated from SCB BE0101 migration by marital status. Approximately 0.3% of married persons emigrate annually.

## Section 6 — Biases

Add new subsection **6.8 Synthetic Data Identifiability Bias**

**What:** Because simulation generates covariates that exactly match the model's assumed structure, Cox estimates are artificially well-behaved. Real data has measurement error, misspecification, and unmeasured confounders that simulation cannot reproduce. This means concordance indices and parameter recovery rates will be optimistically high compared to what would be observed with actual SCB microdata.

**Mitigation:** Document this explicitly in METHODOLOGY.md and the Modellvalidering dashboard view. Add a note: "Observera att simulerade data uppfyller modellens antaganden per design. Verkliga data fran SCB skulle sannolikt ge bredare konfidensintervall och lagre konkordansindex."

After editing, ensure Section 6 numbering stays consistent (6.8 before any following subsections).
