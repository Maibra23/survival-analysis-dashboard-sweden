# Data Dictionary

Documentation of all dataset fields, types, valid values, and SCB API sources.

See `config/schema.yaml` for the machine-readable schema definition.

## SCB API Reference

Base URL: `https://api.scb.se/OV0104/v1/doris/en/ssd`

### Marriage and Divorce Tables (BE0101L)

| Table ID | Path | Description | Years |
|----------|------|-------------|-------|
| ManadGiftSkilsm | `BE/BE0101/BE0101L/ManadGiftSkilsm` | Monthly marriage/divorce counts by region | 2000-2024 |
| AktenskapVaraktighet | `BE/BE0101/BE0101L/AktenskapVaraktighet` | Average marriage duration at divorce | 1998-2025 |
| CivilstandTypPar | `BE/BE0101/BE0101L/CivilstandTypPar` | Divorces by age, sex, couple type | 2000-2024 |
| GiftMedelalder | `BE/BE0101/BE0101L/GiftMedelalder` | Average age at marriage | 1871-2025 |

### Education Tables (UF0506)

| Table ID | Path | Description | Years |
|----------|------|-------------|-------|
| UF0506B | `UF/UF0506/UF0506B` | Educational attainment (SUN2000) | Various |

### Employment Tables (BAS - AM0210)

| Table ID | Path | Description | Years |
|----------|------|-------------|-------|
| ArRegSektorSyss | `AM/AM0210/AM0210F/ArRegSektorSyss` | Employed by sector, age, sex | 2020-2024 |
| ArRegUtb | `AM/AM0210/AM0210F/ArRegUtb` | Employed by education level | 2020-2024 |
| ArRegYrkStallning | `AM/AM0210/AM0210F/ArRegYrkStallning` | Employed by status | 2020-2024 |

### Employment Flow Tables (AM0211)

| Table ID | Path | Description | Period |
|----------|------|-------------|--------|
| FlodeAnstSektNarKon | `AM/AM0211/AM0211D/FlodeAnstSektNarKon` | Job turnover by sector | 2020M01+ |

### Social Surveys (LE0101)

| Table ID | Path | Description | Years |
|----------|------|-------------|-------|
| LE0101 | `LE/LE0101` | ULF/SILC social contact frequency | Various |

---

## Common Fields (All Domains)

| Field | Type | Description | Valid Values |
|-------|------|-------------|--------------|
| subject_id | string | Unique identifier | UUID format |
| relationship_type | categorical | Domain and sub-type | romantisk_aktenskap, romantisk_samboskap, arbetsplats, vanskap |
| start_date | date | Relationship start | ISO 8601 |
| end_date | date | Relationship end or censoring | ISO 8601 |
| event_observed | integer | Event indicator | 0 (censored), 1 (event) |
| event_type | string | Specific event | Domain-specific |
| duration_months | float | Duration in months | >= 0 |

---

## Domain: Romantisk (Romantic Relationships)

### Covariates

| Field | Type | Source | Values |
|-------|------|--------|--------|
| age_at_marriage | float | SCB GiftMedelalder | 20-60, conditioned on education |
| education_level | categorical | SCB UF0506B | grundskola, gymnasium, hogskola_kort, hogskola_lang |
| income_ratio | float | SCB HE0110 | 0.3-1.0 |
| has_children | integer | SCB BE0701 | 0, 1 |
| same_sex_couple | integer | Andersson et al. 2006 | 0, 1 |
| foreign_born_either | integer | SCB BE0101E | 0, 1 |
| region_type | categorical | SCB RTB | storstadsomrade, storre_stad, ovriga |
| marriage_order | integer | SCB divorce analyses | 1, 2, 3 (aktenskap only) |

### Event Types

| Event | Proportion | Applies To |
|-------|------------|------------|
| skilsmassa | 0.45 | aktenskap |
| dodsfall | 0.05 | aktenskap |
| emigration | 0.02 | both |
| separation | 0.55 | samboskap |
| converted_to_marriage | 0.30 | samboskap |
| censored | 0.48 | both |

---

## Domain: Arbetsplats (Workplace)

### Covariates

| Field | Type | Source | Values |
|-------|------|--------|--------|
| sector | categorical | SCB AM0210 | offentlig, privat |
| industry_sector_sni | categorical | SCB RAMS/BAS | SNI 2007 codes |
| education_level | categorical | SCB UF0506B | Same as romantic |
| age_at_start | float | SCB AKU | 18-65 |
| company_size | categorical | SCB NV0101 | smafretag, mellanstort, storforetag |
| municipality_type | categorical | SCB RTB | Same as romantic |
| foreign_born | integer | SCB integration stats | 0, 1 |

### Event Types

| Event | Proportion |
|-------|------------|
| egen_uppsagning | 0.30 |
| arbetsgivare_uppsagning | 0.10 |
| pension | 0.08 |
| sjukskrivning | 0.05 |
| censored | 0.47 |

---

## Domain: Vanskap (Friendships)

### Covariates

| Field | Type | Source | Values |
|-------|------|--------|--------|
| geographic_proximity | categorical | SCB BE0101 migration | samma_kommun, samma_lan, annat_lan |
| contact_frequency | integer | SCB LE0101 ULF/SILC | 0-14 per week |
| friendship_origin | categorical | SOM Institute surveys | skola, arbete, foreningsliv, online, granne |
| age_at_formation | float | Dunbar 2018 | 10-70 |

### Event Types

| Event | Proportion |
|-------|------------|
| distance_drift | 0.25 |
| conflict | 0.10 |
| life_transition | 0.15 |
| censored | 0.50 |

---

## External Sources (Non-API)

| Source | Data | Citation |
|--------|------|----------|
| SOM Institute | Friendship origin proportions | University of Gothenburg annual surveys (som.gu.se) |
| Dunbar 2018 | Friendship duration parameters | Journal of the Royal Society Interface |
| Andersson et al. 2006 | Same-sex partnership HR | Demography, PMC7052034 |
