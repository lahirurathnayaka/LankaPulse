"""Helpers shared by several pages."""
from __future__ import annotations

from typing import Optional

from lankapulse.catalog import WORLD_BANK, Indicator
from lankapulse.services.brief import Reading
from lankapulse.ui import formatting as fmt
from lankapulse.ui.components import Card


def reading_card(reading: Reading, indicator: Indicator, label: Optional[str] = None,
                 decimals: int = 1, note: str = "") -> Card:
    """Turn a snapshot reading into a KPI card using the indicator's unit and polarity."""
    if indicator.kind == "level" and reading.change is not None and reading.value:
        prev = reading.value - reading.change
        change = (reading.value / prev - 1) * 100 if prev else None
        delta = fmt.change(change, "pct_change")
    else:
        change = reading.change
        delta = fmt.change(change, indicator.unit, decimals)
    return Card(
        label=label or indicator.short,
        value=fmt.value(reading.value, indicator.unit, decimals),
        period=reading.period,
        delta=delta,
        tone=fmt.tone(change, indicator.higher_is_better),
        note=note or reading.note,
        spark=reading.history,
        help=indicator.description,
        item=indicator.key,
    )


def wb(key: str) -> Indicator:
    return WORLD_BANK[key]
