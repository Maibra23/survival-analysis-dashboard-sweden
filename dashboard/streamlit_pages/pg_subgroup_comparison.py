"""Streamlit multipage entry: Undergruppsjämförelse."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dashboard.pages import subgroup_comparison

subgroup_comparison.render()
