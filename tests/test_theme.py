"""Tests for dashboard/components/theme.py."""

import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch
import re

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dashboard.components.theme import (
    get_color,
    get_plotly_template,
    hex_to_rgba,
)
from config.theme_tokens import TOKENS as THEME_TOKENS


class TestThemeTokens:
    """Tests for THEME_TOKENS constant.

    Note: TOKENS structure is {token_name: {theme: color}}, e.g., TOKENS["accent"]["dark"].
    """

    def test_has_required_tokens(self):
        """Test that required tokens are defined."""
        required = ["bg_primary", "text_primary", "accent", "romantic", "workplace", "friendship"]
        for token in required:
            assert token in THEME_TOKENS, f"Missing token: {token}"

    def test_tokens_have_light_theme(self):
        """Test that all tokens have light theme variant."""
        for token, values in THEME_TOKENS.items():
            assert "light" in values, f"Token {token} missing light theme"

    def test_tokens_have_dark_theme(self):
        """Test that all tokens have dark theme variant."""
        for token, values in THEME_TOKENS.items():
            assert "dark" in values, f"Token {token} missing dark theme"

    def test_accent_token_structure(self):
        """Test accent token structure."""
        assert "accent" in THEME_TOKENS
        assert "light" in THEME_TOKENS["accent"]
        assert "dark" in THEME_TOKENS["accent"]
        assert THEME_TOKENS["accent"]["light"].startswith("#")
        assert THEME_TOKENS["accent"]["dark"].startswith("#")


class TestGetColor:
    """Tests for get_color function."""

    def test_returns_string(self):
        """Test that get_color returns a string."""
        result = get_color("accent", "light")
        assert isinstance(result, str)

    def test_returns_hex_format(self):
        """Test that returned color is in hex format."""
        result = get_color("accent", "light")
        assert result.startswith("#")
        assert len(result) == 7  # #RRGGBB

    def test_light_accent(self):
        """Test getting accent color for light theme."""
        result = get_color("accent", "light")
        assert result is not None
        assert result.startswith("#")

    def test_dark_accent(self):
        """Test getting accent color for dark theme."""
        result = get_color("accent", "dark")
        assert result is not None
        assert result.startswith("#")

    def test_different_themes_different_colors(self):
        """Test that light and dark themes have different accent colors."""
        light = get_color("accent", "light")
        dark = get_color("accent", "dark")
        assert light != dark

    def test_domain_colors(self):
        """Test that domain colors are defined."""
        for theme in ["light", "dark"]:
            for domain in ["romantic", "workplace", "friendship"]:
                color = get_color(domain, theme)
                assert color is not None
                assert color.startswith("#")

    def test_unknown_token_raises_keyerror(self):
        """Test that unknown token raises KeyError."""
        with pytest.raises(KeyError):
            get_color("nonexistent_token", "light")


class TestGetPlotlyTemplate:
    """Tests for get_plotly_template function."""

    def test_returns_dict(self):
        """Test that function returns a dictionary."""
        result = get_plotly_template("light")
        assert isinstance(result, dict)

    def test_has_paper_bgcolor(self):
        """Test that template has paper_bgcolor."""
        result = get_plotly_template("light")
        assert "paper_bgcolor" in result

    def test_has_plot_bgcolor(self):
        """Test that template has plot_bgcolor."""
        result = get_plotly_template("light")
        assert "plot_bgcolor" in result

    def test_has_font_config(self):
        """Test that template has font configuration."""
        result = get_plotly_template("light")
        assert "font" in result

    def test_light_has_light_background(self):
        """Test that light theme has light background."""
        result = get_plotly_template("light")
        bg = result["paper_bgcolor"].lower()
        # Light background should be white or very light
        assert bg.startswith("#f") or bg.startswith("#e") or bg == "#ffffff"

    def test_dark_has_dark_background(self):
        """Test that dark theme has dark background."""
        result = get_plotly_template("dark")
        bg = result["paper_bgcolor"].lower()
        # Dark background should be dark
        assert bg.startswith("#0") or bg.startswith("#1") or bg.startswith("#2")


class TestHexToRgba:
    """Tests for hex_to_rgba function."""

    def test_basic_conversion(self):
        """Test basic hex to rgba conversion."""
        result = hex_to_rgba("#FF0000", 0.5)
        assert "rgba" in result
        assert "255" in result  # Red channel
        assert "0.5" in result  # Alpha

    def test_alpha_zero(self):
        """Test conversion with alpha=0."""
        result = hex_to_rgba("#000000", 0)
        assert "rgba" in result
        assert "0)" in result or "0.0)" in result

    def test_alpha_one(self):
        """Test conversion with alpha=1."""
        result = hex_to_rgba("#FFFFFF", 1.0)
        assert "rgba" in result
        assert "1" in result or "1.0" in result

    def test_correct_rgb_values(self):
        """Test that RGB values are correctly extracted."""
        result = hex_to_rgba("#FF8040", 1.0)
        # FF = 255, 80 = 128, 40 = 64
        assert "255" in result
        assert "128" in result
        assert "64" in result

    def test_lowercase_hex(self):
        """Test that lowercase hex works."""
        result = hex_to_rgba("#ff0000", 0.5)
        assert "rgba" in result
        assert "255" in result

    def test_returns_string(self):
        """Test that function returns a string."""
        result = hex_to_rgba("#000000", 0.5)
        assert isinstance(result, str)


class TestNoHardcodedColorsInPages:
    """Tests to ensure pages don't have hardcoded hex colors."""

    @pytest.fixture
    def page_files(self):
        """Get all page files."""
        pages_dir = Path(__file__).resolve().parents[1] / "dashboard" / "pages"
        return list(pages_dir.glob("*.py"))

    def test_no_hardcoded_hex_in_pages(self, page_files):
        """Test that page files don't have hardcoded hex colors."""
        # Pattern to find hex colors like #RRGGBB or #RGB
        hex_pattern = re.compile(r'["\']#[0-9A-Fa-f]{3,8}["\']')

        violations = []
        allowed_patterns = ["filename", "format", "png", "svg"]  # Allowed contexts

        for page_file in page_files:
            content = page_file.read_text()
            matches = hex_pattern.findall(content)

            for match in matches:
                # Check if it's in an allowed context (e.g., filename config)
                if not any(p in content[content.find(match)-50:content.find(match)+50].lower()
                          for p in allowed_patterns):
                    violations.append(f"{page_file.name}: {match}")

        if violations:
            pytest.fail(f"Hardcoded hex colors found: {violations}")


class TestMockSessionState:
    """Tests using mocked st.session_state."""

    def test_theme_toggle_concept(self):
        """Test the concept of theme toggling with mock."""
        # Create mock session state
        mock_session_state = {"theme": "light"}

        # Verify initial state
        assert mock_session_state["theme"] == "light"

        # Toggle theme
        mock_session_state["theme"] = "dark"
        assert mock_session_state["theme"] == "dark"

        # Verify get_color works with both themes
        light_color = get_color("accent", "light")
        dark_color = get_color("accent", "dark")
        assert light_color != dark_color

    def test_theme_persistence_concept(self):
        """Test that theme changes would persist in session state."""
        # Simulate session state behavior
        session = {"theme": "light"}

        # Theme should persist across "page loads"
        def simulate_page_load():
            return session.get("theme", "light")

        assert simulate_page_load() == "light"
        session["theme"] = "dark"
        assert simulate_page_load() == "dark"
