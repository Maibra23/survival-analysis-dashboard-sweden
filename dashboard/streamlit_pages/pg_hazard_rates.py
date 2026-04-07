"""Streamlit multipage entry: Riskfunktioner."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dashboard.pages import hazard_rates

hazard_rates.render()
