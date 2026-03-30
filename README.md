# Survival Analysis Dashboard — Sweden

Interactive dashboard for exploring relationship durations in Sweden using survival analysis methods. Built with Streamlit, lifelines, and Plotly.

## Domains

1. **Romantiska relationer** — Marriage (aktenskap) and cohabitation (samboskap) duration analysis using piecewise exponential and Weibull models
2. **Arbetsplatsrelationer** — Employment tenure analysis with gamma frailty and sector stratification
3. **Vanskaprelationer** — Friendship duration modeling with Weibull decreasing hazard

## Dashboard Pages

| Page | Description |
|------|-------------|
| Oversikt | Key metrics across all domains |
| Min Relation | Interactive personal survival calculator |
| Overlevnadskurvor | Kaplan-Meier curves with confidence intervals |
| Riskfunktioner | Hazard rate visualization |
| Konkurrerande risker | Cumulative incidence functions |
| Subgruppsjamforelse | Compare survival across covariates |
| Modellvalidering | Model fit diagnostics and true vs. estimated parameters |
| SCB-overlagring | Real SCB data overlay on simulated curves |
| Avancerad utforskare | Free-form covariate exploration |

## Setup

```bash
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
```

## Run

```bash
# Generate simulated data
python -m scripts.simulate_swedish

# Launch dashboard
streamlit run dashboard/app.py
```

## Data Sources

- **SCB Statistikdatabasen** — Real aggregate statistics via pxweb REST API
- **Simulation engine** — Individual-level data with conditional covariates calibrated to Swedish demographics

## Theme

Supports dual theme (light/dark) with toggle in sidebar. All Plotly charts adapt to the selected theme.
