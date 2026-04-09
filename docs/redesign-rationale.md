# Redesign Rationale: Swedish Survival Analysis Dashboard

> This document is a required deliverable for the UX/UI redesign. It explains every design decision, its rationale, and its expected impact. It is intended for developers, designers, and future contributors who need to understand why the interface was built the way it was.

---

## 1. Purpose

### 1.1 Why the Redesign Is Happening

The dashboard has a technically sound statistical backend — Cox proportional hazard models, Kaplan-Meier curves, competing risks, and frailty models are all correctly implemented. However, the presentation layer was built as a functional prototype, not a trusted analytical product. The current interface:

- Uses default Streamlit widgets with inconsistent CSS overrides
- Has no visual hierarchy — every page looks the same regardless of content importance
- Buries key statistical results inside expanders
- Has no institutional trust signals (attribution, methodology links, data currency)
- Lacks a unified component system — each page re-implements layout independently

The redesign aims to make the statistical substance as credible and accessible as the analysis itself.

### 1.2 What the Project Is Trying to Improve

1. **First impression:** A user opening the dashboard should immediately understand what it does and trust it as a rigorous product
2. **Navigation clarity:** A user should be able to find any analysis in under 10 seconds
3. **Result readability:** Statistical outputs should be scannable — key numbers at the top, detail on demand
4. **Engagement:** The Min Relation wizard should feel like a premium interactive experience
5. **Consistency:** Every page should feel like it belongs to the same product

---

## 2. Reference System

### 2.1 What Was Taken from `ux-ui-design-system.md`

The KRI Kontrollpanel (Kommunal Finansiell Riskindikator) design system was used as the reference. KRI is a Streamlit-based Swedish public-sector analytics dashboard with a banking/institutional aesthetic. The following patterns were studied and adopted:

| KRI Pattern | What Was Adopted |
|---|---|
| Dark navy sidebar + light main area split | Structural layout decision — creates clear spatial hierarchy |
| Gold accent (`#C4A35A`) for active/emphasis states | Active navigation states, eyebrow labels, card tag pills |
| Green/amber/red risk semantic colors | Mapped to survival analysis dissolution risk levels |
| `render_page_header(eyebrow, title, subtitle, meta)` | Template for every analysis page header |
| `render_kpi_card(label, value, unit, delta, variant)` | KPI tiles on Overview and Min Relation result |
| `render_card_header(title, subtitle, tag)` | Every chart container gets this header |
| `.kri-table` CSS pattern | Statistical results tables |
| CSS custom properties for spatial rhythm | `--kri-pad-x`, `--kri-pad-y`, `--kri-label-upper` |
| IBM Plex Mono for numeric values | All statistical numbers, percentages, years |
| `SWEDISH_LABELS` centralized label dict | All user-facing Swedish strings |
| Responsive breakpoints at 900px / 520px | Same Streamlit layout constraints apply |
| Credibility block pattern | SCB attribution + methodology link |
| Hero + stat strip landing structure | Adapted to Overview page |

### 2.2 Which Patterns Are Being Preserved

The **design logic** is preserved, not the UI appearance:

- **Hierarchy through restraint:** Important information is prominent; detail is on demand
- **Trust by attribution:** Data sources, methodology, and versioning are always visible
- **Consistency through components:** All pages share the same structural building blocks
- **Swedish-first copy:** All user-facing text is in Swedish; code identifiers stay English
- **Sidebar as navigation shell:** Dark sidebar provides identity; light main area provides readability

---

## 3. Design Principles

### Clarity
Every screen should answer one primary question. Supporting detail lives below the fold or behind an expander. Charts include titles that state the insight, not just the variable name.

### Consistency
All pages use the same `render_page_header`, `render_card_header`, and `render_kpi_card` components. No page builds its own layout from scratch. When something looks the same, it works the same.

### Hierarchy
Visual weight is proportional to information importance. KPI values are large and prominent. Chart subtitles are small and muted. Page titles are the most prominent text on the screen. Users should be able to scan the page and extract the key finding without reading body text.

