---
note: "Copy for later change verification; do not edit the source plan file."
---

# Banking-Grade UX Redesign: Swedish Survival Analysis Dashboard

---

## Executive Summary

The current dashboard is a technically capable survival analysis tool built on Streamlit with Plotly charts and a custom light/dark theme system. While the statistical backend is solid, the product experience falls significantly short of banking/financial-grade standards. The UI relies on default Streamlit widgets with injected CSS overrides, producing an inconsistent, academic-feeling interface rather than an institutional product. Navigation is a flat sidebar radio list, information hierarchy is weak, charts lack polish, and the overall experience feels like a prototype rather than a trusted analytical platform.

**Core diagnosis:** The product has strong statistical substance but weak experiential delivery. It needs a ground-up redesign of its presentation layer, information architecture, and interaction patterns while preserving the functional backend and dual-theme system.

---

## 1. High-Level Product Diagnosis

### 1.1 What Works
- Dual light/dark theme via token system (`config/theme_tokens.py`) is well-structured
- Statistical models (lifelines/Cox/KM) are robust
- The Min Relation wizard has a sensible 3-step flow concept
- Plotly chart theming responds correctly to mode switches
- Security utilities (HTML escaping, domain validation) in `dashboard/components/security.py` show awareness

### 1.2 Critical Weaknesses

**Navigation and Information Architecture**
- 9 pages listed as a flat radio list in `dashboard/app.py` with no grouping, icons, or hierarchy
- Swedish labels like "Undergruppsjaemfoerelse" and "Konkurrerande risker" are dense and intimidating
- No breadcrumbs, no section headers, no visual wayfinding cues
- The sidebar "Datakatalog" expander is buried and lacks structure

**Visual Design**
- Typography is uniformly small (compressed hierarchy)
- No font hierarchy or weight variation; everything feels monotone
- Default Streamlit widgets feel like form controls, not premium UI
- Cards in Min Relation use `st.button` with emoji icons — visually flat and unfinished
- Charts have minimal margins and no container elevation

**Trust and Institutional Feel**
- No header/branding strip
- No institutional logos, certification badges, or trust indicators
- Disclaimers are buried in tiny italic text
- No version info, data currency indicators, or methodology provenance
- The live link in sidebar feels like an afterthought

**Content and Information Hierarchy**
- The Overview page mixes welcome text, metric cards, a chart, and a CTA button with no clear visual flow
- Expanders are overused as the primary information disclosure pattern
- Long markdown tables inside expanders are unformatted and cramped
- Summary tables use unstyled `st.table()` which produces bare, unfinished-looking output

**Consistency Issues**
- Each page independently initializes theme instead of a unified wrapper
- `DOMAIN_CONFIG` duplicated across files with slightly different shapes
- Mixed use of `st.subheader()` vs custom HTML headers
- Chart configurations copy-pasted instead of shared chart builder

**Mobile / Responsiveness**
- Wide layout forces horizontal scroll on smaller screens
- Sidebar navigation not mobile-friendly
- Chart heights hardcoded without responsive breakpoints

---

## 2. Redesign Principles

### Design System Pillars

1. **Institutional Clarity**
2. **Progressive Disclosure**
3. **Systematic Consistency**
4. **Trust by Design**
5. **Premium Restraint**

---

## 3. Improved Product Structure

### 3.1 Proposed Navigation Model

Replace the flat navigation with grouped sidebar navigation using section headers and icons:

- UTFORSKA (Explore): Översikt, Min Relation
- ANALYS (Analysis): Överlevnadskurvor, Riskfunktioner, Konkurrerande risker, Undergruppsjämförelse
- VALIDERING (Validation): Modellvalidering, SCB Aggregatdata, Avancerad Analys

### 3.2 Proposed Page Hierarchy

- Overview → Min Relation (flagship)
- Overview → analysis pages → validation pages

### 3.3 Key Structural Changes

- Overview becomes an executive dashboard (KPI tiles, hero chart, quick actions)
- Min Relation becomes a full-screen wizard experience
- Analysis pages get a consistent layout template
- Validation pages get a “trust panel” treatment

---

## 4. Visual Redesign Direction

### 4.1 Typography Scale

- h1: 28px, weight 600
- h2: 20px, weight 600
- body: 14px, weight 400
- caption: 12px
- KPI: 32–40px, weight 600

