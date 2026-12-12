"""Design tokens for the dashboard (light and dark).

Light values follow the Juridikverkstan reference palette (parchment canvas,
ink text, authority blue, sparing gold). Dark values are derived so that every
text token keeps WCAG AA contrast against ``bg_elevated`` and ``bg_app``.

Structure: ``TOKENS[token_name][theme] -> "#RRGGBB"`` (or rgba for a few
sidebar helpers). Existing token names are kept for backward compatibility.
``tests/test_ui_design_system.py`` guards contrast ratios.
"""

TOKENS = {
    # Surfaces
    "bg_app": {"light": "#FAF7F2", "dark": "#12161D"},
    "bg_primary": {"light": "#FAF7F2", "dark": "#12161D"},
    "bg_secondary": {"light": "#F3EEE6", "dark": "#171C24"},
    "bg_tertiary": {"light": "#F6F2EB", "dark": "#1E242E"},
    "bg_elevated": {"light": "#FFFFFF", "dark": "#1A2029"},
    # Text
    "text_primary": {"light": "#1A2332", "dark": "#E8E4DC"},
    "text_secondary": {"light": "#4A5260", "dark": "#C2BDB3"},
    "text_tertiary": {"light": "#6B6459", "dark": "#A39E94"},
    # Lines
    "border": {"light": "#E5E0D8", "dark": "#2C3440"},
    "border_subtle": {"light": "#EDE8E0", "dark": "#252C37"},
    "border_strong": {"light": "#CFC8BC", "dark": "#3A4352"},
    # Accent (authority blue) and gold
    "accent": {"light": "#2C5F8A", "dark": "#7FB0DA"},
    "accent_hover": {"light": "#234C6E", "dark": "#A3C7E6"},
    "accent_bg": {"light": "#EAF1F7", "dark": "#1B2B3B"},
    "gold_accent": {"light": "#B8860B", "dark": "#D4A63A"},
    "gold_text": {"light": "#8A6608", "dark": "#E2BE6A"},
    # Domain series (paired with distinct dash styles in charts)
    "romantic": {"light": "#2C5F8A", "dark": "#7FB0DA"},
    "workplace": {"light": "#2E7D4F", "dark": "#6CC08E"},
    "friendship": {"light": "#B3402A", "dark": "#E8826D"},
    # Neutral series for comparison/reference lines
    "series_neutral": {"light": "#6B6459", "dark": "#A39E94"},
    "series_extra_1": {"light": "#8A6608", "dark": "#E2BE6A"},
    "series_extra_2": {"light": "#5B4B8A", "dark": "#B1A3DE"},
    "series_extra_3": {"light": "#1F6F78", "dark": "#7CC7CF"},
    # Status
    "success_bg": {"light": "#EAF4EE", "dark": "#16301F"},
    "success_text": {"light": "#276B43", "dark": "#6CC08E"},
    "danger_bg": {"light": "#FBEDEA", "dark": "#3A1D17"},
    "danger_text": {"light": "#B3402A", "dark": "#E8826D"},
    "warning_bg": {"light": "#FFF8E1", "dark": "#33290F"},
    "warning_text": {"light": "#8A6914", "dark": "#E2BE6A"},
    "info_bg": {"light": "#EAF1F7", "dark": "#1B2B3B"},
    "info_text": {"light": "#234C6E", "dark": "#A3C7E6"},
    "active_bg": {"light": "#EAF1F7", "dark": "#1B2B3B"},
    "active_text": {"light": "#234C6E", "dark": "#A3C7E6"},
    "bar_green": {"light": "#CFE6D7", "dark": "#245A39"},
    "bar_red": {"light": "#F2D3CC", "dark": "#6B2C20"},
    # Provenance badges
    "prov_observed": {"light": "#2C5F8A", "dark": "#7FB0DA"},
    "prov_simulated": {"light": "#8A6608", "dark": "#E2BE6A"},
    "prov_model": {"light": "#5B4B8A", "dark": "#B1A3DE"},
    # Sidebar (always navy)
    "sidebar_bg": {"light": "#0B1F3F", "dark": "#0B1F3F"},
    "sidebar_text": {"light": "#FFFFFF", "dark": "#FFFFFF"},
    "sidebar_text_muted": {"light": "rgba(255,255,255,0.72)", "dark": "rgba(255,255,255,0.72)"},
    "sidebar_gold": {"light": "#E2BE6A", "dark": "#E2BE6A"},
    # Legacy risk tokens (kept for compatibility)
    "risk_low": {"light": "#2E7D4F", "dark": "#6CC08E"},
    "risk_medium": {"light": "#8A6914", "dark": "#E2BE6A"},
    "risk_high": {"light": "#B3402A", "dark": "#E8826D"},
}
