"""SQLite persistence: a cache of downloaded data (so the app works offline)
and the user's alert thresholds."""
from __future__ import annotations

import json
import sqlite3
import time
from contextlib import contextmanager
from typing import Any, Iterator, Optional

from lankapulse.settings import DATA_DIR, DB_PATH

_SCHEMA = """
CREATE TABLE IF NOT EXISTS cache (
    key        TEXT PRIMARY KEY,
    fetched_at REAL NOT NULL,
    payload    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS alerts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    metric     TEXT NOT NULL,
    direction  TEXT NOT NULL CHECK (direction IN ('above', 'below')),
    threshold  REAL NOT NULL,
    created_at REAL NOT NULL
);
"""


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connect() as conn:
        conn.executescript(_SCHEMA)


# ----------------------------------------------------------------- cache
def cache_get(key: str) -> Optional[tuple[float, Any]]:
    """Return (fetched_at, payload) for a cached item, or None."""
    with connect() as conn:
        row = conn.execute("SELECT fetched_at, payload FROM cache WHERE key = ?", (key,)).fetchone()
    return (row["fetched_at"], json.loads(row["payload"])) if row else None


def cache_put(key: str, payload: Any) -> None:
    with connect() as conn:
        conn.execute("INSERT OR REPLACE INTO cache (key, fetched_at, payload) VALUES (?, ?, ?)",
                     (key, time.time(), json.dumps(payload)))


def cache_expire_all() -> None:
    """Keep the data but force the next read to download again."""
    with connect() as conn:
        conn.execute("UPDATE cache SET fetched_at = 0")


def cache_clear() -> None:
    with connect() as conn:
        conn.execute("DELETE FROM cache")


def cache_stats() -> dict[str, Any]:
    with connect() as conn:
        row = conn.execute("SELECT COUNT(*) AS n, MAX(fetched_at) AS last FROM cache").fetchone()
    return {"entries": row["n"], "last": row["last"]}


# -------------------------------------------------------------- settings
def get_setting(key: str, default: Optional[str] = None) -> Optional[str]:
    with connect() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(key: str, value: str) -> None:
    with connect() as conn:
        conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))


# ---------------------------------------------------------------- alerts
def add_alert(metric: str, direction: str, threshold: float) -> None:
    with connect() as conn:
        conn.execute("INSERT INTO alerts (metric, direction, threshold, created_at) VALUES (?, ?, ?, ?)",
                     (metric, direction, float(threshold), time.time()))


def list_alerts() -> list[dict[str, Any]]:
    with connect() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM alerts ORDER BY id")]


def delete_alert(alert_id: int) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM alerts WHERE id = ?", (alert_id,))
