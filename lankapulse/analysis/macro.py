"""Textbook macroeconomic relationships."""
from __future__ import annotations

import pandas as pd


def real_rate(nominal_pct: float, inflation_pct: float) -> float:
    """Exact Fisher equation: (1 + i) / (1 + π) − 1, in percent."""
    return ((1 + nominal_pct / 100) / (1 + inflation_pct / 100) - 1) * 100


def real_rate_series(nominal: pd.Series, inflation: pd.Series) -> pd.Series:
    return ((1 + nominal / 100) / (1 + inflation / 100) - 1) * 100


def purchasing_power(cpi: pd.Series, amount: float, from_year: int, to_year: int) -> float:
    """What `amount` rupees in `from_year` is worth in `to_year` prices."""
    return amount * cpi.loc[to_year] / cpi.loc[from_year]


def taylor_rate(inflation: float, output_gap: float, target: float = 5.0,
                neutral_real: float = 2.0, weight_inflation: float = 0.5,
                weight_gap: float = 0.5) -> float:
    """Taylor rule: i = r* + π + a(π − π*) + b·gap."""
    return neutral_real + inflation + weight_inflation * (inflation - target) + weight_gap * output_gap


def debt_path(d0: float, r: float, g: float, primary_balance: float, years: int = 10) -> pd.DataFrame:
    """Debt-to-GDP law of motion: d(t+1) = d(t)·(1 + r)/(1 + g) − pb.

    r = nominal interest rate on debt (%), g = nominal GDP growth (%),
    pb = primary balance (% of GDP, surplus positive).
    """
    rows, d = [{"year": 0, "debt_gdp": d0}], d0
    for t in range(1, years + 1):
        d = d * (1 + r / 100) / (1 + g / 100) - primary_balance
        rows.append({"year": t, "debt_gdp": d})
    return pd.DataFrame(rows)


def debt_stabilising_pb(d: float, r: float, g: float) -> float:
    """Primary balance (% of GDP) that holds the debt ratio constant."""
    return d * (r - g) / (100 + g)
