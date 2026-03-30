# Project Map

## Architecture Overview

```mermaid
graph TB
    subgraph Data Layer
        SCB[(SCB API<br/>scripts/scb_api.py)]
        SIM{{Simulation Engine<br/>scripts/simulate_swedish.py}}
    end

    subgraph Processing Layer
        LOAD[/Loader<br/>scripts/loader.py/]
        FEAT[/Feature Engineering<br/>scripts/features.py/]
    end

    subgraph Modeling Layer
        SURV([Survival Models<br/>models/survival_models.py])
        COMP([Competing Risks<br/>models/competing_risks.py])
    end

    subgraph Dashboard Layer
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

    subgraph Config Layer
        SCHEMA{{schema.yaml}}
        TOKENS{{theme_tokens.py}}
        PARAMS{{true_parameters.json}}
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
```

## Domain Coverage

| Domain | Relationship Types | Data Source |
|--------|--------------------|------------|
| Romantisk | romantisk_aktenskap, romantisk_samboskap | Simulated + SCB calibration |
| Arbetsplats | arbetsplats | Simulated |
| Vanskap | vanskap | Simulated |

## File Status

| File | Status |
|------|--------|
| config/schema.yaml | DONE |
| config/constants.py | DONE |
| config/theme_tokens.py | DONE |
| config/true_parameters.json | DONE (empty) |
| dashboard/components/theme.py | DONE |
| dashboard/app.py | STUB |
| dashboard/pages/*.py | STUB |
| scripts/scb_api.py | STUB |
| scripts/simulate_swedish.py | STUB |
| scripts/loader.py | STUB |
| scripts/features.py | STUB |
| models/survival_models.py | STUB |
| models/competing_risks.py | STUB |
| tests/*.py | STUB |
