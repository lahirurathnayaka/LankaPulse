"""Number formatting shared by cards, tables and charts."""
from __future__ import annotations

import math
from typing import Optional


def _missing(value: Optional[float]) -> bool:
    return value is None or (isinstance(value, float) and math.isnan(value))


def value(v: Optional[float], unit: str = "", decimals: int = 1) -> str:
    """Format a value according to its unit (see catalog.Unit)."""
    if _missing(v):
        return "—"
    sign, a = ("-" if v < 0 else ""), abs(v)
    if unit == "usd":
        if a >= 1e9:
            return f"{sign}${a / 1e9:,.{decimals}f} bn"
        if a >= 1e6:
            return f"{sign}${a / 1e6:,.{decimals}f} mn"
        return f"{sign}${a:,.0f}"
    if unit == "lkr_bn":
        if a >= 1e12:
            return f"{sign}Rs. {a / 1e12:,.{decimals}f} tn"
        return f"{sign}Rs. {a / 1e9:,.{decimals}f} bn"
    if unit in ("lkr", "rate_lkr"):
        return f"{sign}Rs. {a:,.2f}"
    if unit == "%":
        return f"{v:,.{decimals}f}%"
    if unit == "count":
        return f"{sign}{a / 1e6:,.2f} mn" if a >= 1e6 else f"{v:,.0f}"
    return f"{v:,.{decimals}f}"


def change(c: Optional[float], unit: str = "", decimals: int = 1) -> str:
    """Signed change: percentage points for rates, same unit otherwise."""
    if _missing(c):
        return ""
    if unit == "%":
        return f"{c:+.{decimals}f} pp"
    if unit == "pct_change":
        return f"{c:+.{decimals}f}%"
    text = value(abs(c), unit, decimals)
    return ("+" if c >= 0 else "−") + text


def tone(c: Optional[float], higher_is_better: Optional[bool]) -> str:
    """'good', 'bad' or 'neutral' for colouring a change."""
    if _missing(c) or higher_is_better is None or c == 0:
        return "neutral"
    return "good" if (c > 0) == higher_is_better else "bad"


def scale_for_chart(unit: str, max_value: float = float("inf")) -> tuple[float, str]:
    """(divisor, axis label) so large numbers read well on chart axes."""
    big = abs(max_value) if not _missing(max_value) else float("inf")
    if unit == "usd":
        return (1e9, "US$ bn") if big >= 1e9 else (1e6, "US$ mn") if big >= 1e6 else (1, "US$")
    if unit == "lkr_bn":
        return (1e12, "LKR tn") if big >= 1e12 else (1e9, "LKR bn")
    if unit == "count":
        return (1e6, "million") if big >= 1e6 else (1, "")
    return {"%": (1, "%"), "rate_lkr": (1, "LKR per US$"), "index": (1, "index")}.get(unit, (1, ""))
