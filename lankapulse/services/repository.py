"""The single entry point pages use to get data.

Loaders never raise: on failure they return None and record the problem, so
one unavailable source cannot break a page. The sidebar lists recorded problems.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Iterable, Optional

import pandas as pd
import streamlit as st

from lankapulse.analysis.series import to_series
from lankapulse.sources import base, cbsl, fx, imf as imf_source, worldbank
from lankapulse.storage import database as db

_ERRORS_KEY = "data_errors"


def _safe(name: str, fn: Callable[..., pd.DataFrame], *args) -> Optional[pd.DataFrame]:
    errors = st.session_state.setdefault(_ERRORS_KEY, {})
    try:
        df = fn(*args)
    except Exception as exc:
        errors[name] = str(exc)
        return None
    errors.pop(name, None)
    return df


def errors() -> dict[str, str]:
    return dict(st.session_state.get(_ERRORS_KEY, {}))


# --------------------------------------------------------------- annual
def wb(key: str, countries: Iterable[str] = ("LKA",)) -> Optional[pd.DataFrame]:
    return _safe(f"World Bank: {key}", worldbank.fetch, key, tuple(countries))


def imf(key: str, countries: Iterable[str] = ("LKA",)) -> Optional[pd.DataFrame]:
    return _safe(f"IMF: {key}", imf_source.fetch, key, tuple(countries))


def wb_series(key: str, country: str = "LKA") -> tuple[Optional[pd.Series], Optional[pd.DataFrame]]:
    """(year-indexed Series, source frame) for one World Bank indicator."""
    df = wb(key)
    return (to_series(df, country), df) if df is not None else (None, None)


def imf_series(key: str, country: str = "LKA") -> tuple[Optional[pd.Series], Optional[pd.DataFrame]]:
    df = imf(key)
    return (to_series(df, country), df) if df is not None else (None, None)


# ----------------------------------------------------------- exchange rate
def fx_history(period: str = "5y", currency: str = "USD") -> Optional[pd.DataFrame]:
    return _safe(f"{currency}/LKR history", fx.history, period, currency)


def fx_intraday(currency: str = "USD") -> Optional[pd.DataFrame]:
    return _safe(f"{currency}/LKR intraday", fx.intraday, currency)


def fx_spot() -> Optional[pd.DataFrame]:
    return _safe("Exchange-rate basket", fx.spot)


# ------------------------------------------------------------------ CBSL
def policy_rates() -> Optional[pd.DataFrame]:
    return _safe("CBSL policy rate table", cbsl.policy_rates)


def monthly() -> Optional[pd.DataFrame]:
    return _safe("Monthly indicators table", cbsl.monthly_indicators)


# --------------------------------------------------------------- control
def prefetch(wb_keys: Iterable[str] = (), imf_keys: Iterable[str] = (),
             countries: Iterable[str] = ("LKA",)) -> None:
    """Warm the cache in parallel so a page's first load is quick."""
    countries = tuple(countries)
    jobs = [(worldbank.fetch, k) for k in wb_keys] + [(imf_source.fetch, k) for k in imf_keys]
    if not jobs:
        return
    with ThreadPoolExecutor(max_workers=8) as pool:
        for future in [pool.submit(fn, k, countries) for fn, k in jobs]:
            try:
                future.result()
            except Exception:
                pass  # reported later by the loader that uses it


def force_refresh() -> None:
    """Expire every cached item so the next read downloads again."""
    db.cache_expire_all()
    base.reset_failures()
    st.session_state.pop(_ERRORS_KEY, None)
