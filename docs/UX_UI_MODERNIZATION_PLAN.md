# UX/UI Modernization Plan

Status: audit completed and implementation executed on branch `ux-ui-modernization`.
Scope: presentation layer only (`dashboard/`, `config/theme_tokens.py`, `config/constants.py` copy, `.streamlit/config.toml`).
Statistical formulas, data generation, model fitting, schemas and true parameters are unchanged.

Reference: Juridikverkstan `design_system.md` (palette, serif headings, system fonts only, no emoji or glyph icons, proximity based spacing, one primary action per view).

## 1. Baseline audit

The audit was done against commit `751db2f` with 100 passing tests and the Swedish UI verifier passing.
Baseline screenshots of all nine pages were captured before any change.

### 1.1 What already exists and is retained

| Area | Existing implementation | Decision |
|---|---|---|
| Navigation | `st.navigation` with hidden default nav, custom grouped `st.page_link` list (UTFORSKA, ANALYS, VALIDERING) in `app.py` | Keep the router and `NAV_CONFIG`; restyle and add brand and provenance block |
| Theme | Light and dark tokens in `config/theme_tokens.py`, session toggle, CSS injection in `theme.py` | Keep the API (`get_color`, `apply_theme`, `ensure_theme`, `render_theme_toggle`, `get_plotly_base_layout`); replace palette and CSS |
| Components | `render_page_header`, `render_card_header`, `render_kpi_card`, `render_plotly_chart_box`, `render_alert_card`, `render_empty_state`, `render_error_card`, `render_skeleton_chart`, `render_footer_note`, `render_trust_footer` | Keep names for compatibility, refine output, add missing components |
| Security | `safe_error`, `safe_warning`, `escape_html`, `validate_domain`, XSRF on, upload limit | Keep, and tighten (see 1.5) |
| Caching | `st.cache_data` for data, `st.cache_resource` for fitted models per page | Keep unchanged |
| Export | Plotly PNG export through modebar config | Keep, apply to every chart |

### 1.2 Components to improve

* `render_page_header` repeats the product name above every page and the eyebrow repeats the navigation group. It is replaced by a section identifier, a serif page title, a constrained lead and a provenance chip row.
* `render_kpi_card` uses colored accent bars that imply good or bad (red bar on dissolution rate). Neutral cards with explicit units are used instead.
* `render_plotly_chart_box` relies on a global `:has()` selector on Streamlit internals to fake a chart card. Replaced by `st.container(border=True)`, a supported API.
* `render_alert_card` uses glyph icons (warning sign, check mark). Replaced by text labels and color plus wording, never color alone.
* `render_empty_state` uses an emoji. Removed.
* Snabbval cards on Översikt render the page name twice (heading and link).

### 1.3 Duplicated or inconsistent styling

* `theme.py` holds 1 300 lines of CSS, roughly 300 of them targeting AG Grid, BaseWeb and `section.main` internals that differ between Streamlit versions. Several selectors target `section.main`, which no longer exists in Streamlit 1.5x, so the dark mode overrides silently do nothing.
* Inline styles with hard coded colors are spread over `layout.py` (`render_trust_footer`, `render_alert_card`, `render_empty_state`, `render_skeleton_chart`).
* Fonts load from Google Fonts CDN (Inter, IBM Plex Mono). This is a third party request on every page view and differs from the reference design that uses system stacks only.
* `.streamlit/config.toml` palette does not match the CSS palette, so native Streamlit widgets use a different blue.
* Each page builds its own Plotly layout with ad hoc margins, legend positions and heights.
* `DOMAIN_LABELS`, `DOMAIN_TOKENS` and `CAUSE_LABELS` are redefined locally in several pages.

### 1.4 Information hierarchy issues per page

