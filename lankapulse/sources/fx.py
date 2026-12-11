"""Exchange rates against the rupee.

- history():  daily closes for any basket currency (Yahoo Finance)
- intraday(): 5-minute prices for the last few days (Yahoo Finance)
- spot():     today's reference rates for the whole basket (open.er-api.com)
"""
from __future__ import annotations

import pandas as pd

from lankapulse.settings import TTL_FX_HISTORY, TTL_FX_INTRADAY, TTL_FX_SPOT
from lankapulse.sources.base import cached, http_get_json, tag

BASKET = ["USD", "EUR", "GBP", "INR", "JPY", "CNY", "AUD", "AED", "SAR", "SGD"]
NAMES = {"USD": "US dollar", "EUR": "Euro", "GBP": "British pound", "INR": "Indian rupee",
         "JPY": "Japanese yen", "CNY": "Chinese yuan", "AUD": "Australian dollar",
         "AED": "UAE dirham", "SAR": "Saudi riyal", "SGD": "Singapore dollar"}
SPOT_API = "https://open.er-api.com/v6/latest/USD"
LOCAL_TZ = "Asia/Colombo"


def ticker(currency: str) -> str:
    """Yahoo Finance symbol for LKR per 1 unit of `currency`."""
    return "LKR=X" if currency == "USD" else f"{currency}LKR=X"


def _yahoo(symbol: str, period: str, interval: str) -> list[dict]:
    import yfinance as yf  # heavy import, loaded only when needed

    hist = yf.Ticker(symbol).history(period=period, interval=interval, auto_adjust=False)
    if hist is None or hist.empty:
        raise ValueError(f"Yahoo Finance returned no data for {symbol}")
    hist = hist.reset_index()
    time_col = hist.columns[0]
    out = []
    for _, row in hist.iterrows():
        when = pd.Timestamp(row[time_col])
        if when.tzinfo is not None:                 # show times in Sri Lanka time
            when = when.tz_convert(LOCAL_TZ).tz_localize(None)
        if float(row["Close"]) > 0:
            out.append({"date": when.isoformat(), "rate": float(row["Close"])})
    return out


def _clean(payload: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(payload, columns=["date", "rate"])
    df["date"] = pd.to_datetime(df["date"])
    df = df.drop_duplicates("date").sort_values("date").reset_index(drop=True)
    if len(df) > 10:  # drop isolated bad ticks (> 15% away from the local median)
        median = df["rate"].rolling(9, center=True, min_periods=3).median()
        df = df[(df["rate"] / median - 1).abs() < 0.15].reset_index(drop=True)
    return df


def history(period: str = "5y", currency: str = "USD", force: bool = False) -> pd.DataFrame:
    """Daily closing rate, LKR per 1 unit. Columns: date, rate (and usd_lkr for USD)."""
    symbol = ticker(currency)
    payload, status, ts = cached(f"fx:history:{symbol}:{period}", TTL_FX_HISTORY,
                                 lambda: _yahoo(symbol, period, "1d"), force)
    df = _clean(payload)
    df["usd_lkr"] = df["rate"]  # kept for backwards compatibility
    return tag(df, status=status, fetched_at=ts, source=f"Yahoo Finance ({symbol})", currency=currency)


def intraday(currency: str = "USD", force: bool = False) -> pd.DataFrame:
    """5-minute prices over the last 5 days. Columns: date, rate."""
    symbol = ticker(currency)
    payload, status, ts = cached(f"fx:intraday:{symbol}", TTL_FX_INTRADAY,
                                 lambda: _yahoo(symbol, "5d", "5m"), force)
    return tag(_clean(payload), status=status, fetched_at=ts, source=f"Yahoo Finance ({symbol}, 5-minute)",
               currency=currency)


def _spot_download() -> dict:
    body = http_get_json(SPOT_API)
    if body.get("result") != "success":
        raise ValueError("Exchange-rate API returned an error")
    rates = body["rates"]
    lkr = rates["LKR"]
    return {"updated": body.get("time_last_update_utc", ""),
            "rates": {cur: lkr / rates[cur] for cur in BASKET if cur in rates}}


def spot(force: bool = False) -> pd.DataFrame:
    """LKR per 1 unit of each basket currency. Columns: currency, lkr_per_unit."""
    payload, status, ts = cached("fx:spot", TTL_FX_SPOT, _spot_download, force)
    df = pd.DataFrame([{"currency": c, "lkr_per_unit": v} for c, v in payload["rates"].items()])
    return tag(df, status=status, fetched_at=ts, source="open.er-api.com", updated=payload.get("updated", ""))
