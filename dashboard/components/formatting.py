"""Swedish number formatting for UI text (decimal comma, space as thousands separator).

A missing or non-finite value is rendered as ``"ej skattbar"`` or ``"saknas"``
so that a blank never looks like a zero. Intervals use bracket notation ``[a; b]``, the convention for
confidence intervals in Swedish statistical reporting.
"""

from __future__ import annotations

import math
from typing import Optional

NBSP = " "
MISSING = "saknas"
NOT_ESTIMABLE = "ej skattbar"


def _finite(x) -> bool:
    try:
        return x is not None and math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def fmt_num(x, decimals: int = 1, missing: str = MISSING) -> str:
    """Format a number with decimal comma and space thousands separator."""
    if not _finite(x):
        return missing
    s = f"{float(x):,.{decimals}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", NBSP)


def fmt_int(n, missing: str = MISSING) -> str:
    """Format an integer count, e.g. 30000 -> '30 000'."""
    if not _finite(n):
        return missing
    return f"{int(round(float(n))):,}".replace(",", NBSP)


def fmt_pct(p, decimals: int = 0, missing: str = MISSING) -> str:
    """Format a proportion (0..1) as a Swedish percentage, e.g. 0.508 -> '50,8 %'."""
    if not _finite(p):
        return missing
    return f"{fmt_num(float(p) * 100.0, decimals)}{NBSP}%"


def fmt_months(m, decimals: int = 0, missing: str = NOT_ESTIMABLE) -> str:
    """Format a duration in months, e.g. 144.8 -> '145 mån'."""
    if not _finite(m):
        return missing
    return f"{fmt_num(m, decimals)}{NBSP}mån"


def fmt_years_months(months) -> str:
    """Format a month count as years and months, e.g. 62 -> '5 år 2 mån'."""
    if not _finite(months):
        return MISSING
    total = int(round(float(months)))
    y, m = divmod(total, 12)
    if y == 0:
        return f"{m}{NBSP}mån"
    if m == 0:
        return f"{y}{NBSP}år"
    return f"{y}{NBSP}år {m}{NBSP}mån"


def fmt_interval(lo, hi, kind: str = "num", decimals: int = 2, missing: str = NOT_ESTIMABLE) -> str:
    """Format a confidence interval in bracket notation.

    kind: ``"num"`` (plain number), ``"pct"`` (proportion shown as percent)
    or ``"months"``.
    """
    if not (_finite(lo) and _finite(hi)):
        return missing
    if kind == "pct":
        a, b = fmt_num(float(lo) * 100.0, decimals), fmt_num(float(hi) * 100.0, decimals)
        return f"[{a}; {b}]{NBSP}%"
    if kind == "months":
        return f"[{fmt_num(lo, decimals)}; {fmt_num(hi, decimals)}]{NBSP}mån"
    return f"[{fmt_num(lo, decimals)}; {fmt_num(hi, decimals)}]"


def fmt_p(p: Optional[float]) -> str:
    """Format a p value. Very small values are shown as '< 0,001'."""
    if not _finite(p):
        return MISSING
    p = float(p)
    if p < 0.001:
        return f"<{NBSP}0,001"
    return fmt_num(p, 3)


def fmt_hr(x, decimals: int = 2) -> str:
    """Format a hazard ratio."""
    return fmt_num(x, decimals)


def fmt_p_eq(p: Optional[float]) -> str:
    """'p = 0,023' or 'p < 0,001' for running text."""
    txt = fmt_p(p)
    return f"p{NBSP}{txt}" if txt.startswith("<") else f"p{NBSP}={NBSP}{txt}"