| Page | Issue |
|---|---|
| Översikt | KPI "Medianöverlevnad 110,6 mån" is the arithmetic mean of three domain medians. "Upplösningsgrad 50,8 %" is the mean event proportion across unrelated domains. Neither is a meaningful population figure. "Domäner täckta: 3" is not an insight. No censoring, no number at risk, no CI on the main chart. |
| Min Relation | Emoji buttons, sliders without context, no input summary. The dashed "Befolkning" reference line is computed as personal probability minus 0,08, which is fabricated. The horizon table shows "95 % KI" computed as probability minus 0,11 and plus 0,09, which is fabricated. Risk bars flip direction for covariates the person does not have, so absent risk factors are labelled protective. The simulated data disclaimer is only in the footer. |
| Överlevnadskurvor | Good base. Missing censoring marks, number at risk table and fixed time comparison. Medians are annotated without CI. |
| Riskfunktioner | No confidence band, axis has no unit, bandwidth has no explanation of its unit. No cumulative hazard view. The romantic step function is labelled as the simulation model but the hard coded hazards differ from the simulator configuration; it must be labelled as an illustrative reference. |
| Konkurrerande risker | CIFs are drawn as a stacked area chart, which hides each curve's own shape and its CI. No event free probability. Table lacks CI. |
| Undergruppsjämförelse | Log-rank p value is shown first and with a success color when p is below 0,05. For more than two groups the existing function compares only the first two groups, but the label says nothing about it. No effect sizes, no event counts, no forest plot. |
| Modellvalidering | No separation between parameter recovery, internal diagnostics and external validation. "Täckningsgrad" thresholds use alarm colors. Sensitivity chart labels raw median observed duration as "median varaktighet" without saying it ignores censoring. No calibration or discrimination figure. |
| SCB Aggregatdata | Charts lack source, period, population and unit labels. The duration chart caption says "vid skilsmässa" while the SCB table covers marriages dissolved by divorce or death; the help text claims about 11,5 years while the data show about 31 years. The monthly series uses string periods so the time axis is categorical. |
| Avancerad analys | Every control visible at once, AIC shown as bars of nearly identical height (differences are invisible), no ΔAIC or Akaike weights, prediction shown without uncertainty explanation. |

### 1.5 Trust and provenance problems (highest priority)

* `data_source` reads "Källa: SCB Befolkningsregister" and `data_coverage` reads "Täckning: 100 % av svenska relationer i registret". Both are false: individual level data are simulated. These strings appear on every page.
* The trust footer says results are "Relevant för beslut på gruppnivå", which suggests decision use.
* Pages pass `str(exception)` into a "Teknisk information" expander, which leaks internal paths and schema details to public users despite `safe_error`.
* The sidebar link "Liveversion (Streamlit Cloud)" points to the app itself.

### 1.6 Charts to improve, replace or supplement

| Chart | Action |
|---|---|
| Översikt KM | Supplement: CI bands, censoring marks, median markers, number at risk table, line styles |
| Överlevnadskurvor KM | Supplement as above plus fixed time comparison table and chart |
| Hazard | Supplement: CI band from lifelines smoothed hazard CI, cumulative hazard tab |
| Stacked CIF | Replace with separate Aalen-Johansen curves with CI, add event free curve and selected time table |
| Cause specific HR bars | Replace with forest plot (HR with CI on log axis) |
| Subgroup KM | Supplement with forest plot of univariable Cox HR versus reference group and an omnibus log-rank test |
| Validation scatter | Keep, add CI whiskers in both domains, coverage strip, and a separate recovery error chart |
| Validation sensitivity | Keep as small multiples, label metric correctly, add event proportion |
| Calibration | New: predicted versus observed survival by risk decile at a chosen horizon (internal, apparent calibration) |
| SCB monthly | Replace categorical axis with a true date axis, small multiples per series |
| SCB duration bars | Replace with a line chart, it is a temporal series |
| AIC bars | Replace with ΔAIC table and Akaike weights |
| Min Relation | Real population reference curve, CI band without point markers, scenario overlay |

### 1.7 Missing interaction patterns

* No fixed time inspection on survival curves.
* No what-if comparison that changes one variable and shows both curves.
* No input summary before calculation.
* No confirmation before resetting the Min Relation workflow.
* Tables cannot be exported consistently.

### 1.8 Accessibility and responsive problems

* Gold `#C4A35A` text on white is about 2,4:1.
* Tertiary text `#AAAAAA` on white is about 2,3:1 and is used for captions.
* Focus styles exist only for some elements.
* Color is the only difference between domain curves.
* Wide fixed left margins in charts (140 to 180 px) overflow on phones.
* Sidebar width is fixed at 260 px with `!important`, which fights Streamlit's mobile drawer.

## 2. Design foundation

### 2.1 Tokens

| Token | Light | Dark | Use |
|---|---|---|---|
| bg_app | #FAF7F2 | #12161D | Page canvas |
| bg_elevated | #FFFFFF | #1A2029 | Cards, charts |
| text_primary | #1A2332 | #E8E4DC | Body and headings |
| text_secondary | #4A5260 | #B9B4AA | Secondary copy |
| text_tertiary | #6B6459 | #9C978D | Metadata (5,5:1 on white) |
| accent | #2C5F8A | #7FB0DA | Primary blue |
| gold_accent | #B8860B | #D4A63A | Lines, rules, active marker only |
| gold_text | #8A6608 | #E2BE6A | Gold used as text |
| border | #E5E0D8 | #2C3440 | Rules and card borders |
| success | #2E7D4F | #6CC08E | Status |
| warning | #8A6914 | #E2BE6A | Status |
| danger | #B3402A | #E8826D | Status |
| sidebar_bg | #0B1F3F | #0B1F3F | Navigation |