### Context
No statistical output is shown without explanation. Every chart has a `render_card_header` with a subtitle explaining what it shows. Methodology is linked from the header. Confidence intervals are visible by default. Empty states explain why data is missing.

### Engagement
The interface should reward exploration. The Min Relation wizard should make the analysis feel personal and interactive. Quick action cards on the Overview page invite users to explore specific analyses. Progressive disclosure keeps the initial view clean while making depth accessible.

### Accessibility
- Reduced motion preference is respected for all CSS transitions
- Contrast ratios meet WCAG AA for all text/background combinations
- Interactive elements have visible focus states
- Screen reader landmarks are preserved (`role="banner"`, `aria-label`)

---

## 4. Changes by Area

### 4.1 Navigation

**Before:** 9 pages listed as a flat radio list in the sidebar with no grouping, icons, or hierarchy. Labels like "Undergruppsjaemfoerelse" are dense and intimidating.

**After:** Grouped sidebar with three sections (UTFORSKA / ANALYS / VALIDERING), gold brand mark (`::before` bar), active page gold left border, clean Swedish labels from `SWEDISH_LABELS`.

**Why:** Grouped navigation reduces cognitive load. Users approaching the dashboard for the first time can orient themselves by section intent rather than having to read all 9 labels. The gold active state from KRI makes the current location unambiguous.

### 4.2 Homepage / Dashboard (Overview Page)

**Before:** Mix of welcome text, metric cards, a chart, and a CTA button with no clear visual flow.

**After:** Hero strip (eyebrow + headline + lead) → 4 KPI tiles (median survival, sample size, domains covered, dissolution rate) → hero chart (population KM curve) → 3 quick action cards → "Om projektet" section at bottom.

**Why:** This matches KRI's landing page pattern which sequences the user from orientation (what is this?) → scale (how big is the data?) → capability (what can I do?) → depth (how does it work?). The hero anchors brand identity. KPI tiles give immediate statistical context before the user has selected anything.

### 4.3 Charts and Data Views

**Before:** Charts are sized inconsistently, use mismatched hover templates, have no container elevation, and titles are sometimes inside the chart and sometimes in a Streamlit subheader above it.

**After:** Every chart is wrapped with `render_card_header(title, subtitle, tag)` → `st.plotly_chart()` with `get_plotly_base_layout(theme)` applied → optional explanation expander. Export config is standardized via `default_plotly_export_config()`. Chart heights are 400–500px by default.

**Why:** The `render_card_header` wrapper creates visual grouping — users understand the chart title, its context, and its dataset source before they look at the chart. `get_plotly_base_layout` ensures consistent grid colors, fonts, and hover styles across all charts, eliminating the "each page looks different" problem.

### 4.4 Filters and Controls

**Before:** Controls are scattered across page layouts with no consistent positioning or labeling style.

**After:** Filters appear in a consistent zone: sidebar filters (relationship type, region) use `st.pills` with gold active state. Page-level filters appear in a filter bar immediately below the page header. All filter labels use `--kri-label-upper` uppercase style.

**Why:** Predictable filter placement reduces hunting. `st.pills` for relationship type matches KRI's year pills pattern and feels more intentional than radio buttons or selectboxes.

### 4.5 Typography and Spacing

**Before:** Typography is uniformly small with no weight variation. Spacing is controlled by Streamlit defaults.

**After:**
- h1: 28px, weight 600 (navy `#0B1F3F`)
- h2: 20px, weight 600
- body: 14px, weight 400
- caption / labels: 11px, uppercase, letter-spacing 1.5px
- KPI values: 32–40px, weight 600, IBM Plex Mono
- Spacing: 8px grid via `--kri-pad-x` / `--kri-pad-y` CSS variables

**Why:** Type hierarchy is the cheapest way to communicate information importance. A 28px navy heading signals "this is the page title" without requiring any color or decoration. IBM Plex Mono for numbers signals "this is a precise data value" and ensures decimal alignment in tables.

### 4.6 Colors and States

**Before:** Accent color is navy blue (`#1B4F72`). No gold in the palette. Risk semantic colors are scattered across token names (`workplace`, `danger_text`, `warning_text`) that don't reflect their visual purpose.

