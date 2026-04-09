# UX/UI redesign — implementation prompt

Copy as-is into a new agent session.

---

Implement the UX/UI redesign for the Swedish Survival Analysis Dashboard.

## Your references (read these first, in order)

1. `docs/banking-grade-ux-redesign-plan.md` — the full redesign plan (sections 1–12)
2. `docs/redesign-rationale.md` — the rationale behind every decision
3. `/Users/Brook/Desktop/Kommunal-Finansiell-Riskindikator/docs/ux-ui-design-system.md`
   — the KRI reference design system this redesign is modelled on

## Project structure you need to know

- `config/theme_tokens.py` — all color tokens (light/dark)
- `config/constants.py` — domain constants (add SWEDISH_LABELS here)
- `config/ui_constants.py` — APP_VERSION, PRODUCT_NAME, plotly export config
- `dashboard/components/theme.py` — CSS injection, apply_theme(), get_color()
- `dashboard/components/layout.py` — shared HTML components (render_brand_header, etc.)
- `dashboard/components/page_template.py` — page wrapper
- `dashboard/app.py` — sidebar navigation and app entry point
- `dashboard/pages/*.py` — the 9 analysis pages

## Implementation order (do not skip steps or reorder)

### Phase 1 — Foundation (no page changes yet)

1. **Tokens** (`config/theme_tokens.py`)
   Add these keys to the TOKENS dict:
   - `gold_accent`: light `#C4A35A`, dark `#E8C56A`
   - `sidebar_bg`: light `#0B1F3F`, dark `#0B1F3F`
   - `sidebar_text`: light `#FFFFFF`, dark `#E2E8F0`
   - `sidebar_text_muted`: light `rgba(255,255,255,0.55)`, dark `rgba(226,232,240,0.55)`
   - `risk_low`: light `#2E7D5B`, dark `#68D391`
   - `risk_medium`: light `#D4A03C`, dark `#FBBF24`
   - `risk_high`: light `#B94A48`, dark `#FC8181`
   - `bg_app`: light `#F7F8FA`, dark `#0E1117`

2. **Swedish labels** (`config/constants.py`)
   Add the full `SWEDISH_LABELS` dict from plan section 12.2.

3. **CSS and typography** (`dashboard/components/theme.py`)
   In `apply_theme()`:
   - Add Google Fonts import for IBM Plex Mono (weights 400, 500) alongside Inter
   - Add to `:root` block: `--kri-pad-x: 1.5rem`, `--kri-pad-y: 2rem`,
     `--kri-label-upper: 11px`, `--kri-label-track: 1.5px`
   - Add `.mono, .num` CSS class: IBM Plex Mono, tabular-nums
   - Add `.eyebrow` CSS class: font-size var(--kri-label-upper), letter-spacing
     var(--kri-label-track), text-transform uppercase, color gold_accent token
   - Style the sidebar: background sidebar_bg token, width 260px min-width
   - Style sidebar links: dark-on-dark fix, hover tinted bg, active page gets
     3px gold left border + tinted gold background
   - Add `.risk-pill` CSS with `.risk-pill--low`, `.risk-pill--medium`,
     `.risk-pill--high` variants using risk_low/medium/high tokens
   - Add `.kri-table` CSS: thead uppercase with `--kri-label-upper`,
     navy bottom border on header row, `.num` right-aligned mono, row hover

4. **Chart abstraction** (`dashboard/components/theme.py`)
   Add two functions below the existing helpers:
   - `get_plotly_base_layout(theme: str) -> dict` — returns shared Plotly layout
     dict (paper_bgcolor, plot_bgcolor, font, margin, gridcolor, hoverlabel).
     See plan section 11.2 for the exact implementation.
   - `get_plotly_hover_template(label_col, value_col, unit) -> str` — returns
     standardized hover template string.

5. **Component library** (`dashboard/components/layout.py`)
   Add or update these functions:
   - `render_page_header(eyebrow: str, title: str, subtitle: str, meta: str = "")`:
     `.page-header` flex row, left side has `.eyebrow` + `h1.page-title` (navy 28px
     weight 600) + `.page-sub` (text_secondary 14px), right side has `.header-meta`
     (large light-weight year/period + "Analysperiod" mono uppercase label)
   - `render_card_header(title: str, subtitle: str = "", tag: str = "")`:
     `.card-header` flex row with bottom border, left side `.card-title` +
     `.card-subtitle`, right side `.card-tag` mono uppercase pill
   - `render_kpi_card(label, value, unit="", delta="", delta_direction="flat",
     variant="primary", tooltip="")`:
     `.kpi-card` div with `::before` 3px left accent bar colored by variant
     (primary=accent, gold=gold_accent, danger=risk_high, success=risk_low).
     Inner: `.kpi-label` uppercase, `.kpi-value` + `.kpi-unit` (IBM Plex Mono
     32px weight 600), `.kpi-delta` with `delta-up`/`delta-down`/`delta-flat`
     classes using risk_low/risk_high/text_secondary colors
   - `render_footer_note(source: str, version: str)`:
     `.footer-note` div with top border, flex wrap, small tertiary text,
     `code` styling for version badge

### Phase 2 — Sidebar and navigation (`dashboard/app.py`)

