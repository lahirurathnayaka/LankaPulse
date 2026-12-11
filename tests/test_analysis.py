"""Unit tests for the economics functions."""
import pandas as pd
import pytest

from lankapulse.analysis import history, macro, statistics, timeseries


def test_fisher_equation():
    assert macro.real_rate(10, 5) == pytest.approx(4.7619, abs=1e-4)
    assert macro.real_rate(5, 5) == pytest.approx(0)


def test_debt_dynamics_one_step():
    path = macro.debt_path(100, r=8, g=9, primary_balance=2.3, years=1)
    assert path.debt_gdp.iloc[-1] == pytest.approx(100 * 1.08 / 1.09 - 2.3)


def test_debt_stabilising_balance_holds_ratio_constant():
    pb = macro.debt_stabilising_pb(100, r=10, g=5)
    assert macro.debt_path(100, 10, 5, pb, 5).debt_gdp.iloc[-1] == pytest.approx(100)


def test_taylor_rule():
    assert macro.taylor_rate(inflation=8.3, output_gap=0, target=5, neutral_real=2) == pytest.approx(11.95)


def test_cagr():
    assert history.cagr(100, 200, 10) == pytest.approx(7.177, abs=1e-3)
    assert history.cagr(0, 200, 10) is None


def test_summarize_level_and_rate():
    s = pd.Series([100.0, 110.0, 121.0], index=[2020, 2021, 2022])
    level = history.summarize(s, "level")
    assert level.cagr == pytest.approx(10)
    assert level.pct_change == pytest.approx(21)
    rate = history.summarize(pd.Series([2.0, 6.0], index=[2020, 2021]), "rate")
    assert rate.change == 4 and rate.cagr is None


def test_decade_averages():
    s = pd.Series(range(20), index=range(1990, 2010), dtype=float)
    out = history.decade_averages({"x": s}, 1990)
    assert list(out.index) == ["1990s", "2000s"]
    assert out.loc["1990s", "x"] == pytest.approx(4.5)


def test_index_to_base():
    s = pd.Series([50.0, 75.0], index=[2000, 2001])
    assert history.index_to_base(s).tolist() == [100.0, 150.0]


def test_lag_correlation_finds_the_lag():
    cause = pd.Series([1, 5, 2, 8, 3, 9, 4, 7, 2, 6], index=range(2000, 2010), dtype=float)
    effect = cause.shift(1)
    assert statistics.lag_correlation(cause, effect, max_lag=2).best_lag == 1


def test_ols_recovers_slope():
    x = pd.Series(range(10), index=range(2000, 2010), dtype=float)
    res = statistics.ols(x, 2 * x + 1)
    assert res.slope == pytest.approx(2) and res.r2 == pytest.approx(1)


def test_arima_returns_requested_horizon():
    s = pd.Series([3, 4, 5, 4, 6, 5, 7, 6, 5, 6, 7, 6, 5, 6], index=range(2000, 2014), dtype=float)
    fc = timeseries.arima_forecast(s, 4)
    assert len(fc.mean) == 4 and (fc.lower <= fc.upper).all()
