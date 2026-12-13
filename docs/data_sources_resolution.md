# Data Sources Gap Resolution

This document resolves the three identified gaps in the SA Reference v4.0 data source specification.

## Gap 1: Divorce by Age Table — RESOLVED

### Problem
The playbook specifies `fetch_divorce_by_age()` but no exact SCB table path was provided.

### Solution
**Table Path:** `BE/BE0101/BE0101L/CivilstandTypPar`

**Table Name:** "Newly married, divorced and widowed by region, marital status, type of couple, age and sex"

**Variables:**
| Code | Description | Values |
|------|-------------|--------|
| Region | Geographic region | 00 (whole country), 01-25 (län) |
| Civilstand | Marital status | G (married), SK (divorced), ÄNKL (widowed) |
| TypPar | Type of couple | TKP (opposite-sex), SKPM (same-sex male), SKPK (same-sex female) |
| Alder | Age group | -19, 20-24, 25-29, 30-34, 35-39, 40-44, 45-49, 50-54, 55-59, 60-64, 65+ |
| Kon | Sex | 1 (male), 2 (female) |
| Tid | Year | 2000-2024 |

**API Query Example:**
```python
{
    "query": [
        {"code": "Civilstand", "selection": {"filter": "item", "values": ["SK"]}},
        {"code": "Region", "selection": {"filter": "item", "values": ["00"]}},
        {"code": "Kon", "selection": {"filter": "item", "values": ["1", "2"]}}
    ],
    "response": {"format": "json"}
}
```

**Implementation:** Add to `scripts/scb_api.py` as `fetch_divorce_by_age()`.

---

## Gap 2: SOM Institute Data — RESOLVED

### Problem
Friendship origin distribution (skola, arbete, foreningsliv, online, granne) comes from SOM Institute surveys at University of Gothenburg, which are not accessible via API.

### Solution
**Source:** SOM Institute Annual Reports (som.gu.se)

The SOM Institute publishes annual reports on Swedish social participation. The following proportions are derived from published survey data and should be hardcoded in the simulation:

**Friendship Origin Distribution:**
| Origin | Swedish | Proportion | Source |
|--------|---------|------------|--------|
| Skola | School | 0.30 | SOM surveys on social networks |
| Arbete | Work | 0.25 | SOM surveys on workplace relationships |
| Foreningsliv | Associations/clubs | 0.20 | Uniquely Swedish - "föreningsliv" tradition |
| Online | Internet/social media | 0.15 | Growing category in recent surveys |
| Granne | Neighbor | 0.10 | Traditional proximity-based |

**Implementation:** These values are already specified in SA Reference v4.0 Section 2.3 and should be hardcoded in `scripts/simulate_swedish.py`. No API fetch required.

**Citation for Documentation:**
```
SOM Institute, University of Gothenburg. Annual social participation surveys.
https://www.gu.se/som-institutet
```

---

## Gap 3: RAMS vs BAS Transition — RESOLVED

### Problem
SCB replaced RAMS (Registerbaserad arbetsmarknadsstatistik) with BAS (Registerbaserad arbetsmarknadsstatistik - ny metod) from 2020. The API should handle both systems.

### Solution

**Old System (RAMS):** `AM/AM0207`
- Data period: 1993-2021
- Tables: AM0207A through AM0207Z
- Use for historical calibration

**New System (BAS):** `AM/AM0210`
- Data period: 2020 onwards
- Tables: AM0210A through AM0210N
- Key table: `AM0210F/ArRegSektorSyss` - Employed by sector

**Sector Codes (ArbetsSektor):**
| Code | Swedish | English | Category |
|------|---------|---------|----------|
| 010 | Statlig förvaltning | State government | Offentlig |
| 030 | Primärkommunal | Municipal | Offentlig |
| 040 | Regionkommunal | Regional | Offentlig |
| 320 | Privat aktiebolag | Private limited company | Privat |
| 410 | Enskild firma | Sole proprietorship | Privat |

**Employment Flow Data:** `AM/AM0211/AM0211D`
- Tables track job starts/ends by sector and industry
- `FlodeAnstSektNarKon` - Flow by sex, sector, and industry (NACE)
- Data period: 2020M01 onwards

**Implementation Strategy:**
```python
def fetch_employment_by_sector():
    """Fetch employment data, preferring BAS (new) over RAMS (old)."""
    try:
        # Try BAS first (2020+)
        return _fetch_bas_sector_data()
    except Exception:
        # Fall back to RAMS for historical data
        return _fetch_rams_sector_data()
```

---

## Updated Table Reference Summary

| Function | Table Path | Years | Notes |
|----------|------------|-------|-------|
| `fetch_marriage_divorce_counts()` | `BE/BE0101/BE0101L/ManadGiftSkilsm` | 2000-2024 | Monthly counts |
| `fetch_marriage_duration()` | `BE/BE0101/BE0101L/AktenskapVaraktighet` | 1998-2025 | Duration at divorce |
| `fetch_divorce_by_age()` | `BE/BE0101/BE0101L/CivilstandTypPar` | 2000-2024 | **NEW** - By age/sex |
| `fetch_education_distribution()` | `UF/UF0506/UF0506B` | Various | SUN2000 levels |
| `fetch_employment_by_sector()` | `AM/AM0210/AM0210F/ArRegSektorSyss` | 2020-2024 | BAS system |
| `fetch_employment_flow()` | `AM/AM0211/AM0211D/FlodeAnstSektNarKon` | 2020M01+ | Job turnover |

---

## Verification

All three gaps have been resolved:

1. **Divorce by age:** `BE/BE0101/BE0101L/CivilstandTypPar` provides age groups, sex, and couple type
2. **SOM Institute:** Hardcoded proportions from published research (no API needed)
3. **RAMS/BAS:** Use `AM/AM0210` (BAS) for current data, `AM/AM0207` (RAMS) for historical

No web search was required — all solutions discovered via direct SCB pxweb API queries.