Font stack: `"Inter", "SF Pro Display", -apple-system, sans-serif`

### 4.2 Spacing System

Adopt 8px grid: 4, 8, 12, 16, 24, 32, 48, 64.

### 4.3 Color Palette Refinement

Add/refine tokens like `border_subtle`, `border_strong`, `bg_elevated`, hover accent variants.

### 4.4 Card and Container System

`.dashboard-card` elevated containers for metric groups, chart areas, and summary tables.

### 4.5 Chart Container Treatment

Wrap Plotly charts with:
- subtle background
- 12px radius
- padding
- caption area
- standard export config

### 4.6 KPI Metric Cards

Replace `st.metric()` with KPI tiles: label, big value, sub-metrics, accent bar.

---

## 5. Trust and Banking Standards

### 5.1 Must-Add Trust Elements

- Header bar with product name + SCB attribution + version badge
- Data currency indicator visible on every page
- Methodology link to `METHODOLOGY.md`
- Confidence intervals visible by default
- Persistent disclaimer footer
- Visible session security indicator (XSRF)

### 5.2 Banking-Grade Interaction Patterns

- Confirm destructive actions (wizard reset)
- Loading skeletons for heavy chart areas
- Structured error cards with recovery actions
- Better empty states

---

## 6. Feature and Workflow Improvements

### 6.1 Overview Page Redesign

- Hero strip
- KPI tiles
- Hero chart
- Quick action cards
- “Om projektet” moved down

### 6.2 Min Relation Wizard Improvements

- Clickable action cards (no emoji buttons)
- Validation + enhanced results layout
- Share/copy summary
- Promote what-if section

### 6.3 Analysis Pages Standardization

Shared page shell: title, subtitle, filters, chart, summary, explanation expander.

### 6.4 Chart Improvements (All Pages)

- Title in figure
- 400–500px heights default
- consistent hover templates
- export buttons standardized

---

## 7. Component and UI System Recommendations

### 7.1 Navigation

- Grouped sidebar with active state and icons

### 7.2 Tables

- Striping, number formatting, right alignment, sortable `st.dataframe`

### 7.3 Cards

- Metric, action, info cards

### 7.4 Inputs

- Visible labels, pill radio, consistent widths

### 7.5 Modals

Use `st.dialog()` for deep dives and confirmations.

### 7.6 Alerts and Status Indicators

Use styled card alerts for success/warning/error/info.

### 7.7 Empty States

Centered empty state + guidance.

### 7.8 Loading States

Skeletons for charts/tables/metrics.

### 7.9 Error States

Structured error cards with recovery action.

---

## 8. KRI Design System Reference and Adoption

This section documents the analysis of `docs/ux-ui-design-system.md` from the **Kommunal-Finansiell-Riskindikator** (KRI) project and records which patterns are adopted, adapted, or domain-replaced in this project.

### 8.1 What the KRI System Provides

The KRI design system is a banking/public-sector analytics dashboard built on Streamlit with:
- A dark navy sidebar (`#0B1F3F`) + light main area (`#F7F8FA`) split layout
- Gold accent (`#C4A35A`) for emphasis, active states, and eyebrow labels
- Green/amber/red risk semantic colors for classification display
- A full set of reusable HTML component helpers (`render_page_header`, `render_kpi_card`, `render_card_header`) injected via `st.markdown(unsafe_allow_html=True)`
- Centralized Swedish label dictionary (`SWEDISH_LABELS` in `src/config.py`)
- Apache ECharts for interactive charts with shared base options
- A structured landing page with hero → stat strip → explanation blocks → nav cards → credibility pattern
- IBM Plex Mono for numeric/data values; Source Sans Pro for UI text
- CSS custom properties (`--kri-pad-x`, `--kri-pad-y`, `--kri-label-upper`) for spatial rhythm

### 8.2 Design Logic Being Preserved

The following **underlying design logic** (not mechanical UI copying) is adopted:

| KRI Principle | How It Applies Here |
|---|---|
| Dark sidebar / light main split | Adopt: strong brand identity, consistent with analytics tools |
| Gold accent for active/emphasis states | Adopt: maps to survival analysis domain's emphasis needs |
| Risk-semantic colors (green/amber/red) | Adopt: survival analysis has high/medium/low hazard classification |
| Uppercase micro-labels for section eyebrows | Adopt: establishes visual hierarchy cheaply |
| KPI card with left accent bar + variant colors | Adopt directly: same pattern needed for Min Relation and Overview |
| Page header (eyebrow + h1 + subtitle + meta year) | Adopt: every analysis page needs this structure |
| Card header (title + subtitle + tag pill) | Adopt: every chart container needs this |
| Centralized label dictionary | Adopt: reduces scattered Swedish string debt |
| Tabular numerics in mono font | Adopt: survival statistics need aligned decimal columns |
| Responsive breakpoints at 900px/520px | Adopt: same Streamlit layout constraints apply |
| Landing hero + stat strip | Adapt: Overview page uses hero strip + KPI tiles instead |
| Nav cards on landing | Adapt: Quick action cards pointing to analysis pages |
| Credibility block | Adapt: SCB data attribution + methodology link |

### 8.3 What Is Different (Domain Adaptation)

| KRI Feature | Survival Analysis Adaptation |
|---|---|
| Choropleth map (Folium) | Replaced by Kaplan-Meier survival curves (Plotly) |
| Apache ECharts | Keep Plotly — survival analysis charts require it; adopt equivalent Plotly base config abstraction |
| Year pills sidebar filter | Adapt to domain-specific sidebar filters (relationship type, education, region) |
| Risk class pills (Hög/Medel/Låg) | Replace with relationship type selector |
| `WEIGHTS` index decomposition visual | Replace with Min Relation wizard flow |
| Riskdekomposition page | Replace with competing risks and hazard rate pages |
| 5 navigation pages | Expand to 9 pages in 3 grouped sections |

---

## 9. KRI-to-Project Component Mapping Matrix

This matrix answers the prompt requirement: which components are reused as-is, adapted, or new.

### 9.1 Adopt Directly (implement to match KRI spec)

| KRI Component | Target Location in This Project | Notes |
|---|---|---|
| `render_page_header(eyebrow, title, subtitle, year)` | `dashboard/components/layout.py` | Add `year` param; eyebrow gold uppercase, h1 navy 28px, subtitle gray |
| `render_card_header(title, subtitle, tag)` | `dashboard/components/layout.py` | Flex row, bottom border, mono uppercase tag pill |
| `render_kpi_card(label, value, unit, delta, delta_direction, variant)` | `dashboard/components/layout.py` | Already partially exists — align to KRI signature with left accent bar `::before` |
| `.kri-table` CSS class + number formatting | `dashboard/components/theme.py` (CSS injection) | thead uppercase, navy underline, `.num` right-aligned mono |
| `.footer-note` component | `dashboard/components/layout.py` | New function `render_footer_note(source, version)` |
| Gold brand mark sidebar (`.brand-mark`) | `dashboard/app.py` sidebar | 4×16px gold `::before` bar, brand title white, brand sub muted |
| `--kri-pad-x` / `--kri-pad-y` CSS variables | `dashboard/components/theme.py` `:root` block | Already has `--font-sans`; add spatial rhythm tokens |
| `--kri-label-upper` / `--kri-label-track` | Same as above | 11px / 1.5px for all uppercase micro-labels |
| Risk badge pills (`.risk-pill.lag/.medel/.hog`) | `dashboard/components/layout.py` | Tinted backgrounds using survival domain risk colors |

### 9.2 Adapt (same pattern, domain-specific content)

| KRI Component | Adaptation for This Project |
|---|---|
| Stat strip (4-cell grid under hero) | On Overview: 4 cells → total relationships analysed, median survival, most common dissolution cause, domains covered |
| Landing hero | Overview hero: eyebrow "Överlevnadsanalys · Sverige", headline "Relationsöverlevnad i Sverige", lead text about SCB data |
| Nav cards on landing | Quick actions: "Min Relation", "Jämför grupper", "Konkurrerande risker" |
| Credibility block | SCB attribution + SCB logo + methodology link + version badge |
| Year display in page header | Show data year range "2000–2020" instead of single year |
| Sidebar year pills | Replace with `st.pills` for relationship type filter |
| Risk filter (Hög/Medel/Låg) | Replace with domain filter (Romantisk / Arbetsplats / Vänskap) |

### 9.3 New (no KRI equivalent)

| New Component | Purpose |
|---|---|
| Min Relation wizard shell | 3-step full-screen wizard — no KRI equivalent |
| Survival curve chart container | KM curves + CI bands — Plotly-specific |
| Hazard rate chart container | Baseline hazard + piecewise overlay |
| CIF chart container | Competing risks cumulative incidence |
| What-if scenario panel | Min Relation result exploration |
| Wizard step indicator | Progress bar: Step 1 of 3 |