Domain colors: Romantisk `#2C5F8A`, Arbetsplats `#2E7D4F`, Vänskap `#B3402A` in light mode, each paired with a distinct line dash (solid, dash, dot) so curves remain distinguishable in grayscale and for color vision deficiency.

### 2.2 Typography and spacing

* Serif (Georgia stack) for page titles, section headings and long methodological text.
* System sans for controls, labels, tables and navigation.
* System monospace for statistical values and coefficients.
* Scale: page title 30 px, section 22 px, card 18 px, body 16 px, metadata 13 px, statistical values 30 px.
* Spacing scale 4, 8, 12, 16, 24, 32, 48 px. Space within a group is always smaller than space between groups.
* Long text capped at 46 rem.
* No CDN fonts.

### 2.3 Page structure

Every page: section identifier, title, lead, controls, main analysis, supporting figures and tables, methodology panel, provenance footer.

## 3. Component architecture

New and refined components in `dashboard/components/`:

| Module | Contents |
|---|---|
| `theme.py` | Tokens as CSS variables, minimal stable selectors, Plotly base layout |
| `layout.py` | Page header, section heading, KPI card, statistical summary card, provenance chips, methodology panel, filter bar, professional table, status badge, empty, error and loading states, confirmation dialog, page footer, disclaimer |
| `charts.py` | Shared Plotly theme, KM figure with CI, censoring and number at risk, forest plot, CIF figure, line chart helpers, export config |
| `formatting.py` | Swedish number, percent and interval formatting |

New computation helpers in `models/derived_metrics.py` derive display summaries from fitted lifelines objects (number at risk, KM at fixed times with CI, median CI, omnibus log-rank, univariable subgroup Cox, calibration by decile, Akaike weights, covariate contribution relative to the mean profile). Existing model functions are reused and not modified.

## 4. Implementation sequence

1. Audit, baseline screenshots, this document.
2. Tokens, config.toml, CSS rewrite, component library, chart module, formatting module.
3. Sidebar, page header, Översikt with corrected statistics.
4. Min Relation: selection cards, grouped inputs, summary, result with real population reference, real interval table, contribution chart and what-if comparison.
5. Six analysis and validation pages.
6. QA: test suite, new UI tests, AppTest smoke tests for all routes, verifier, light and dark, desktop and mobile screenshots, numerical comparison against the baseline implementation.

## 5. Risks

* Streamlit internal DOM can change. Mitigation: style only `data-testid` hooks that are part of the documented testing surface, and rely on `config.toml` for native widgets.
* Some derived summaries (calibration on 10 000 rows) cost time. Mitigation: `st.cache_data` keyed on domain and horizon.
* Several pages previously showed approximate numbers that were not model output. These are removed rather than restyled, so a few visible numbers change on purpose. Each is listed in section 6.

## 6. Intentional visible number changes

| Location | Before | After | Reason |
|---|---|---|---|
| Översikt KPI | Mean of three medians (110,6 mån) | Per domain median with 95 % CI | A mean of medians across domains is not a median of anything |
| Översikt KPI | Mean event proportion (50,8 %) | Per domain events, censored and proportion | Cross domain average has no population meaning |
| Min Relation reference curve | Personal curve minus 0,08 | Model prediction for the mean covariate profile | Previous line was fabricated |
| Min Relation horizon table CI | Probability minus 0,11 and plus 0,09 | Interval returned by `predict_conditional_survival` | Previous interval was fabricated |
| Min Relation factor bars | Direction flipped when the person lacks the factor | Contribution of each covariate relative to the mean profile, from model coefficients | Previous bars labelled absent risks as protective |

All other model outputs are numerically identical to the baseline. This is verified by `tests/test_presentation_parity.py`.

## 7. Implementation outcome

### 7.1 Summary

