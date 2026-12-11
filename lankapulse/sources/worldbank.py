"""World Bank World Development Indicators API (annual data, from 1960)."""
from __future__ import annotations

from typing import Iterable

import pandas as pd

from lankapulse.catalog import WORLD_BANK
from lankapulse.settings import FIRST_YEAR, TTL_ANNUAL
from lankapulse.sources.base import cached, http_get_json, tag

API = "https://api.worldbank.org/v2/country/{countries}/indicator/{code}"
SOURCE = "World Bank WDI"


def _download(code: str, countries: Iterable[str]) -> list[dict]:
    body = http_get_json(API.format(countries=";".join(countries), code=code),
                         format="json", per_page=20000, date=f"{FIRST_YEAR}:2035")
    if not isinstance(body, list) or len(body) < 2 or body[1] is None:
        raise ValueError(f"World Bank returned no data for {code}")
    return [
        {"country": row["countryiso3code"], "year": int(row["date"]), "value": row["value"]}
        for row in body[1]
        if row.get("value") is not None and str(row.get("date", "")).isdigit()
    ]


def fetch(key: str, countries: Iterable[str] = ("LKA",), force: bool = False) -> pd.DataFrame:
    """Long DataFrame with columns country, year, value."""
    indicator = WORLD_BANK[key]
    countries = sorted(set(countries))
    payload, status, ts = cached(f"wb:{indicator.code}:{','.join(countries)}", TTL_ANNUAL,
                                 lambda: _download(indicator.code, countries), force)
    df = (pd.DataFrame(payload, columns=["country", "year", "value"])
          .sort_values(["country", "year"]).reset_index(drop=True))
    return tag(df, status=status, fetched_at=ts, source=SOURCE, indicator=indicator)
