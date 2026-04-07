"""Streamlit multipage entry: Avancerad Analys."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dashboard.pages import advanced_explorer

advanced_explorer.render()