* Design foundation: new token set (Juridikverkstan palette, derived dark theme), `config.toml` aligned with the palette, system fonts only, CSS rewritten from about 1 300 lines of fragile selectors to a token-driven sheet built on `data-testid` hooks and the app's own `sa-` classes.
* Shared components: page header with provenance chips, section heading, neutral KPI card, statistical summary card, navigation card, notices with text labels, status badges, professional HTML table with CSV export, empty, error and loading states, confirmation dialog, methodology panel, filter bar, provenance footer. Old function names are kept as compatibility wrappers.
* Shared Plotly theme and builders (`charts.py`): Kaplan-Meier with CI, censoring marks, medians and an aligned number-at-risk table; forest plot; curves with CI bands; decimal comma; PNG export at 2x; color plus dash plus marker for every series.
* Navigation: hidden router, sidebar with brand, three groups, accessible active state (`aria-current`), theme toggle and data, version and methodology block. Removed the false "SCB Befolkningsregister" and "100 % av svenska relationer" claims.
* Översikt: per-domain summaries with medians and CIs instead of cross-domain averages, coverage table, KM figure with risk table, interpretation, navigation cards, visible limitations.
* Min Relation: selection cards, grouped inputs with help text, live input summary listing fixed covariates, disclaimer before results, result card that separates estimate and interval, trajectory with model-based population reference, covariate contribution chart, one-variable what-if comparison plus the original preset scenarios, horizon table with model intervals, method tab, reset confirmation.
* Analysis and validation pages rebuilt around their statistical purpose (see 1.6). New views: fixed-time comparison, hazard CI and cumulative hazard, bandwidth sensitivity, separate CIFs with event-free probability and composition at a chosen time, subgroup forest plot and omnibus log-rank, parameter recovery error plot, calibration by risk decile, C-index table, seed stability small multiples, SCB metadata blocks, ΔAIC and Akaike weights, covariate selection and prediction form.

### 7.2 Changed and added files

Modified: `.streamlit/config.toml`, `config/constants.py`, `config/theme_tokens.py`, `config/ui_constants.py`, `dashboard/app.py`, `dashboard/components/layout.py`, `dashboard/components/theme.py`, all nine files in `dashboard/pages/`.

Added: `dashboard/components/charts.py`, `dashboard/components/formatting.py`, `models/derived_metrics.py`, `scripts/capture_all_pages.py`, `docs/UX_UI_MODERNIZATION_PLAN.md`, `docs/screenshots/`, `tests/test_ui_design_system.py`, `tests/test_derived_metrics.py`, `tests/test_presentation_parity.py`, `tests/test_app_routes.py`.

Unchanged: everything under `models/survival_models.py`, `models/competing_risks.py`, `scripts/` (except the new capture script), `config/true_parameters.json`, `config/schema.yaml` and `data/`.

### 7.3 Verification

* Test suite: 210 passed (100 existing, 110 new). New tests cover WCAG contrast of every text token in both themes, absence of CDN fonts, emoji and false provenance strings, HTML escaping in components, Swedish number formatting, agreement of derived summaries with lifelines, parity of page numbers with the original model functions, a drift check between the hazard page's simulator baseline and `simulate_swedish.py`, and headless rendering of all nine routes (light and dark) including the full Min Relation flow.
* `scripts/verify_swedish_ui.py`: pass.
* Screenshots of every page in light and dark mode at 1440 px and at 390 px: `docs/screenshots/README.md`.

### 7.4 Remaining limitations

* Dark mode is applied with CSS on top of a light `config.toml`, because Streamlit cannot switch config themes per session. A few native details (unchecked radio circles, the slider track) keep light styling.
* Confidence intervals for conditional survival and the Advanced prediction come from the existing approximation in `predict_survival_curve`; they are labelled as approximate rather than recomputed.
* For more than two groups, the original `run_log_rank_test` compares only the first two groups. It is still shown, clearly labelled, next to the new omnibus test.
* The sensitivity file stores median observed duration and event proportion per seed, not model performance, so model performance across seeds cannot be shown without rerunning the simulation.
* Calibration and C-index are apparent (in-sample). There is no hold-out set and no external data.
* Keyboard focus styling relies on Streamlit's own widgets plus outline rules; a full screen reader audit has not been performed.

### 7.5 Recommended next steps

1. Store C-index and Brier score per seed in `run_sensitivity` so that performance across seeds can be plotted.
2. Add a hold-out split or bootstrap optimism correction for calibration and discrimination.
3. Replace the approximate conditional CI with a delta method or bootstrap interval in the model layer, behind a test.
4. Run an assisted screen reader audit (NVDA, VoiceOver) and tune the remaining native widgets.
5. Add visual regression snapshots in CI using `scripts/capture_all_pages.py`.