---

## 10. Token System Alignment with KRI Palette

### 10.1 Current Token Gaps

The current `config/theme_tokens.py` uses Inter font, generic blues, and lacks:
- Gold accent color (KRI uses `#C4A35A` for all emphasis/active states)
- A dedicated sidebar background token (dark navy)
- Risk-semantic trio with exact KRI values
- CSS custom properties for spatial rhythm

### 10.2 Required Token Additions

Add the following to `config/theme_tokens.py`:

```python
# Gold accent — KRI primary emphasis color
"gold_accent":        {"light": "#C4A35A", "dark": "#E8C56A"},

# Sidebar brand background — dark navy, same in both modes
"sidebar_bg":         {"light": "#0B1F3F", "dark": "#0B1F3F"},
"sidebar_text":       {"light": "#FFFFFF", "dark": "#E2E8F0"},
"sidebar_text_muted": {"light": "rgba(255,255,255,0.55)", "dark": "rgba(226,232,240,0.55)"},

# Risk semantic colors aligned to KRI values
"risk_low":           {"light": "#2E7D5B", "dark": "#68D391"},
"risk_medium":        {"light": "#D4A03C", "dark": "#FBBF24"},
"risk_high":          {"light": "#B94A48", "dark": "#FC8181"},

# App background aligned to KRI bg token
"bg_app":             {"light": "#F7F8FA", "dark": "#0E1117"},
```

### 10.3 Token Migration Map

Existing tokens that map to KRI equivalents (no value change needed, just semantic alignment):

| Current Token | KRI Equivalent | Alignment Status |
|---|---|---|
| `bg_primary.light = #FFFFFF` | `card_bg = #FFFFFF` | Exact match |
| `bg_secondary.light = #F8FAFC` | `bg = #F7F8FA` | Close enough (2 shades off) |
| `text_primary.light = #1B2A4A` | `text_primary = #1A1A2E` | Close match (navy-tinted) |
| `text_secondary.light = #666666` | `text_secondary = #6B7280` | Close match |
| `border.light = #E2E8F0` | `border = #EEF0F3` | Close match |
| `workplace.light = #117864` | `low_risk = #2E7D5B` | Replace with `risk_low` token |
| `danger_text.light = #C0392B` | `high_risk = #B94A48` | Replace with `risk_high` token |
| `warning_text.light = #B45309` | `medium_risk = #D4A03C` | Replace with `risk_medium` token |

**Action:** The `accent` token (`#1B4F72`) is currently navy, but KRI uses gold for accent. Add `gold_accent` as a separate token; use it for eyebrows, active sidebar states, card tags, and KPI left bars. Retain `accent` for link and interactive element blue.

### 10.4 CSS Custom Property Additions

Add to the `:root` block in `dashboard/components/theme.py`'s `apply_theme()`:

```css
:root {
  --kri-pad-x: 1.5rem;      /* horizontal gutter, main + sidebar */
  --kri-pad-y: 2rem;         /* vertical padding, main + sidebar */
  --kri-label-upper: 11px;   /* uppercase micro-label font size */
  --kri-label-track: 1.5px;  /* letter-spacing for uppercase labels */
}
```

### 10.5 Typography Addition

Add IBM Plex Mono for numeric/data values alongside Inter:

```css
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Inter:wght@300;400;600;700&display=swap');
```

Apply `.mono` / `.num` classes:
```css
.mono, .num {
  font-family: 'IBM Plex Mono', monospace;
  font-variant-numeric: tabular-nums;
}
```

---

## 11. Chart Abstraction Layer (Plotly Equivalent of KRI ECharts Base Options)

### 11.1 Why This Matters

KRI centralizes ECharts configuration in `get_echarts_base_options()`, `get_tooltip_style()`, and `get_axis_style()`. The current project has no equivalent — each page builds Plotly layout dicts independently, leading to inconsistent grid colors, font sizes, and hover templates.

### 11.2 Required Functions

Add to `dashboard/components/theme.py` (or a new `dashboard/components/chart_utils.py`):

