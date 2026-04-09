"""Streamlit multipage entry: SCB Aggregatdata."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dashboard.pages import scb_overlay

scb_overlay.render()
