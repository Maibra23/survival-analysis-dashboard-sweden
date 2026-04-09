"""Project-wide constants for the survival analysis dashboard."""

DOMAINS = ["romantisk", "arbetsplats", "vanskap"]

RELATIONSHIP_TYPES = [
    "romantisk_aktenskap",
    "romantisk_samboskap",
    "arbetsplats",
    "vanskap",
]

DOMAIN_LABELS = {
    "romantisk": "Romantiska relationer",
    "arbetsplats": "Arbetsplatsrelationer",
    "vanskap": "Vanskaprelationer",
}

RELATIONSHIP_TYPE_LABELS = {
    "romantisk_aktenskap": "Aktenskap",
    "romantisk_samboskap": "Samboskap",
    "arbetsplats": "Anstallning",
    "vanskap": "Vanskap",
}

EDUCATION_LEVELS = ["grundskola", "gymnasium", "hogskola_kort", "hogskola_lang"]

REGION_TYPES = ["storstadsomrade", "storre_stad", "ovriga"]

# Centralized Swedish UI copy (see docs/banking-grade-ux-redesign-plan.md §12.2)
SWEDISH_LABELS = {
    # Navigation
    "nav_overview": "Översikt",
    "nav_min_relation": "Min Relation",
    "nav_survival_curves": "Överlevnadskurvor",
    "nav_hazard_rates": "Riskfunktioner",
    "nav_competing_risks": "Konkurrerande risker",
    "nav_subgroup": "Undergruppsanalys",
    "nav_model_validation": "Modellvalidering",
    "nav_scb_overlay": "SCB Aggregatdata",
    "nav_advanced": "Avancerad analys",
    # Sidebar sections
    "nav_section_explore": "Utforska",
    "nav_section_analysis": "Analys",
    "nav_section_validation": "Validering",
    # Filters
    "filter_domain": "Relationsdomän",
    "filter_education": "Utbildningsnivå",
    "filter_region": "Regiontyp",
    "filter_all": "Alla",
    # Domain labels
    "domain_romantic": "Romantiska relationer",
    "domain_workplace": "Arbetsplatsrelationer",
    "domain_friendship": "Vänskapsrelationer",
    # KPI labels
    "kpi_median_survival": "Medianöverlevnad",
    "kpi_hazard_ratio": "Riskkvot",
    "kpi_dissolution_rate": "Upplösningsgrad",
    "kpi_sample_size": "Urvalsstorlek",
    "kpi_domains_covered": "Domäner täckta",
    # Buttons and actions
    "btn_calculate": "Beräkna",
    "btn_reset": "Återställ",
    "btn_export": "Exportera",
    "btn_methodology": "Metodologi",
    # Data quality / trust
    "data_source": "Källa: SCB Befolkningsregister",
    "data_coverage": "Täckning: 100 % av svenska relationer i registret",
    "sidebar_trust_data_date": "Data uppdaterad:",
    "sidebar_trust_session": "Säker session (XSRF)",
    "sidebar_trust_version": "Version",
    # Empty/error states
    "empty_no_data": "Inga data tillgängliga för detta urval.",
    "empty_select_filters": "Välj filter ovan för att visa analys.",
    "error_load_failed": "Kunde inte ladda data. Försök igen.",
    # Brand / overview
    "brand_subtitle": "Överlevnadsanalys · Sverige",
    "overview_eyebrow": "Överlevnadsanalys · Sverige",
    "overview_title": "Relationsöverlevnad i Sverige",
    "quick_action_compare_groups": "Jämför grupper",
    "quick_action_compare_groups_desc": "Undergruppsanalys och jämförelser.",
    "quick_action_competing": "Konkurrerande risker",
    "quick_action_competing_desc": "Kumulativa incidenser per orsak.",
    "about_project": "Om projektet",
    "snabbval_title": "Snabbval",
    "quick_action_min_relation_desc": "Personlig sannolikhet och scenarier.",
    "axis_months": "Månader",
    "axis_survival": "Överlevnad",
    # Page headers (eyebrows)
    "eyebrow_survival_curves": "Analys · Överlevnadskurvor",
    "eyebrow_hazard": "Analys · Riskfunktioner",
    "eyebrow_competing": "Analys · Konkurrerande risker",
    "eyebrow_subgroup": "Analys · Undergruppsanalys",
    "eyebrow_validation": "Validering · Modellvalidering",
    "eyebrow_scb": "Validering · SCB Aggregatdata",
    "eyebrow_advanced": "Validering · Avancerad analys",
    "eyebrow_min_relation": "Utforska · Min relation",
    # Error recovery
    "error_retry_hint": "Kontrollera att simulerad data finns under data/simulated och försök igen.",
    "expander_technical_detail": "Teknisk information",
    # Overview page
    "overview_chart_title": "Överlevnadskurvor (befolkning)",
    "overview_chart_subtitle": "Aggregerad Kaplan–Meier-översikt per relationsdomän",
    "overview_chart_tag": "KM",
    "overview_chart_caption": "Överlevnad för tre domäner. Gå till Överlevnadskurvor för konfidensband och detaljer.",
    "overview_summary_line": "Baserat på **{n:,}** simulerade relationer kalibrerade mot SCB:s officiella statistik.",
    "expander_kpi_help_title": "Vad betyder N, median och händelsefrekvens?",
    "expander_chart_help_title": "Vad visar diagrammet?",
    "kpi_observations": "Observationer",
    "kpi_median_months": "Median (mån)",
    "kpi_event_rate": "Händelsefrekvens",
    "snabbval_caption": "Välj motsvarande sida i menyn till vänster eller använd länkarna nedan.",
    "overview_expander_kpi_md": """
**N (stickprovsstorlek)**  
Antal simulerade relationer i domänen som Kaplan–Meier-kurvan bygger på. Just nu: **5 000** för romantiska och arbetsplatsrelationer, **3 000** för vänskap (standard i `scripts/simulate_swedish.py`, funktionen `generate_all_datasets`). Större N ger oftast smalare konfidensintervall och stabilare skattningar, men längre körtid när du regenererar data.

**Median (mån)**  
Tid i månader när **50 %** av kohorten upplevt en **händelse** (relation avslutad) enligt KM-kurvan.

**Händelsefrekvens**  
Andel observationer där `event_observed = 1`, dvs. relationen **avslutats** med en konkret händelse i simuleringen (resten kan vara **censurerade**).

**Ändra stickprovsstorlek**  
I `generate_all_datasets()` kan du t.ex. sätta `simulate_romantic(n=10_000, ...)` — kör sedan `python scripts/simulate_swedish.py` och ladda om appen.
""",
    "overview_expander_chart_md": """
**Hur länge håller relationerna?**

Kurvorna visar hur stor andel av relationerna som fortfarande pågår vid varje tidpunkt.

- **Y-axeln:** Andel som inte avslutats (1,0 = alla pågår).
- **X-axeln:** Månader sedan start.
- **Brant nedgång:** Många avslut under perioden.
- **Plan kurva:** Stabilare relationer över tid.
""",
    "about_project_md": """
**Vad är detta?**

Verktyg för att utforska mönster i svenska relationer med modeller kalibrerade mot SCB:s data.

**Tre relationstyper:** romantiska, arbetsplats, vänskap.

**Metod:** Kaplan–Meier, Cox m.m. Data är simulerad men kalibrerad mot svenska mönster.

**Viktigt:** Resultat på gruppnivå — inte individuella förutsägelser.
""",
    # Shared widgets
    "select_domains": "Välj domäner",
    "time_horizon_months": "Tidshorisont (månader)",
    "time_horizon_help": "Dra för att zooma in på en kortare tidsperiod",
    "summary_heading": "Sammanfattning",
    "download_csv": "Ladda ner som CSV",
    "error_data_missing_title": "Data saknas",
    "error_data_missing_body": "Simulerad data saknas. Kör först: python scripts/simulate_swedish.py",
    "empty_no_domain_title": "Ingen domän vald",
    "empty_no_domain_guidance": "Välj minst en domän i listan ovan för att visa kurvor och diagram.",
    # survival_curves
    "survival_curves_lead": "Kaplan–Meier med konfidensband, median och valfri tidszoom.",
    "survival_chart_card_title": "Överlevnadskurvor (Kaplan–Meier)",
    "survival_chart_card_sub": "Skuggade band = osäkerhetsmarginal. Streck vid median där tillämpligt.",
    "survival_chart_tag": "KM",
    "survival_chart_caption": "Skuggade band = osäkerhetsmarginal. Streck vid median där tillämpligt.",
    "survival_axis_time": "Tid (månader)",
    "survival_axis_prob": "Överlevnadssannolikhet",
    "survival_median_fmt": "Median: {m:.0f} mån",
    "survival_expander_diag": "Diagnostik",
    "survival_expander_what": "Vad visar detta?",
    "survival_download_filename": "overlevnadskurvor_sammanfattning.csv",
    "col_domain": "Domän",
    "col_n": "N",
    "col_events_d": "Händelser (D)",
    "col_median_m": "Median (mån)",
    "col_1y": "1 år (%)",
    "col_5y": "5 år (%)",
    "col_event_rate": "Händelserat (%)",
    "ph_assumption": "PH-antagande",
    "ph_broken_body": "Proportional hazards-antagandet är brutet för {covs}.",
    "ph_ok_body": "PH-antagandet uppfyllt för alla kovariater.",
    "col_covariate": "Kovariat",
    "col_p_value": "p-värde",
    "col_broken": "Brutet?",
    # hazard_rates
    "hazard_rates_lead": (
        "Nelson–Aalen-baserad risk över tid med valbar utjämning. "
        "En hög topp innebär att många relationer avslutas just då — "
        "en sjunkande kurva att relationen stabiliseras."
    ),
    "hazard_chart_card_title": "Riskfunktion h(t)",
    "hazard_chart_card_sub": "Nelson–Aalen med kärnutjämning och stegfunktion (romantiskt).",
    "hazard_chart_tag": "NA",
    "hazard_bandwidth": "Bandbredd (kärnutjämning)",
    "hazard_trace_smooth_suffix": " (slät)",
    "hazard_trace_step": "Stegfunktion (simulering)",
    "hazard_ann_divorce_peak": "Vanligaste skilsmässoperioden",
    "hazard_ann_probation": "Provanställningsperiod",
    "hazard_ann_paper_note": "Stegfunktion = simuleringsmodell, slät kurva = skattad",
    "hazard_plot_caption": "Stegfunktion (romantiskt) visar simuleringsmodell; slät kurva är skattad från data.",
    "hazard_expander_help": "Hur tolkar jag riskfunktionen?",
    "survival_expander_diag_md": """
**Vad är PH-diagnostik (Proportional Hazards)?**

Cox-modellen antar att effekten av varje riskfaktor är konstant över tid.
Till exempel: om "har barn" minskar skilsmässorisken med 20%, antar modellen
att denna minskning gäller lika mycket efter 1 år som efter 10 år.

**Så tolkar du tabellen:**
- **p-värde < 0.05** = Antagandet kan vara brutet (varning visas)
- **p-värde ≥ 0.05** = Antagandet verkar hålla

**Vad betyder det om antagandet är brutet?**
Det betyder att faktorns effekt förändras över tid. Till exempel kanske
barn har störst skyddande effekt under de första åren, men mindre effekt senare.

**Exempel:**
Om "Ålder vid giftermål" visar p-värde 0.02 och "Brutet? Ja", betyder det att
åldereffekten varierar över äktenskapets längd — kanske har ålder större betydelse
tidigt i äktenskapet än senare.
""",
    "survival_expander_what_md": """**Överlevnadskurvan** visar hur stor andel av relationerna som fortfarande
pågår vid varje tidpunkt.

- **När kurvan sjunker snabbt:** Många relationer avslutas under den perioden.
- **När kurvan planar ut:** Relationerna som finns kvar blir mer stabila.
- **Det skuggade området:** Visar osäkerhetsmarginalen i beräkningen. Tänk på det som
  "vi är ganska säkra på att det verkliga värdet ligger någonstans inom detta område."
- **Bredare band = större osäkerhet:** Ju bredare bandet är, desto mindre säkra är vi
  på den exakta sannolikheten.

---

**Praktiska tolkningsexempel:**

| Observation | Tolkning |
|-------------|----------|
| Kurvan vid 0.85 efter 24 mån | 85% av relationerna pågår efter 2 år |
| Brant fall 0-12 månader | Kritisk period — många relationer avslutas tidigt |
| Median = 72 månader | Hälften av relationerna varar minst 6 år |
| Platt kurva efter 120 mån | Relationer som varat 10 år är mycket stabila |

**Jämförelse mellan domäner:**
- *Romantiska relationer* har ofta högre överlevnad långsiktigt (färre avslutas)
- *Arbetsplatsrelationer* visar ofta brant fall tidigt (provanställning, korttidskontrakt)
- *Vänskapsrelationer* varierar kraftigt beroende på definition och mätmetod

**Exempel på användning:**
> "Om jag vill veta chansen att mitt äktenskap håller i 5 år, tittar jag på
> den romantiska kurvan vid 60 månader. Om värdet är 0.75 betyder det att
> 75% av liknande äktenskap fortfarande pågår efter 5 år."
""",
    "hazard_expander_help_md": """
**Vad visar riskfunktionen?**

Riskfunktionen visar hur stor risken är att en relation avslutas vid varje tidpunkt,
givet att den har hållit fram till dess.

**Så tolkar du kurvans form:**
- **Hög topp:** Många relationer avslutas just då (t.ex. provanställningsperiod vid 0-12 månader)
- **Sjunkande kurva:** Relationer som överlever blir mer stabila över tid
- **Platt kurva:** Konstant risk oavsett hur länge relationen varat
- **Stigande kurva:** Ökad risk över tid (ovanligt för relationer)

**Praktiska tolkningsexempel:**

| Tid | Risk (h) | Tolkning |
|-----|----------|----------|
| 6 mån | 0.012 | Hög risk — 1.2% av pågående relationer avslutas per månad |
| 24 mån | 0.005 | Lägre risk — 0.5% avslutas per månad |
| 120 mån | 0.002 | Stabil — endast 0.2% avslutas per månad |

**Kritiska perioder per domän:**

- **Romantiska relationer:**
  - År 3-5: "Seven-year itch" — den klassiska skilsmässoperioden
  - År 0-2: Anpassningsperioden med förhöjd risk

- **Arbetsplatsrelationer:**
  - Månad 0-6: Provanställning — högsta risken
  - Månad 6-12: Fortfarande instabil period
  - Efter 24 mån: Betydligt stabilare

- **Vänskapsrelationer:**
  - Första året: Avgörande om kontakten upprätthålls
  - Geografiska förändringar skapar riskspikar

**Stegfunktionen (för romantisk):**
Den streckade linjen visar den förenklade modell som används i simuleringen.
Den släta kurvan visar den verkliga skattningen från data. Om de matchar väl
har simuleringen fångat verkliga mönster.

**Skillnad mot överlevnadskurvan:**
- Överlevnadskurvan visar *andelen* relationer som fortfarande pågår
- Riskfunktionen visar *hastigheten* på avslutningar vid varje tidpunkt

**Bandbreddskontrollen:**
Flytta reglaget för att se mer eller mindre utjämnad kurva:
- Lägre bandbredd = mer detaljerad men brusigare kurva
- Högre bandbredd = jämnare men kan missa lokala toppar
""",
    # subgroup_comparison
    "subgroup_lead": "Kaplan–Meier per undergrupp med log-rank test.",
    "select_domain": "Välj domän",
    "compare_by": "Jämför efter",
    "subgroup_chart_card_title": "Överlevnad per undergrupp",
    "subgroup_chart_card_sub": "Skuggade band = konfidensintervall per grupp.",
    "subgroup_chart_tag": "KM",
    "subgroup_chart_caption": "Skuggade band visar osäkerhetsmarginal per grupp.",
    "empty_few_groups_title": "För få grupper",
    "empty_few_groups_guidance": "Det finns bara en grupp i vald uppdelning — välj en annan jämförelsevariabel.",
    "error_subgroup_prepare": "Kunde inte förbereda undergrupper.",
    "error_subgroup_km": "Kunde inte anpassa Kaplan-Meier per grupp.",
    "col_group": "Grupp",
    "col_ci95": "95% KI",
    "subgroup_logrank_line": "Log-rank p-värde: {p:.4f}",
    "subgroup_median_diff": "Skillnad i median överlevnad: {v:.0f} månader",
    "subgroup_median_diff_na": "Skillnad i median överlevnad: —",
    "alert_sig_title": "Signifikans",
    "alert_sig_ok": "p < 0,05 — skillnaden i kurvorna är statistiskt säkerställd (gruppnivå).",
    "alert_sig_no": "p ≥ 0,05 — ingen säkerställd skillnad i detta test.",
    "expander_logrank_title": "Vad är log-rank-testet?",
    "subgroup_download_filename": "undergrupp_jamforelse.csv",
    "warning_logrank": "Kunde inte beräkna log-rank test.",
    "subgroup_expander_logrank_md": """
**Vad mäter vi?**

Log-rank-testet jämför överlevnadskurvor mellan grupper för att avgöra
om skillnaderna är statistiskt säkerställda eller bara beror på slumpen.

**Så tolkar du p-värdet:**
- **p < 0.05:** Skillnaden är statistiskt signifikant — det är osannolikt att
  den beror på slumpen
- **p >= 0.05:** Vi kan inte säkerställa att det finns en verklig skillnad

**Bra att veta:**
- Ett lågt p-värde betyder inte automatiskt att skillnaden är stor eller viktig
- Stora datamängder kan ge signifikanta skillnader som i praktiken är små
- Titta alltid på kurvorna också, inte bara på p-värdet

**Exempel:**
Om p = 0.01 för jämförelse mellan storstad och landsbygd betyder det att
skillnaden i överlevnadskurvor är osannolik att bero på slumpen (endast 1% chans).
""",
    # competing_risks (shell + shared strings)
    "competing_lead": "Kumulativ incidens (Aalen–Johansen) och orsaksspecifika riskkvoter.",
    "competing_cif_card_title": "Kumulativ incidens per orsak",
    "competing_cif_card_sub": "Stackade CIF-ytor per avslutsorsak.",
    "competing_cif_tag": "CIF",
    "competing_cif_caption": "Stackade ytor visar hur olika avslutsorsaker ackumuleras över tid.",
    "competing_empty_causes_title": "Inga orsaker att visa",
    "competing_empty_causes_guidance": "Inga konkurrerande orsaker hittades i datan för vald domän.",
    "competing_axis_cif_y": "Kumulativ incidens (CIF)",
    "competing_cif_col_fmt": "CIF vid {y:.1f} år ({m} mån)",
    "competing_slider_cif_time": "Visa kumulativ incidens vid (månader)",
    "competing_slider_cif_help": "Dra för att se CIF vid olika tidpunkter",
    "competing_download_cif": "konkurrerande_risker_cif.csv",
    "competing_alert_info_title": "Om konkurrerande risker",
    "competing_alert_info_body": (
        "Till skillnad från en vanlig överlevnadskurva tar denna analys hänsyn till att relationer kan avslutas av flera olika orsaker. "
        "Om vi ignorerade konkurrerande orsaker skulle vi överskatta risken för varje enskild orsak."
    ),
    "competing_hr_subheader": "Riskfaktorer per orsak",
    "competing_select_cause": "Välj orsak",
    "competing_hr_card_title": "Orsaksspecifika riskkvoter",
    "competing_hr_card_sub": "Log-skala kring referens RK = 1.",
    "competing_hr_tag": "Cox",
    "competing_hr_axis_x": "Log(RK) (vänster = skyddande, höger = ökad risk)",
    "competing_hr_caption": "Faktorer som ökar eller minskar risken för vald orsak jämfört med övriga orsaker.",
    "competing_expander_what_cif": "Vad är konkurrerande risker?",
    "competing_expander_what_hr": "Hur tolkar jag detta diagram?",
    "error_competing_prepare": "Kunde inte förbereda data för konkurrerande risker.",
    "error_competing_cifs": "Kunde inte beräkna kumulativa incidenser.",
    "warning_cox_cause": "Kunde inte anpassa Cox-modell för vald orsak.",
    "error_cox_column": "Cox-resultatet saknar kolumn för riskkvot (exp(coef)).",
    "cox_missing_col_title": "Saknad kolumn",
    "col_cause": "Orsak",
    "competing_expander_cif_md": """
**Vad betyder detta?**

Konkurrerande risker uppstår när en relation kan avslutas av flera olika orsaker.
Till exempel kan ett äktenskap ta slut genom skilsmässa, dödsfall, eller utflyttning.

**Varför är detta viktigt?**
- Om vi ignorerar andra orsaker överskattar vi risken för varje enskild orsak
- Denna analys tar hänsyn till att alla orsaker "tävlar" om att avsluta relationen
- Det ger en mer realistisk bild av verkligheten

**Så tolkar du diagrammet:**
- Varje färgat område representerar en orsak till avslut
- Höjden visar sannolikheten att relationen avslutats av just den orsaken
- Alla områden tillsammans visar total risk för något slags avslut

**Exempel:**
Om området för "konflikt" är 0.15 vid 5 år betyder det att 15% av alla relationer
förväntas avslutas på grund av konflikt inom 5 år.
""",
    "competing_expander_hr_md": """
**Vad visar diagrammet?**

Varje stapel representerar en riskfaktor för den valda orsaken. Längden visar
hur mycket faktorn påverkar risken:

| Stapelriktning | Betydelse |
|----------------|-----------|
| **Åt höger (röd)** | Ökar risken för denna orsak |
| **Åt vänster (grön)** | Minskar risken för denna orsak |
| **Vid noll** | Ingen påverkan |

**Så läser du riskkvoten (RK):**

- **RK = 1,0**: Ingen effekt
- **RK = 1,5**: 50 % högre risk
- **RK = 2,0**: Dubbelt så hög risk
- **RK = 0,5**: Halva risken (skyddande)

**Viktigt att komma ihåg:**

Detta är en *orsaksspecifik* analys. Till skillnad från den vanliga Cox-modellen
(som mäter risk för *något* avslut) mäter denna modell risken för just den
valda orsaken medan de andra orsakerna behandlas som censurering.
""",
    # model_validation
    "model_validation_lead": "Sant mot skattat, täckningsgrad och sensitivitet över simuleringsfrön.",
    "mv_radio_show_domain": "Visa domän",
    "mv_scatter_card_title": "Sant mot skattat log(RK)",
    "mv_scatter_card_sub": "Punkter nära diagonalen innebär god återfinning av sanna log(RK).",
    "mv_scatter_tag": "Scatter",
    "mv_sensitivity_card_title": "Sensitivitetsanalys",
    "mv_sensitivity_card_sub": "Median varaktighet per frö — smal spridning = stabil skattning.",
    "mv_sensitivity_tag": "Frön",
    "mv_error_fit": "Kunde inte anpassa modeller eller skapa validering.",
    "mv_empty_validation": "Ingen valideringsdata kunde beräknas.",
    "mv_empty_domain": "Ingen data för vald domän.",
    "mv_empty_scatter": "Det finns inga giltiga punkter för sant mot skattat-diagrammet.",
    # scb_overlay
    "scb_page_lead": (
        "Jämför simulerad data med officiell svensk statistik (SCB). "
        "God överensstämmelse stärker tillförlitligheten i modellresultat."
    ),
    "scb_education_header": "Utbildningsfördelning",
    "scb_divorce_heatmap_header": "Skilsmässor per åldersgrupp och år",
    "scb_monthly_header": "Giftermål och skilsmässor per månad",
    "scb_duration_header": "Äktenskapets medelvaraktighet",
    "scb_error_simulated": "Kunde inte ladda simulerad data.",
    # advanced_explorer
    "advanced_lead": "Forest plot, PH-diagnostik, AIC-jämförelse och prediktion med kovariater.",
    "advanced_select_domain": "Välj domän",
    "advanced_forest_card_title": "Riskkvoter (forest plot)",
    "advanced_forest_card_sub": "Felstaplar visar osäkerhetsmarginal. Vertikal linje vid RK = 1.",
    "advanced_forest_tag": "Cox",
    "advanced_ph_subheader": "Schoenfeld-diagnostik (PH-antagande)",
    "advanced_aic_subheader": "Modelljämförelse (AIC)",
    "advanced_aic_card_title": "AIC per modell",
    "advanced_aic_card_sub": "Lägre AIC = bättre balans mellan passform och komplexitet.",
    "advanced_aic_tag": "AIC",
    "advanced_pred_subheader": "Prediktion med kovariater",
    "advanced_pred_card_title": "Predikterad överlevnad",
    "advanced_pred_card_sub": "Ovillkorlig överlevnad från tid noll med vald kovariatprofil.",
    "advanced_pred_tag": "Prediktion",
    "advanced_error_fit": "Kunde inte anpassa modellen för vald domän.",
    # min_relation (wizard shell)
    "min_relation_lead": "Beräkna sannolikheten att din relation varar — stegvis guide.",
    "mr_chart_card_title": "Villkorad överlevnad framåt i tid",
    "mr_chart_card_sub": "Nu-position på kurvan jämfört med populationsreferens.",
    "mr_chart_tag": "KM",
    "mr_error_compute": "Kunde inte beräkna resultatet just nu. Försök igen om en stund.",
    "mr_step2_caption": "Svara på frågorna nedan för att få din personliga uppskattning.",
    "mr_horizon": "Tidshorisont",
}

# Undergruppsvariabler per domän (visningsetikett -> kolumnnamn)
SUBGROUP_VARS: dict[str, dict[str, str]] = {
    "romantisk": {
        "Regiontyp": "region_type",
        "Samkönat par": "same_sex_couple",
        "Giftesordning": "marriage_order",
        "Utrikes född": "foreign_born_either",
    },
    "arbetsplats": {
        "Sektor": "sector",
        "Företagsstorlek": "company_size",
        "Anställningsform": "contract_type",
    },
    "vanskap": {
        "Geografisk närhet": "geographic_proximity",
        "Hur ni blev vänner": "friendship_origin",
    },
}
