# Project Map

## Architecture Overview

```mermaid
graph TB
    subgraph data [Data Layer]
        SCB[(SCB API<br/>scripts/scb_api.py)]
        SIM{{Simulation Engine<br/>3 domains<br/>scripts/simulate_swedish.py}}
    end

    subgraph processing [Processing Layer]
        LOAD[/Loader<br/>scripts/loader.py/]
        FEAT[/Feature Engineering<br/>scripts/features.py/]
    end

    subgraph modeling [Modeling Layer]
        SURV([Survival Models<br/>models/survival_models.py])
        COMP([Competing Risks<br/>models/competing_risks.py])
    end

    subgraph dashboard [Dashboard Layer]
        APP>app.py]
        P1[Oversikt]
        P2[Min Relation]
        P3[Overlevnadskurvor]
        P4[Riskfunktioner]
        P5[Konkurrerande risker]
        P6[Subgruppsjamforelse]
        P7[Modellvalidering]
        P8[SCB-overlagring]
        P9[Avancerad utforskare]
    end

    subgraph config [Config Layer]
        SCHEMA{{schema.yaml}}
        TOKENS{{theme_tokens.py}}
        PARAMS{{true_parameters.json}}
        CONST{{constants.py}}
    end

    SCB --> LOAD
    SIM --> LOAD
    LOAD --> FEAT
    FEAT --> SURV
    FEAT --> COMP
    SURV --> APP
    COMP --> APP
    APP --> P1
    APP --> P2
    APP --> P3
    APP --> P4
    APP --> P5
    APP --> P6
    APP --> P7
    APP --> P8
    APP --> P9
    SCHEMA --> LOAD
    TOKENS --> APP
    PARAMS --> P7
    CONST --> LOAD
```

## Domain Coverage

| Domain | Relationship Types | Data Source |
|--------|--------------------|-------------|
| Romantisk | romantisk_aktenskap, romantisk_samboskap | Simulated + SCB calibration |
| Arbetsplats | arbetsplats | Simulated |
| Vanskap | vanskap | Simulated |

**Simulated cohort size:** `DEFAULT_SIM_N = 10_000` per domain in `scripts/simulate_swedish.py` (30,000 individual records across `romantic.csv`, `workplace.csv`, and `friendships.csv`).

## File Status (Complete)

### Config Layer

| File | Status | Lines |
|------|--------|-------|
| config/schema.yaml | DONE | ~150 |
| config/constants.py | DONE | ~80 |
| config/theme_tokens.py | DONE | ~120 |
| config/true_parameters.json | DONE | ~100 |

### Scripts Layer

| File | Status | Lines |
|------|--------|-------|
| scripts/scb_api.py | DONE | ~200 |
| scripts/simulate_swedish.py | DONE | ~925 |
| scripts/loader.py | DONE | ~180 |
| scripts/features.py | DONE | ~350 |

### Models Layer

| File | Status | Lines |
|------|--------|-------|
| models/survival_models.py | DONE | ~1,150 |
| models/competing_risks.py | DONE | ~565 |

### Dashboard Layer

| File | Status | Lines |
|------|--------|-------|
| dashboard/components/theme.py | DONE | ~560 (tokens as CSS variables, Plotly base layout) |
| dashboard/components/layout.py | DONE | ~520 (shared page components) |
| dashboard/components/charts.py | DONE | ~430 (Plotly theme, KM with risk table, forest plot) |
| dashboard/components/formatting.py | DONE | ~110 (Swedish number formatting) |
| models/derived_metrics.py | DONE | ~330 (display summaries from fitted estimators) |
| dashboard/app.py | DONE | ~65 |
| dashboard/pages/overview.py | DONE | ~161 |
| dashboard/pages/min_relation.py | DONE | ~641 |
| dashboard/pages/survival_curves.py | DONE | ~345 |
| dashboard/pages/hazard_rates.py | DONE | ~263 |
| dashboard/pages/competing_risks.py | DONE | ~356 |
| dashboard/pages/subgroup_comparison.py | DONE | ~312 |
| dashboard/pages/model_validation.py | DONE | ~348 |
| dashboard/pages/scb_overlay.py | DONE | ~347 |
| dashboard/pages/advanced_explorer.py | DONE | ~530 |

### Tests Layer

| File | Status | Tests |
|------|--------|-------|
| tests/test_loader.py | DONE | 17 tests |
| tests/test_simulation.py | DONE | 22 tests |
| tests/test_models.py | DONE | 27 tests |
| tests/test_theme.py | DONE | 22 tests |
| tests/test_security.py | DONE | 7 tests |
| tests/test_ui_design_system.py | DONE | design system, contrast, escaping |
| tests/test_derived_metrics.py | DONE | derived summaries vs lifelines |
| tests/test_presentation_parity.py | DONE | page numbers vs model functions |
| tests/test_app_routes.py | DONE | all nine routes, light and dark |

## Deployment

- **Streamlit Community Cloud:** https://survival-analysis-dashboard-se-2tafuz3ct2njmjosu7h2x.streamlit.app/
- **Source:** GitHub repo connected in the Cloud workspace; entrypoint `dashboard/app.py` on branch `master`.

## Summary

- **DONE**: 24 files
- **STUB**: 0 files
- **Total Tests**: 210 passing tests across 9 test modules
