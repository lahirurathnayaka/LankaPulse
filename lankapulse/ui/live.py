"""Auto refresh for the live parts of a page.

Sections wrapped with `live()` re-run on their own every few seconds (a
Streamlit fragment), without reloading the rest of the page. The interval is
chosen in the sidebar and saved in the database, so it survives page changes.
"""
from __future__ import annotations

from datetime import datetime
from typing import Callable

import streamlit as st

from lankapulse.settings import DEFAULT_REFRESH, REFRESH_CHOICES
from lankapulse.storage import database as db

_SETTING = "auto_refresh"


def interval_label() -> str:
    label = db.get_setting(_SETTING, DEFAULT_REFRESH)
    return label if label in REFRESH_CHOICES else DEFAULT_REFRESH


def interval_seconds() -> int:
    return REFRESH_CHOICES[interval_label()]


def set_interval(label: str) -> None:
    db.set_setting(_SETTING, label)


def live(fn: Callable[[], None]) -> None:
    """Render `fn` now and, if auto refresh is on, re-run it every interval."""
    seconds = interval_seconds()
    if seconds:
        st.fragment(fn, run_every=seconds)()
    else:
        fn()


def badge() -> None:
    """Small 'Live, updated hh:mm:ss' line for the top of a live section."""
    seconds = interval_seconds()
    now = datetime.now().strftime("%H:%M:%S")
    if seconds:
        st.markdown(f"<div class='lp-live'><span class='dot'></span>Live, updated {now}. "
                    f"Refreshes every {interval_label()}.</div>", unsafe_allow_html=True)
    else:
        st.markdown(f"<div class='lp-live off'><span class='dot'></span>Updated {now}. "
                    "Auto refresh is off (turn it on in the sidebar).</div>", unsafe_allow_html=True)
