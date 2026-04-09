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

DOMAIN_META: dict[str, dict[str, str]] = {
    "romantisk": {"icon": "\u2764", "desc": "Äktenskap eller samboskap"},
    "arbetsplats": {"icon": "\u2699", "desc": "Anställning och arbetsgivare"},
    "vanskap": {"icon": "\u2605", "desc": "Vänskapsrelationer över tid"},
}

# Merged covariate labels (Swedish) — single source for forest plots, risk bars, tables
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
    """Return YYYY-MM-DD based on newest CSV mtime under data/simulated (fallback '—')."""
    root = project_root or Path(__file__).resolve().parents[1]
    sim_dir = root / "data" / "simulated"
    try:
        csvs = list(sim_dir.glob("*.csv"))
        if not csvs:
            return "—"
        latest = max(f.stat().st_mtime for f in csvs if f.is_file())
        return datetime.fromtimestamp(latest).strftime("%Y-%m-%d")
    except (OSError, ValueError):
        return "—"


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
