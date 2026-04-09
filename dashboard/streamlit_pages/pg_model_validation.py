"""Streamlit multipage entry: Modellvalidering."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dashboard.pages import model_validation

model_validation.render()