```python
def get_plotly_base_layout(theme: str) -> dict:
    """Return shared Plotly layout dict — equivalent to KRI's get_echarts_base_options().
    
    Merge into every figure's layout:
        fig.update_layout(**get_plotly_base_layout(theme))
    """
    bg = get_color("bg_elevated", theme)
    grid = get_color("border_subtle", theme)
    text = get_color("text_secondary", theme)
    font_family = "Inter, SF Pro Display, -apple-system, sans-serif"
    return {
        "paper_bgcolor": bg,
        "plot_bgcolor": bg,
        "font": {"family": font_family, "size": 12, "color": text},
        "margin": {"l": 48, "r": 24, "t": 40, "b": 48},
        "xaxis": {"gridcolor": grid, "linecolor": grid, "zerolinecolor": grid},
        "yaxis": {"gridcolor": grid, "linecolor": grid, "zerolinecolor": grid},
        "legend": {"font": {"size": 11}, "bgcolor": "rgba(0,0,0,0)"},
        "hoverlabel": {
            "bgcolor": bg,
            "bordercolor": get_color("border", theme),
            "font": {"family": font_family, "size": 12},
        },
    }


def get_plotly_hover_template(label_col: str, value_col: str, unit: str = "") -> str:
    """Return standardized hover template string — mirrors KRI tooltip formatters."""
    unit_str = f" {unit}" if unit else ""
    return f"<b>%{{customdata[0]}}</b><br>{label_col}: %{{x}}<br>{value_col}: %{{y:.2f}}{unit_str}<extra></extra>"
```

### 11.3 Application

Every chart-building function in `dashboard/pages/*.py` must:
1. Call `fig.update_layout(**get_plotly_base_layout(theme))` before rendering
2. Use `default_plotly_export_config()` from `config/ui_constants.py` for export buttons
3. Wrap chart output in a `render_card_header(...)` call before `st.plotly_chart()`

---

## 12. Swedish Label Centralization

### 12.1 Current State

Swedish user-facing strings are currently scattered across page files. The prompt requires a centralized label dictionary modeled on KRI's `SWEDISH_LABELS`.

### 12.2 Target: Add to `config/constants.py`

```python
SWEDISH_LABELS = {
    # Navigation
    "nav_overview":           "Översikt",
    "nav_min_relation":       "Min Relation",
    "nav_survival_curves":    "Överlevnadskurvor",
    "nav_hazard_rates":       "Riskfunktioner",
    "nav_competing_risks":    "Konkurrerande risker",
    "nav_subgroup":           "Undergruppsanalys",
    "nav_model_validation":   "Modellvalidering",
    "nav_scb_overlay":        "SCB Aggregatdata",
    "nav_advanced":           "Avancerad analys",

    # Sidebar sections
    "nav_section_explore":    "UTFORSKA",
    "nav_section_analysis":   "ANALYS",
    "nav_section_validation": "VALIDERING",

    # Filters
    "filter_domain":          "Relationsdomän",
    "filter_education":       "Utbildningsnivå",
    "filter_region":          "Regiontyp",
    "filter_all":             "Alla",

    # Domain labels
    "domain_romantic":        "Romantiska relationer",
    "domain_workplace":       "Arbetsplatsrelationer",
    "domain_friendship":      "Vänskapsrelationer",

    # KPI labels
    "kpi_median_survival":    "Medianöverlevnad",
    "kpi_hazard_ratio":       "Riskkvot",
    "kpi_dissolution_rate":   "Upplösningsgrad",
    "kpi_sample_size":        "Urvalsstorlek",

    # Buttons and actions
    "btn_calculate":          "Beräkna",
    "btn_reset":              "Återställ",
    "btn_export":             "Exportera",
    "btn_methodology":        "Metodologi",

    # Data quality / trust
    "data_source":            "Källa: SCB Befolkningsregister",
    "data_period":            "Analysperiod: 2000–2020",
    "data_coverage":          "Täckning: 100 % av svenska relationer i registret",

    # Empty/error states
    "empty_no_data":          "Inga data tillgängliga för detta urval.",
    "empty_select_filters":   "Välj filter ovan för att visa analys.",
    "error_load_failed":      "Kunde inte ladda data. Försök igen.",
}
```

### 12.3 Migration Rule

When implementing each page:
- Replace hardcoded Swedish strings with `SWEDISH_LABELS["key"]`
- Add new keys to `SWEDISH_LABELS` before adding new UI text
- Never put Swedish strings directly in `st.markdown()`, `st.subheader()`, or chart titles

