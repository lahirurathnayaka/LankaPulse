"""Long-run historical analysis: period summaries, growth rates, decades, snapshots."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd

from lankapulse.catalog import Indicator


def cagr(start_value: float, end_value: float, years: int) -> Optional[float]:
    """Compound annual growth rate in %: (end / start)^(1/years) − 1."""
    if years <= 0 or start_value is None or end_value is None or start_value <= 0 or end_value <= 0:
        return None
    return ((end_value / start_value) ** (1 / years) - 1) * 100


@dataclass
class PeriodSummary:
    start_year: int
    end_year: int
    start: float
    end: float
    change: float               # pp for rates, absolute for levels
    pct_change: Optional[float]  # levels only
    cagr: Optional[float]        # levels only
    mean: float
    std: float
    max_year: int
    max_value: float
    min_year: int
    min_value: float
    n: int


def summarize(s: pd.Series, kind: str) -> Optional[PeriodSummary]:
    """Describe how a series behaved over the period it covers."""
    s = s.dropna()
    if len(s) < 2:
        return None
    first_year, last_year = int(s.index[0]), int(s.index[-1])
    start, end = float(s.iloc[0]), float(s.iloc[-1])
    is_level = kind == "level"
    return PeriodSummary(
        start_year=first_year, end_year=last_year, start=start, end=end,
        change=end - start,
        pct_change=(end / start - 1) * 100 if is_level and start else None,
        cagr=cagr(start, end, last_year - first_year) if is_level else None,
        mean=float(s.mean()), std=float(s.std()),
        max_year=int(s.idxmax()), max_value=float(s.max()),
        min_year=int(s.idxmin()), min_value=float(s.min()), n=len(s),
    )


def index_to_base(s: pd.Series, base_year: Optional[int] = None) -> pd.Series:
    """Rebase a level series so that base_year (default: first year) = 100."""
    s = s.dropna()
    base = s.loc[base_year] if base_year in s.index else s.iloc[0]
    return s / base * 100


def decade_averages(series: dict[str, pd.Series], first_decade: int = 1960) -> pd.DataFrame:
    """Average of each series by decade (rows = decades, columns = series)."""
    frame = pd.DataFrame(series)
    frame = frame[frame.index >= first_decade]
    frame["decade"] = (frame.index // 10) * 10
    out = frame.groupby("decade").mean(numeric_only=True)
    out.index = [f"{d}s" for d in out.index]
    return out


def year_snapshot(series: dict[str, tuple[Indicator, pd.Series]], year: int) -> pd.DataFrame:
    """Value of every indicator in `year`, the year before, and the 10-year average up to it."""
    rows = []
    for ind, s in series.values():
        s = s.dropna()
        if year not in s.index:
            continue
        prev = s.get(year - 1, np.nan)
        window = s[(s.index > year - 10) & (s.index <= year)]
        rows.append({
            "key": ind.key, "Indicator": ind.label, "Category": ind.category,
            "Value": s.loc[year], "Previous year": prev,
            "Change": (s.loc[year] - prev) if ind.kind == "rate" else
                      ((s.loc[year] / prev - 1) * 100 if prev and not np.isnan(prev) else np.nan),
            "Change unit": "pp" if ind.kind == "rate" else "%",
            "10-year average": window.mean() if len(window) >= 3 else np.nan,
            "unit": ind.unit,
        })
    return pd.DataFrame(rows)


def best_and_worst(s: pd.Series, n: int = 3) -> tuple[pd.Series, pd.Series]:
    s = s.dropna()
    return s.nlargest(n), s.nsmallest(n)
