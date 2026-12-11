"""IMF DataMapper API - World Economic Outlook, including projections."""
from __future__ import annotations

from datetime import date
from typing import Iterable

import pandas as pd

from lankapulse.catalog import IMF
from lankapulse.settings import TTL_ANNUAL
from lankapulse.sources.base import cached, http_get_json, tag

API = "https://www.imf.org/external/datamapper/api/v1/{code}/{countries}"
SOURCE = "IMF World Economic Outlook"


def _download(code: str, countries: Iterable[str]) -> list[dict]:
    body = http_get_json(API.format(code=code, countries="/".join(countries)))
    values = body.get("values", {}).get(code, {})
    if not values:
        raise ValueError(f"IMF returned no data for {code}")
    return [
        {"country": country, "year": int(year), "value": value}
        for country, series in values.items()
        for year, value in series.items()
        if value is not None
    ]


def fetch(key: str, countries: Iterable[str] = ("LKA",), force: bool = False) -> pd.DataFrame:
    """Long DataFrame: country, year, value, projection (True from the current year on)."""
    indicator = IMF[key]
    countries = sorted(set(countries))
    payload, status, ts = cached(f"imf:{indicator.code}:{','.join(countries)}", TTL_ANNUAL,
                                 lambda: _download(indicator.code, countries), force)
    df = (pd.DataFrame(payload, columns=["country", "year", "value"])
          .sort_values(["country", "year"]).reset_index(drop=True))
    df["projection"] = df["year"] >= date.today().year
    return tag(df, status=status, fetched_at=ts, source=SOURCE, indicator=indicator)
