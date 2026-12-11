"""Shared plumbing for every data source: HTTP session, caching and freshness tags.

`cached()` returns the SQLite copy while it is younger than the TTL, otherwise
downloads fresh data. If the download fails it falls back to the last stored
copy (status "stale"), and it will not retry a failing source for a few minutes
so the app stays fast when you are offline.
"""
from __future__ import annotations

import time
from typing import Any, Callable

import pandas as pd
import requests

from lankapulse.settings import HTTP_TIMEOUT, RETRY_AFTER
from lankapulse.storage import database as db

HEADERS = {"User-Agent": "LankaPulse/2.0 (student economics project)"}

_last_failure: dict[str, float] = {}


class DataUnavailable(RuntimeError):
    """Neither a live download nor a cached copy is available."""


def http_get_json(url: str, **params: Any) -> Any:
    response = requests.get(url, params=params or None, headers=HEADERS, timeout=HTTP_TIMEOUT)
    response.raise_for_status()
    return response.json()


def cached(key: str, ttl: int, download: Callable[[], Any], force: bool = False) -> tuple[Any, str, float]:
    """Return (payload, status, fetched_at). Status is "live", "cached" or "stale"."""
    hit = db.cache_get(key)
    if hit and not force and time.time() - hit[0] < ttl:
        return hit[1], "cached", hit[0]

    failed_recently = not force and time.time() - _last_failure.get(key, 0) < RETRY_AFTER
    try:
        if failed_recently:
            raise ConnectionError("source failed a moment ago; using the saved copy")
        payload = download()
    except Exception as exc:  # network down, API changed, rate limited ...
        if not failed_recently:
            _last_failure[key] = time.time()
        if hit:
            return hit[1], "stale", hit[0]
        raise DataUnavailable(f"{key}: {exc}") from exc

    db.cache_put(key, payload)
    _last_failure.pop(key, None)
    return payload, "live", time.time()


def reset_failures() -> None:
    _last_failure.clear()


def tag(df: pd.DataFrame, *, status: str, fetched_at: float, source: str, **extra: Any) -> pd.DataFrame:
    """Attach provenance to a DataFrame so every chart can show its source and freshness."""
    df.attrs.update(status=status, fetched_at=fetched_at, source=source, **extra)
    return df
