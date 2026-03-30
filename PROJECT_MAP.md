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

## File Status (After Day 1)

### Config Layer

| File | Status |
|------|--------|
| config/schema.yaml | DONE |
| config/constants.py | DONE |
| config/theme_tokens.py | DONE |
| config/true_parameters.json | DONE |

### Scripts Layer

| File | Status |
|------|--------|
| scripts/scb_api.py | DONE |
| scripts/simulate_swedish.py | DONE |
| scripts/loader.py | DONE |
| scripts/features.py | DONE |

### Models Layer

| File | Status |
|------|--------|
| models/survival_models.py | STUB |
| models/competing_risks.py | STUB |

### Dashboard Layer

| File | Status |
|------|--------|
| dashboard/components/theme.py | DONE |
| dashboard/app.py | STUB |
| dashboard/pages/overview.py | STUB |
| dashboard/pages/min_relation.py | STUB |
| dashboard/pages/survival_curves.py | STUB |
| dashboard/pages/hazard_rates.py | STUB |
| dashboard/pages/competing_risks.py | STUB |
| dashboard/pages/subgroup_comparison.py | STUB |
| dashboard/pages/model_validation.py | STUB |
| dashboard/pages/scb_overlay.py | STUB |
| dashboard/pages/advanced_explorer.py | STUB |

### Tests Layer

| File | Status |
|------|--------|
| tests/test_loader.py | STUB |
| tests/test_simulation.py | STUB |
| tests/test_models.py | STUB |
| tests/test_theme.py | STUB |

## Summary

- **DONE**: 9 files (4 config + 4 scripts + 1 theme component)
- **STUB**: 15 files (2 models + 10 dashboard + 4 tests)
