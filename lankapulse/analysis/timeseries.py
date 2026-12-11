"""Time-series tools: business-cycle filter, forecasting and volatility."""
from __future__ import annotations

import warnings
from dataclasses import dataclass
from typing import Optional, Sequence

import numpy as np
import pandas as pd

DEFAULT_ORDERS: Sequence[tuple[int, int, int]] = (
    (1, 1, 0), (0, 1, 1), (1, 1, 1), (2, 1, 0), (1, 0, 0), (2, 0, 1),
)


def output_gap(real_gdp: pd.Series, lamb: float = 100) -> pd.DataFrame:
    """Hodrick–Prescott filter on log real GDP (λ = 100 is standard for annual data).

    Returns columns gdp, potential and gap_pct (actual vs potential, %).
    """
    from statsmodels.tsa.filters.hp_filter import hpfilter

    s = real_gdp.dropna()
    cycle, trend = hpfilter(np.log(s), lamb=lamb)
    return pd.DataFrame({"gdp": s, "potential": np.exp(trend), "gap_pct": cycle * 100})


@dataclass
class Forecast:
    history: pd.Series
    mean: pd.Series
    lower: pd.Series
    upper: pd.Series
    order: tuple[int, int, int]
    aic: float


def arima_forecast(series: pd.Series, steps: int, log: bool = False,
                   orders: Optional[Sequence[tuple[int, int, int]]] = None,
                   alpha: float = 0.2) -> Forecast:
    """Fit several small ARIMA models, keep the lowest AIC and forecast `steps` ahead.

    alpha = 0.2 gives an 80% prediction interval.
    """
    from statsmodels.tsa.arima.model import ARIMA

    y = series.dropna().astype(float)
    if log:
        y = np.log(y)
    best = None
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for order in orders or DEFAULT_ORDERS:
            try:
                fit = ARIMA(y.reset_index(drop=True), order=order).fit()
            except Exception:
                continue
            if best is None or fit.aic < best[1].aic:
                best = (order, fit)
    if best is None:
        raise ValueError("No ARIMA model could be fitted to this series")

    order, fit = best
    pred = fit.get_forecast(steps)
    mean = pd.Series(np.asarray(pred.predicted_mean))
    ci = np.asarray(pred.conf_int(alpha=alpha))
    lower, upper = pd.Series(ci[:, 0]), pd.Series(ci[:, 1])
    if log:
        mean, lower, upper = np.exp(mean), np.exp(lower), np.exp(upper)
    return Forecast(series.dropna(), mean, lower, upper, tuple(order), float(fit.aic))


def rolling_volatility(prices: pd.Series, window: int = 30) -> pd.Series:
    """Annualised volatility of daily log returns, in %."""
    returns = np.log(prices).diff()
    return returns.rolling(window).std() * np.sqrt(252) * 100