6. Replace flat radio navigation with grouped sidebar:
   - Add `.brand-mark` block: gold `::before` bar (4px × 16px), white bold
     product name, muted subtitle line
   - Add nav section headers using `.nav-section` CSS class (UTFORSKA / ANALYS /
     VALIDERING) from `SWEDISH_LABELS`
   - Group pages: UTFORSKA → Översikt, Min Relation; ANALYS → Överlevnadskurvor,
     Riskfunktioner, Konkurrerande risker, Undergruppsanalys; VALIDERING →
     Modellvalidering, SCB Aggregatdata, Avancerad analys
   - Use `st.sidebar.page_link()` for each page with Swedish labels from
     `SWEDISH_LABELS`
   - Add sidebar footer: `SWEDISH_LABELS["data_source"]` + `SWEDISH_LABELS["data_period"]`

### Phase 3 — Overview page (`dashboard/pages/overview.py`)

7. Rebuild page layout:
   - Hero strip: `render_page_header(eyebrow="Överlevnadsanalys · Sverige",
     title="Relationsöverlevnad i Sverige", subtitle=SWEDISH_LABELS["data_source"],
     meta=SWEDISH_LABELS["data_period"])`
   - 4 KPI tiles in `st.columns(4)` using `render_kpi_card`:
     median survival, sample size, domains covered, dissolution rate
   - Population KM curve chart wrapped in `render_card_header` +
     `fig.update_layout(**get_plotly_base_layout(theme))`
   - 3 quick action cards (st.container with border) pointing to Min Relation,
     Jämför grupper, Konkurrerande risker
   - `render_footer_note(SWEDISH_LABELS["data_source"], APP_VERSION)` at bottom

### Phase 4 — Analysis pages (apply consistently to all)

8. For each of these pages apply the standard shell:
   `overview.py`, `hazard_rates.py`, `competing_risks.py`, `min_relation.py`,
   `scb_overlay.py`, `advanced_explorer.py`

   Each page must follow this structure:

   ```
   render_brand_header()          ← already exists, verify it's called
   render_page_header(...)        ← add with appropriate eyebrow/title/subtitle
   [filter bar if applicable]
   render_card_header(...)        ← wrap every chart
   st.plotly_chart(fig, ...)      ← fig must have get_plotly_base_layout applied
   [expander for methodology]
   render_footer_note(...)        ← at bottom
   ```

   Replace any hardcoded Swedish strings with `SWEDISH_LABELS["key"]`.

### Phase 5 — Empty, error, and loading states

9. In `dashboard/components/layout.py` add:
   - `render_empty_state(message: str, guidance: str = "")`: centered div with
     muted icon placeholder, message text, guidance text
   - `render_error_card(message: str, technical_detail: str = "")`: red-tinted
     card with recovery suggestion and optional expander for detail

10. In each page, wrap data-dependent sections:
    - If filtered data is empty → call `render_empty_state(SWEDISH_LABELS["empty_no_data"])`
    - If data load fails → call `render_error_card(SWEDISH_LABELS["error_load_failed"])`

## Constraints

- Do NOT change any statistical computation, model fitting, or data loading logic
- Do NOT change `dashboard/components/security.py`
- Do NOT change `config/schema.yaml` or `config/true_parameters.json`
- Do NOT switch Plotly to ECharts — the survival analysis traces require Plotly
- Preserve the dual light/dark theme — all new tokens must have both light and dark values
- All new CSS goes inside `apply_theme()` in `dashboard/components/theme.py` —
  no inline styles in page files except where Plotly requires hex values directly
- All new Swedish strings go into `SWEDISH_LABELS` before use — never hardcode Swedish in pages
- Keep `render_brand_header()` unchanged — it already meets the trust requirement

## Verification after each phase

After each phase, run:

```bash
cd /Users/Brook/Desktop/survival-analysis-dashboard-sweden
streamlit run dashboard/app.py --server.headless true &
sleep 3 && curl -s http://localhost:8501 | grep -c "streamlit" && kill %1
```

This confirms the app starts without import errors. Fix any error before moving to the next phase.

## Success criteria

- [ ] App starts without errors on `streamlit run dashboard/app.py`
- [ ] Sidebar shows dark navy background with gold brand mark
- [ ] Active page has gold left border in sidebar
- [ ] All 9 pages have `render_page_header` with eyebrow + title + subtitle
- [ ] All charts are wrapped with `render_card_header`
- [ ] All charts have `get_plotly_base_layout(theme)` applied
- [ ] No hardcoded Swedish strings in page files (all from SWEDISH_LABELS)
- [ ] KPI cards appear on Overview with left accent bar variant colors
- [ ] Empty state renders when filter returns 0 rows
- [ ] Error card renders on data load failure
- [ ] `render_footer_note` appears on every analysis page
- [ ] Dark mode: all new components (gold, sidebar, risk colors) render correctly

---

## Notes for using this prompt

- Give it to a new agent session via superpowers:subagent-driven-development (one phase per subagent) or
  superpowers:executing-plans (inline with checkpoints)
- The KRI file at `/Users/Brook/Desktop/Kommunal-Finansiell-Riskindikator/docs/ux-ui-design-system.md` is local — the
  agent can read it directly
- Phase 1 is the only hard dependency — all other phases can proceed once tokens, labels, CSS, and components exist
- If running manually, the verification command after each phase is the fastest way to catch import errors before
  they compound