**After:**
- New token `gold_accent` (`#C4A35A`) for active navigation, eyebrows, and emphasis
- New token `sidebar_bg` (`#0B1F3F`) for sidebar background
- New tokens `risk_low` / `risk_medium` / `risk_high` with KRI-aligned values
- Existing `accent` (`#1B4F72`) retained for interactive links and buttons

**Why:** The gold accent creates a visual language where "gold = selected, active, or important." This is borrowed directly from KRI and is effective because it's restrained — gold appears in only a few places, so when it appears, it means something. The dark sidebar (`#0B1F3F`) creates a strong spatial frame that makes the light main area feel clean and readable by contrast.

### 4.7 Empty / Loading / Error States

**Before:** No standardized empty states. Loading is handled by Streamlit's default spinner. Errors produce raw Python exceptions in the UI.

**After:**
- Empty state: centered message + guidance text (from `SWEDISH_LABELS["empty_*"]`)
- Loading: `st.spinner()` with Swedish label; skeleton containers for chart areas
- Error: structured error card with recovery action button and muted technical detail in expander

**Why:** Empty and error states are part of the user experience, not edge cases. A user who applies a filter that returns no data should understand why and know what to do next. An error card with a recovery action is significantly more trustworthy than a raw traceback.

### 4.8 Trust and Institutional Signals

**Before:** No header bar, no methodology link, no data currency indicator, disclaimers in tiny italic text.

**After:**
- `render_brand_header()` (already partially implemented) shows product name, data update date, version, XSRF indicator on every page
- `render_footer_note(source, version)` shows data source + methodology link at page bottom
- Confidence intervals visible by default on all survival curves
- KPI cards show delta direction and comparison context

**Why:** Institutional trust is built through consistent, visible provenance. A user making decisions based on survival analysis needs to know when the data was last updated, where it came from, and how the models were built. Burying this in a "Methodology" expander ensures no one reads it.

---

## 5. Why Each Change Was Made

| Change | Rationale |
|---|---|
| Dark navy sidebar | Creates spatial identity; separates navigation from content |
| Gold accent for active states | Borrowed from KRI: restrained use means it always signals "selected/important" |
| `render_page_header` on every page | Eliminates per-page header inconsistency; eyebrow contextualizes the page within the app |
| `render_card_header` on every chart | Provides chart title, context, and dataset tag without cluttering the chart itself |
| `render_kpi_card` with left accent bar | KPI cards are the first thing users read; the accent bar color communicates variant (success/danger/info) at a glance |
| `get_plotly_base_layout` abstraction | Prevents each developer from re-implementing chart styling; ensures theme consistency |
| `SWEDISH_LABELS` dictionary | Prevents scattered Swedish strings; makes localization and copy changes safe and fast |
| IBM Plex Mono for numbers | Tabular alignment and clear visual separation of data values from labels |
| Risk-semantic color tokens (`risk_low/medium/high`) | Domain-aligned names prevent confusion when reading code; values match KRI's validated palette |
| Sidebar grouped navigation | Reduces cognitive load from 9 flat items to 3 intentional sections |
| Hero + stat strip on Overview | Users need orientation before exploration; stat strip provides immediate data scale |
| Quick action cards | Converts the Overview from a welcome screen to an entry point for specific analyses |
| `st.pills` for filters | Visually lighter than radio buttons; gold active state matches sidebar brand |
| Responsive breakpoints (900px/520px) | Same breakpoints as KRI; tested positions for Streamlit's layout system |
| `.footer-note` component | Persistent attribution ensures data provenance is never more than one scroll away |
| Confirmation for wizard reset | Prevents accidental loss of a multi-step configuration |

---

## 6. What Stayed the Same and Why

