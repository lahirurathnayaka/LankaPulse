"""Regression and correlation tools."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pandas as pd


@dataclass
class LagResult:
    table: pd.DataFrame     # columns: lag, correlation, n
    best_lag: int
    best_corr: float


def lag_correlation(cause: pd.Series, effect: pd.Series, max_lag: int = 3, min_obs: int = 5) -> LagResult:
    """Correlate `cause` in year t with `effect` in year t + lag, for each lag."""
    rows = []
    for lag in range(max_lag + 1):
        joined = pd.concat([cause, effect.shift(-lag)], axis=1).dropna()
        if len(joined) >= min_obs:
            rows.append({"lag": lag, "correlation": joined.iloc[:, 0].corr(joined.iloc[:, 1]), "n": len(joined)})
    table = pd.DataFrame(rows, columns=["lag", "correlation", "n"])
    if table.empty:
        return LagResult(table, 0, float("nan"))
    best = table.loc[table["correlation"].abs().idxmax()]
    return LagResult(table, int(best["lag"]), float(best["correlation"]))


@dataclass
class OLSResult:
    slope: float
    intercept: float
    r2: float
    p_value: float
    n: int
    data: pd.DataFrame      # columns x, y indexed by year

    @property
    def significant(self) -> bool:
        return self.p_value < 0.05

    def summary(self) -> str:
        verdict = "significant" if self.significant else "not significant"
        return (f"Slope {self.slope:.3f}, R² {self.r2:.2f}, p-value {self.p_value:.3f} "
                f"({verdict} at 5%), {self.n} observations")


def ols(x: pd.Series, y: pd.Series, min_obs: int = 5) -> Optional[OLSResult]:
    """Simple linear regression y = a + b·x on overlapping years."""
    import statsmodels.api as sm

    data = pd.concat([x.rename("x"), y.rename("y")], axis=1).dropna()
    if len(data) < min_obs:
        return None
    model = sm.OLS(data["y"], sm.add_constant(data["x"])).fit()
    return OLSResult(float(model.params["x"]), float(model.params["const"]), float(model.rsquared),
                     float(model.pvalues["x"]), len(data), data)
