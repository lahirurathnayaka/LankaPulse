"""Reusable page components rendered as HTML (styled by ui/theme.py)."""
from __future__ import annotations

import html
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, Optional, Sequence

import pandas as pd
import streamlit as st

from lankapulse.events import Event
from lankapulse.ui import theme
from lankapulse.ui.navigation import detail_href

STATUS_TEXT = {
    "live": "downloaded just now",
    "cached": "saved copy",
    "stale": "offline copy (source unreachable)",
    "manual": "manual table",
}


def _md(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


# ------------------------------------------------------------------ headings
def page_header(title: str, lede: str = "") -> None:
    lede_html = f"<p>{html.escape(lede)}</p>" if lede else ""
    _md(f"<div class='lp-header'><h1>{html.escape(title)}</h1>{lede_html}</div>")


def section(title: str, lede: str = "") -> None:
    lede_html = f"<p>{lede}</p>" if lede else ""
    _md(f"<div class='lp-section'><h3>{html.escape(title)}</h3>{lede_html}</div>")


def insight(text: str) -> None:
    """Highlighted economic interpretation. `text` may contain **bold** markdown."""
    import re
    safe = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text))
    _md(f"<div class='lp-insight'>{safe}</div>")


def source_note(*frames: Optional[pd.DataFrame]) -> None:
    parts = []
    for df in frames:
        if df is None:
            continue
        a = df.attrs
        when = datetime.fromtimestamp(a.get("fetched_at", 0)).strftime("%d %b %Y, %H:%M")
        status = a.get("status", "")
        cls = " class='stale'" if status == "stale" else ""
        parts.append(f"{html.escape(a.get('source', 'Unknown'))}, updated {when} "
                     f"<span{cls}>({STATUS_TEXT.get(status, status)})</span>")
    if parts:
        _md("<div class='lp-source'>Source: " + "; ".join(dict.fromkeys(parts)) + "</div>")


def empty_state(what: str) -> None:
    st.info(f"{what} isn't available yet. Connect to the internet and select **Refresh data** in the "
            "sidebar. Once downloaded, it stays available offline.")


def download_csv(df: pd.DataFrame, name: str, label: str = "Download CSV") -> None:
    st.download_button(label, df.to_csv(index=False).encode("utf-8"), file_name=f"{name}.csv",
                       mime="text/csv", key=f"csv_{name}", icon=":material/download:")


def download_excel(df: pd.DataFrame, name: str, label: str = "Download Excel") -> None:
    from io import BytesIO

    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="data")
    st.download_button(label, buffer.getvalue(), file_name=f"{name}.xlsx", key=f"xlsx_{name}",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       icon=":material/table_view:")


# ------------------------------------------------------------------- cards
def sparkline(values: Sequence[float], color: str = theme.TEA, width: int = 88, height: int = 30) -> str:
    vals = [float(v) for v in values if v is not None and not pd.isna(v)]
    if len(vals) < 3:
        return ""
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1.0
    step = width / (len(vals) - 1)
    pts = " ".join(f"{i * step:.1f},{height - 3 - (v - lo) / span * (height - 6):.1f}" for i, v in enumerate(vals))
    last_x, last_y = pts.split(" ")[-1].split(",")
    return (f"<svg width='{width}' height='{height}' viewBox='0 0 {width} {height}' aria-hidden='true'>"
            f"<polyline points='{pts}' fill='none' stroke='{color}' stroke-width='1.6' "
            f"stroke-linejoin='round' stroke-linecap='round'/>"
            f"<circle cx='{last_x}' cy='{last_y}' r='2.6' fill='{color}'/></svg>")


@dataclass
class Card:
    label: str
    value: str
    period: str = ""
    delta: str = ""
    tone: str = "neutral"          # good | bad | neutral
    note: str = ""
    spark: Sequence[float] = ()
    help: str = ""
    item: str = ""                 # item id: when set, the whole card opens its history page


def _open(item: str, css: str, extra: str = "") -> tuple[str, str]:
    """Opening and closing tags: a link when the element has a history page, else a div."""
    if item:
        label = "Open full history"
        return (f"<a class='{css} lp-link' href='{detail_href(item)}' target='_self' "
                f"aria-label='{label}'{extra}>", "</a>")
    return f"<div class='{css}'{extra}>", "</div>"


def card_grid(cards: Iterable[Card]) -> None:
    items = []
    for c in cards:
        delta = f"<span class='lp-pill {c.tone}'>{html.escape(c.delta)}</span>" if c.delta else ""
        meta = [x for x in (delta, html.escape(c.period), html.escape(c.note)) if x]
        title = f" title='{html.escape(c.help)}'" if c.help else ""
        start, end = _open(c.item, "lp-card", title)
        hint = "<span class='lp-go'>History</span>" if c.item else ""
        items.append(
            f"{start}<div class='label'>{html.escape(c.label)}{hint}</div>"
            f"<div class='value'>{html.escape(c.value)}</div>"
            f"<div class='row'><div class='meta'>"
            + "".join(m if m.startswith("<span") else f"<span>{m}</span>" for m in meta)
            + f"</div>{sparkline(c.spark)}</div>{end}"
        )
    _md(f"<div class='lp-grid'>{''.join(items)}</div>")


@dataclass
class TapeItem:
    label: str
    value: str
    delta: str = ""
    when: str = ""
    item: str = ""


def market_tape(items: Iterable[TapeItem]) -> None:
    cells = []
    for i in items:
        start, end = _open(i.item, "item")
        cells.append(f"{start}<div class='label'>{html.escape(i.label)}</div>"
                     f"<div class='value'>{html.escape(i.value)}</div>"
                     f"<div class='delta'>{html.escape(i.delta)}</div>"
                     f"<div class='when'>{html.escape(i.when)}</div>{end}")
    _md(f"<div class='lp-tape' role='region' aria-label='Latest figures'>{''.join(cells)}</div>")


def period_picker(latest_year: int, earliest_year: int, key: str, default: str = "Last 10 years") -> tuple[int, int]:
    """Segmented period choice (last 10 / 20 years, since 2000, since 1990, all, custom)."""
    options = ["Last 10 years", "Last 20 years", "Since 2000", "Since 1990", "All years", "Custom"]
    choice = st.segmented_control("Period", options, default=default, key=key) or default
    if choice == "Custom":
        return st.slider("Years", earliest_year, latest_year,
                         (max(earliest_year, latest_year - 9), latest_year), key=f"{key}_custom")
    spans = {"Last 10 years": 10, "Last 20 years": 20}
    if choice in spans:
        return max(earliest_year, latest_year - spans[choice] + 1), latest_year
    start = {"Since 2000": 2000, "Since 1990": 1990}.get(choice, earliest_year)
    return max(start, earliest_year), latest_year


def timeline(events: Iterable[Event]) -> None:
    rows = "".join(f"<div class='ev'><span class='yr'>{e.year}</span><b>{html.escape(e.short)}</b> "
                   f"<span class='tx'>{html.escape(e.description)}</span></div>" for e in events)
    _md(f"<div class='lp-timeline'>{rows}</div>")


def stat_strip(stats: Iterable[tuple[str, str, str]], wide: bool = False) -> None:
    """Small statistics (label, value, sub-text): a 2 × 2 block, or one row of four when `wide`."""
    cells = "".join(f"<div><div class='k'>{html.escape(k)}</div><div class='v'>{html.escape(v)}</div>"
                    f"<div class='s'>{html.escape(s)}</div></div>" for k, v, s in stats)
    _md(f"<div class='lp-stats{' wide' if wide else ''}'>{cells}</div>")
