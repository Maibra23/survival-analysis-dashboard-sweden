"""Streamlit multipage entry: Överlevnadskurvor."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dashboard.pages import survival_curves

survival_curves.render()