| Element | Reason Unchanged |
|---|---|
| Plotly for charts | Survival analysis charts (KM curves, CIF, hazard rates) require Plotly's statistical trace types; switching to ECharts would lose this capability |
| Dual light/dark theme | Already well-structured via `TOKENS` in `config/theme_tokens.py`; KRI is light-only but this project's dual theme is a feature |
| Lifelines statistical backend | Not a UX concern; the models are sound and unchanged |
| `dashboard/components/security.py` | Already banking-grade; unchanged |
| Min Relation wizard 3-step flow | The flow concept is correct; only the visual treatment changes |
| `config/theme_tokens.py` structure | Existing structure is extended, not replaced |
| Page groupings (9 pages) | Domain-appropriate; only the navigation presentation changes |

---

## 7. Expected Impact

### Better Engagement
- Hero + stat strip on Overview gives users immediate statistical context, making the dashboard feel "alive" before any interaction
- Quick action cards make the path from landing page to specific analysis direct and clear
- Min Relation wizard with clean cards and validation feels personal and interactive

### Faster Comprehension
- Page headers with eyebrows eliminate "where am I?" questions
- KPI cards surface the most important number in large type before charts load
- Card headers explain what each chart shows before the user reads it

### Easier Exploration
- Grouped navigation lets users move between related analyses without scanning all 9 pages
- Consistent filter placement means users know where to look for controls
- Progressive disclosure (expanders for methodology, detail) keeps pages scannable

### Stronger Decision Support
- Confidence intervals visible by default on survival curves — uncertainty is part of the analysis
- Risk semantic colors (green/amber/red) on hazard displays communicate severity at a glance
- Data currency and methodology always visible — users can assess freshness and rigor

---

## 8. Implementation Notes

### What to Build First (Priority Order)

1. **Token additions** (`config/theme_tokens.py`) — all other work depends on correct tokens
2. **CSS additions** (`dashboard/components/theme.py`) — CSS variables, typography, sidebar styling
3. **Component library** (`dashboard/components/layout.py`) — `render_page_header`, `render_card_header`, `render_kpi_card`, `render_footer_note`
4. **`get_plotly_base_layout`** (`dashboard/components/theme.py` or `chart_utils.py`) — unblocks chart consistency work
5. **`SWEDISH_LABELS`** (`config/constants.py`) — unblocks all page copy work
6. **Sidebar navigation** (`dashboard/app.py`) — gold brand mark, grouped sections, gold active state
7. **Overview page** — hero, stat strip, KPI tiles, quick action cards
8. **Analysis pages** (one at a time) — apply `render_page_header` + `render_card_header` + `get_plotly_base_layout`
9. **Min Relation wizard** — clean card UI, wizard progress indicator, validation
10. **Empty/error/loading states** — last, as they polish the edges

### What to Verify in QA

- [ ] Sidebar gold brand mark renders at all viewport widths
- [ ] Active page link has gold left border in both light and dark mode
- [ ] All KPI cards display correct variant color on left bar
- [ ] All charts use `get_plotly_base_layout` — no chart has a mismatched background color
- [ ] All charts are wrapped with `render_card_header` — no bare `st.plotly_chart()` calls
- [ ] All Swedish strings come from `SWEDISH_LABELS` — no hardcoded Swedish in page files
- [ ] Empty state appears when filter produces 0 results (not blank page)
- [ ] Error card appears on data load failure (not traceback)
- [ ] `render_brand_header` appears on every page
- [ ] `render_footer_note` appears on every analysis page
- [ ] Responsive: sidebar collapses correctly at 900px
- [ ] Dark mode: all new components (gold, sidebar, risk colors) have correct dark variants

### What to Test with Users

- Can a first-time user understand what the dashboard does within 30 seconds on the Overview page?
- Can a user find the Min Relation wizard from the Overview without reading labels?
- Does the KPI card delta direction match the user's intuition (e.g., "higher survival = good")?
- Are confidence intervals on survival curves understood as uncertainty, not errors?
- Is the grouped navigation (UTFORSKA / ANALYS / VALIDERING) intuitive for Swedish-speaking users?

---

*Document version: 1.0 — written alongside `docs/banking-grade-ux-redesign-plan.md` sections 8–12.*
*Reference: `docs/ux-ui-design-system.md` from Kommunal-Finansiell-Riskindikator repository.*
