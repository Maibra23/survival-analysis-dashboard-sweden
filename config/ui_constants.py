"""Shared UI labels and domain configuration for the dashboard.

Centralizes DOMAIN_CONFIG, COVARIATE_LABELS, and product metadata so pages stay consistent.
"""

from __future__ import annotations

from pathlib import Path
from datetime import datetime

# Product metadata (align with pyproject.toml when releasing)
APP_VERSION = "0.1.0"
PRODUCT_NAME = "Svensk Relationsanalys"
METHODOLOGY_PATH = "METHODOLOGY.md"
# Public documentation (GitHub main branch)
DOCUMENTATION_ROOT = (
    "https://github.com/Maibra23/survival-analysis-dashboard-sweden/blob/main"
)
METHODOLOGY_URL = f"{DOCUMENTATION_ROOT}/{METHODOLOGY_PATH}"

# Canonical domain keys used across loaders and models
DOMAIN_KEYS = ("romantisk", "arbetsplats", "vanskap")

# Plotly / theme token key per domain
DOMAIN_CONFIG: dict[str, dict[str, str]] = {
    "romantisk": {"label": "Romantisk", "token": "romantic"},
    "arbetsplats": {"label": "Arbetsplats", "token": "workplace"},
    "vanskap": {"label": "Vänskap", "token": "friendship"},
}

DOMAIN_LABELS: dict[str, str] = {
    "romantisk": "Romantisk",
    "arbetsplats": "Arbetsplats",
    "vanskap": "Vänskap",
}

# Domain descriptions for selection cards and summaries (no icons or emoji).
DOMAIN_META: dict[str, dict[str, str]] = {
    "romantisk": {
        "icon": "",
        "desc": "Äktenskap eller samboskap",
        "long": "Äktenskap och samboskap. Avslut genom skilsmässa, separation, dödsfall eller emigration.",
        "event": "skilsmässa, separation, dödsfall eller emigration",
        "calibration": "Kalibrerad mot SCB:s aggregat för giftermål och skilsmässor",
    },
    "arbetsplats": {
        "icon": "",
        "desc": "Anställning och arbetsgivare",
        "long": "Anställningens varaktighet hos en arbetsgivare. Avslut genom uppsägning, pension eller avslutad visstid.",
        "event": "uppsägning, pension, avslutad visstid eller annan avgång",
        "calibration": "Simulerad med antaganden om svensk arbetsmarknad",
    },
    "vanskap": {
        "icon": "",
        "desc": "Vänskapsrelationer över tid",
        "long": "Vänskapers varaktighet. Avslut genom geografisk distans, konflikt eller förändrad livssituation.",
        "event": "distansering, konflikt eller förändrad livssituation",
        "calibration": "Helt simulerad, ingen SCB-källa finns för kalibrering",
    },
}

# ---------------------------------------------------------------------------
# Data provenance (shown in page headers, figure notes and footers)
# ---------------------------------------------------------------------------
PROVENANCE: dict[str, str] = {
    "observed": "Observerad SCB-statistik",
    "simulated": "Simulerad individdata",
    "model": "Modellresultat",
}
SIMULATED_SOURCE_NOTE = (
    "Simulerad individdata (n = 10 000 per domän) kalibrerad mot aggregerad statistik från SCB. "
    "Ingen verklig individdata används."
)
SIMULATED_PERIOD_NOTE = "Simulerade kohorter med startår mellan 2010 och 2019"
SCB_SOURCE_NOTE = "SCB Statistikdatabasen (pxweb API), hela riket"
CONFIDENCE_LEVEL_NOTE = "95 % konfidensintervall"
MODEL_LABELS: dict[str, str] = {
    "km": "Kaplan-Meier (lifelines)",
    "na": "Nelson-Aalen med kärnutjämning (lifelines)",
    "cox": "Cox proportionell hasard (lifelines)",
    "aj": "Aalen-Johansen kumulativ incidens",
    "cs_cox": "Orsaksspecifik Cox",
    "aft": "Parametriska AFT-modeller (Weibull, lognormal, loglogistisk)",
}

# Merged covariate labels (Swedish), single source for forest plots, risk bars, tables
COVARIATE_LABELS: dict[str, str] = {
    # Romantiskt
    "age_at_marriage": "Ålder vid giftermålet",
    "education_mismatch": "Utbildningsskillnad",
    "has_children": "Har barn",
    "same_sex_couple": "Samkönat par",
    "foreign_born_either": "Utrikes född (någon)",
    "region_storstadsomrade": "Storstadsområde",
    "marriage_order_2plus": "Andra+ giftermålet",
    # Arbetsplats
    "sector_privat": "Privat sektor",
    "age_at_start": "Ålder vid anställning",
    "education_hogskola": "Högskoleutbildning",
    "company_storforetag": "Storföretag",
    "foreign_born": "Utrikes född",
    "contract_visstid": "Visstidsanställning",
    # Vänskap
    "geographic_annat_lan": "Annat län",
    "contact_frequency": "Kontaktfrekvens",
    "origin_foreningsliv": "Via föreningsliv",
    "age_at_formation": "Ålder vid vänskapens början",
}

# Validation / advanced explorer domain labels (same keys as DOMAIN_CONFIG)
DOMAIN_LABELS_FOR_FILTER = {
    "romantisk": "Romantisk",
    "arbetsplats": "Arbetsplats",
    "vanskap": "Vänskap",
}


def get_data_currency_date(project_root: Path | None = None) -> str:
    """Return YYYY-MM-DD based on newest CSV mtime under data/simulated (fallback 'saknas')."""
    root = project_root or Path(__file__).resolve().parents[1]
    sim_dir = root / "data" / "simulated"
    try:
        csvs = list(sim_dir.glob("*.csv"))
        if not csvs:
            return "saknas"
        latest = max(f.stat().st_mtime for f in csvs if f.is_file())
        return datetime.fromtimestamp(latest).strftime("%Y-%m-%d")
    except (OSError, ValueError):
        return "saknas"


DISCLAIMER_SHORT = (
    "Utbildande illustration baserad på simulerad data. Inte en validerad prognos för enskilda "
    "personer och inte en certifierad risk- eller beslutsmodell."
)


def default_plotly_export_config(filename: str, height: int = 600, width: int = 1000) -> dict:
    """Standard Plotly modebar export options."""
    return {
        # Keep the UI clean/banking-grade: only show export on hover.
        "displayModeBar": "hover",
        "displaylogo": False,
        "modeBarButtonsToRemove": [
            "select2d",
            "lasso2d",
            "zoom2d",
            "pan2d",
            "zoomIn2d",
            "zoomOut2d",
            "autoScale2d",
            "resetScale2d",
            "hoverClosestCartesian",
            "hoverCompareCartesian",
            "toggleSpikelines",
        ],
        "toImageButtonOptions": {
            "format": "png",
            "filename": filename,
            "height": height,
            "width": width,
            "scale": 2,
        }
    }
