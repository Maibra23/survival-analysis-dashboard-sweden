"""Security and defensive rendering utilities for the dashboard."""

import html
import logging
from typing import Any, Iterable, Optional

import streamlit as st

from dashboard.components.layout import render_alert_card

logger = logging.getLogger(__name__)


def safe_error(user_message: str, exception: Exception, context: str = "") -> None:
    """Display a safe error message to the user while logging details server-side.

    This prevents leaking internal paths, stack traces, and schema details
    to public users while preserving debugging information in logs.

    Args:
        user_message: Generic, user-friendly message in Swedish.
        exception: The caught exception (logged but not shown).
        context: Optional context for the log entry.
    """
    log_prefix = f"{context}: " if context else ""
    logger.error("%s%s: %s", log_prefix, type(exception).__name__, exception)

    render_alert_card("danger", "Ett fel uppstod", user_message)


def safe_warning(
    user_message: str, exception: Optional[Exception] = None, context: str = ""
) -> None:
    """Display a safe warning message to the user.

    Args:
        user_message: Generic, user-friendly message in Swedish.
        exception: Optional exception to log.
        context: Optional context for the log entry.
    """
    if exception:
        log_prefix = f"{context}: " if context else ""
        logger.warning("%s%s: %s", log_prefix, type(exception).__name__, exception)
    render_alert_card("warning", "Varning", user_message)


def escape_html(text: Any) -> str:
    """Safely escape text for use in unsafe_allow_html contexts.

    Args:
        text: Any value to be rendered in HTML.

    Returns:
        HTML-escaped string safe for injection into HTML.
    """
    return html.escape(str(text))


def validate_domain(domain: str, allowed: Optional[Iterable[str]] = None) -> str:
    """Validate that domain is one of the allowed values.

    Args:
        domain: Domain string to validate.

    Returns:
        The validated domain string.

    Raises:
        ValueError: If domain is not in the allowed list.
    """
    if not isinstance(domain, str):
        raise ValueError("Invalid domain type")

    allowed_domains = set(allowed or {"romantisk", "arbetsplats", "vanskap"})
    if domain not in allowed_domains:
        raise ValueError(f"Invalid domain: {domain}")
    return domain
