"""Central Bank of Sri Lanka data kept in local CSV files.

CBSL has no public API, so its announcements are typed into two small tables
(editable on the Data & Alerts page) after each release.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from lankapulse.settings import MANUAL_DIR
from lankapulse.sources.base import tag

POLICY_RATE_FILE = MANUAL_DIR / "cbsl_policy_rate.csv"
MONTHLY_FILE = MANUAL_DIR / "monthly_indicators.csv"


def _read(path: Path, date_col: str, source: str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=[date_col]).sort_values(date_col).reset_index(drop=True)
    return tag(df, status="manual", fetched_at=path.stat().st_mtime, source=source)


def policy_rates() -> pd.DataFrame:
    """Columns: date, opr, decision, source."""
    return _read(POLICY_RATE_FILE, "date", "CBSL Monetary Policy Reviews")


def monthly_indicators() -> pd.DataFrame:
    """Columns: month, ccpi_inflation_yoy, ncpi_inflation_yoy, reserves_usd_bn, ..."""
    return _read(MONTHLY_FILE, "month", "CBSL and DCS press releases")


def save(df: pd.DataFrame, path: Path, date_col: str) -> int:
    df = df.dropna(subset=[date_col]).sort_values(date_col).copy()
    df[date_col] = pd.to_datetime(df[date_col]).dt.strftime("%Y-%m-%d")
    df.to_csv(path, index=False)
    return len(df)
