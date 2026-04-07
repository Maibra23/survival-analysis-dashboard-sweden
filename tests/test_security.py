"""Focused security regression tests."""

from pathlib import Path
from unittest.mock import patch

import pytest

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dashboard.components.security import escape_html, validate_domain, safe_error
from dashboard.components.theme import get_color, get_plotly_template, normalize_theme
from dashboard.pages.min_relation import _build_badge_html


class TestSecurityHelpers:
    def test_escape_html_escapes_tags(self):
        assert escape_html('<script>alert("x")</script>') == (
            "&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;"
        )

    def test_validate_domain_rejects_invalid_domain(self):
        with pytest.raises(ValueError):
            validate_domain("invalid")

    def test_safe_error_hides_exception_details_from_users(self):
        with patch("dashboard.components.security.render_alert_card") as mock_alert:
            safe_error("Ett fel uppstod.", RuntimeError("secret path"), "test")
        mock_alert.assert_called_once_with("danger", "Ett fel uppstod", "Ett fel uppstod.")


class TestThemeNormalization:
    def test_normalize_theme_defaults_invalid_value_to_light(self):
        assert normalize_theme("not-a-theme") == "light"

    def test_get_color_defaults_invalid_theme_to_light(self):
        assert get_color("accent", "invalid") == get_color("accent", "light")

    def test_get_plotly_template_defaults_invalid_theme_to_light(self):
        assert get_plotly_template("invalid") == get_plotly_template("light")


class TestMinRelationHtmlSafety:
    def test_build_badge_html_escapes_subtype(self):
        badge = _build_badge_html("Romantisk", '<img src=x onerror=alert(1)>')
        assert "&lt;img" in badge
        assert "onerror" in badge
        assert "<img" not in badge
