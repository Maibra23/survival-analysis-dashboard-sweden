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

