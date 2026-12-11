"""Regional comparison: Sri Lanka against South and South-East Asian peers."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from lankapulse.analysis.series import latest, to_series
from lankapulse.catalog import WORLD_BANK
from lankapulse.services import repository as repo
from lankapulse.settings import PEER_COUNTRIES
from lankapulse.ui import charts, components as ui, formatting as fmt, theme

OPTIONS = ["gdp_growth", "inflation", "gdp_pc", "unemployment", "current_account", "exports_gdp", "fdi",
           "investment", "remittances"]


def render() -> None:
    ui.page_header("Regional comparison", "How Sri Lanka compares with its neighbours and competitors.")
    c1, c2 = st.columns([1, 2], gap="medium")
    key = c1.selectbox("Indicator", OPTIONS, format_func=lambda k: WORLD_BANK[k].label)
    peers = c2.multiselect("Compare with (up to three, so colours stay distinct)",
                           [c for c in PEER_COUNTRIES if c != "LKA"], default=["IND", "BGD", "VNM"],
                           format_func=PEER_COUNTRIES.get, max_selections=3)
    ind = WORLD_BANK[key]
    df = repo.wb(key, tuple(PEER_COUNTRIES))   # one request covers every peer
    if df is None:
        ui.empty_state(ind.label)
        return

    start = st.slider("From year", 1990, 2020, 2005)
    divisor, axis = fmt.scale_for_chart(ind.unit, df["value"].max())
    series = {PEER_COUNTRIES[c]: to_series(df, c)[lambda s: s.index >= start] / divisor for c in ["LKA"] + peers}
    charts.show(charts.lines(series, ind.label, axis, height=420), item=key)

    rows = []
    for code, name in PEER_COUNTRIES.items():
        year, value, _ = latest(to_series(df, code))
        if value is not None:
            rows.append({"Country": name, "Year": year, "Value": value})
    if rows:
        table = pd.DataFrame(rows).sort_values("Value")
        colors = [theme.SERIES[0] if c == "Sri Lanka" else "#C9CED6" for c in table["Country"]]
        charts.show(charts.bars(table["Country"], table["Value"] / divisor, f"Latest value: {ind.short}", axis,
                                    colors=colors, horizontal=True, text_format="%{x:,.1f}"), item=key)
        ranking = table.sort_values("Value", ascending=False).reset_index(drop=True)
        position = ranking.index[ranking["Country"] == "Sri Lanka"]
        if len(position):
            st.caption(f"Sri Lanka ranks {position[0] + 1} of {len(ranking)} on this indicator (1 = highest value).")
        ui.download_csv(table, f"compare_{key}")
    ui.source_note(df)
