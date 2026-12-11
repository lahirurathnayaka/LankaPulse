"""Helpers that turn long API frames into clean, year-indexed series."""
from __future__ import annotations

from typing import Optional

import pandas as pd


def to_series(df: pd.DataFrame, country: str = "LKA") -> pd.Series:
    """Long World Bank / IMF frame -> float Series indexed by integer year."""
    s = df.loc[df["country"] == country].set_index("year")["value"].astype(float)
    s.index = s.index.astype(int)
    return s.sort_index()


def latest(s: pd.Series) -> tuple[Optional[int], Optional[float], Optional[float]]:
    """(last index, last value, change versus the previous observation)."""
    s = s.dropna()
    if s.empty:
        return None, None, None
    change = float(s.iloc[-1] - s.iloc[-2]) if len(s) > 1 else None
    return s.index[-1], float(s.iloc[-1]), change


def pct_change(s: pd.Series) -> pd.Series:
    """Period-on-period % change."""
    return s.pct_change(fill_method=None) * 100


def between(s: pd.Series, start: int, end: int) -> pd.Series:
    return s[(s.index >= start) & (s.index <= end)]
