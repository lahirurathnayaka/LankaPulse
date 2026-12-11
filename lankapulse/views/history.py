"""History Explorer: look back over any period - trends, single-year snapshots,
decade averages, the changing structure of the economy, and a timeline."""
from __future__ import annotations

from typing import Optional

import pandas as pd
import streamlit as st

from lankapulse.analysis import history as hist
from lankapulse.analysis.series import between
from lankapulse.catalog import CATEGORIES, WORLD_BANK, Indicator
from lankapulse.events import EVENTS, in_range
from lankapulse.services import repository as repo
from lankapulse.ui import charts, components as ui, formatting as fmt, theme
from lankapulse.ui.navigation import detail_href

DEFAULT_SELECTION = ["gdp_growth", "gdp_usd", "gdp_pc", "inflation"]
DECADE_KEYS = ["gdp_growth", "inflation", "unemployment", "investment", "current_account", "exports_gdp"]
MAX_SERIES = 6


def _load(keys: list[str]) -> dict[str, tuple[Indicator, pd.Series]]:
    repo.prefetch(keys)
    out = {}
    for key in keys:
        s, _ = repo.wb_series(key)
        if s is not None and not s.dropna().empty:
            out[key] = (WORLD_BANK[key], s.dropna())
    return out


def _summary_strip(ind: Indicator, s: pd.Series) -> None:
    summ = hist.summarize(s, ind.kind)
    if summ is None:
        return
    if ind.kind == "level":
        growth = (fmt.value(summ.cagr, "%") + " a year") if summ.cagr is not None else "—"
        change = ("Compound growth", growth, f"{fmt.change(summ.pct_change, 'pct_change')} in total")
    else:
        change = ("Change", fmt.change(summ.change, "%"), f"{summ.start_year} to {summ.end_year}")
    ui.stat_strip([
        (f"{summ.start_year} to {summ.end_year}", f"{fmt.value(summ.start, ind.unit)} → {fmt.value(summ.end, ind.unit)}",
         f"{summ.n} years of data"),
        change,
        ("Average", fmt.value(summ.mean, ind.unit), f"variation ±{fmt.value(summ.std, ind.unit)}"),
        ("Highest and lowest", f"{summ.max_year} and {summ.min_year}",
         f"{fmt.value(summ.max_value, ind.unit)} and {fmt.value(summ.min_value, ind.unit)}"),
    ])


# ------------------------------------------------------------------- tabs
def _trends(start: int, end: int, chosen: dict[str, tuple[Indicator, pd.Series]]) -> None:
    show_events = st.toggle("Mark historical events on charts", value=True, key="hist_events")
    keys = list(chosen)
    for row_start in range(0, len(keys), 2):
        cols = st.columns(2, gap="medium")
        for col, key in zip(cols, keys[row_start:row_start + 2]):
            ind, s = chosen[key]
            window = between(s, start, end)
            divisor, axis = fmt.scale_for_chart(ind.unit, window.max() if not window.empty else float("nan"))
            with col:
                if window.empty:
                    st.info(f"No {ind.short.lower()} data between {start} and {end}.")
                    continue
                color = theme.SERIES[keys.index(key) % len(theme.SERIES)]
                fig = charts.lines({ind.short: window / divisor}, ind.label, axis, events=show_events,
                                   markers=len(window) <= 25, colors=[color], height=330,
                                   reference=0 if ind.unit == "%" and window.min() < 0 else None)
                charts.show(fig, key=f"hist_chart_{key}", item=key)
                _summary_strip(ind, window)

    levels = [k for k in keys if chosen[k][0].kind == "level"]
    if len(levels) >= 2:
        ui.section("Compare growth on one scale",
                   f"Each series is set to 100 in its first year, so the lines show relative growth since {start}.")
        indexed = {chosen[k][0].short: hist.index_to_base(between(chosen[k][1], start, end)) for k in levels[:4]}
        charts.show(charts.lines(indexed, "Index, first year = 100", "index", reference=100,
                                     markers=end - start <= 25, height=380))

    ui.section("The numbers", "Every selected indicator, year by year. Downloads keep the full, unrounded values.")
    raw = pd.DataFrame({chosen[k][0].label: between(chosen[k][1], start, end) for k in keys})
    raw.index.name = "Year"
    raw = raw.sort_index(ascending=False)
    display = pd.DataFrame(index=raw.index)
    for k in keys:
        ind = chosen[k][0]
        column = raw[ind.label]
        divisor, axis = fmt.scale_for_chart(ind.unit, column.max())
        name = ind.label if ind.unit == "%" or not axis else f"{ind.short} ({axis})"
        display[name] = column / divisor
    st.dataframe(display, width="stretch", height=min(420, 38 + 35 * len(display)),
                 column_config={"Year": st.column_config.NumberColumn(format="%d"),
                                **{c: st.column_config.NumberColumn(format="%,.2f") for c in display.columns}})
    out = raw.reset_index()
    c1, c2, _ = st.columns([1, 1, 4])
    with c1:
        ui.download_csv(out, f"sri_lanka_{start}_{end}")
    with c2:
        ui.download_excel(out, f"sri_lanka_{start}_{end}")


def _snapshot(all_data: dict[str, tuple[Indicator, pd.Series]], latest_year: int) -> None:
    years = list(range(latest_year, 1959, -1))
    year = st.selectbox("Year", years, index=1 if len(years) > 1 else 0, key="snap_year",
                        help="The most recent year may still be incomplete for some indicators.")
    events = [e for e in EVENTS if e.year == year]
    if events:
        ui.insight(" ".join(f"**{e.year}, {e.short}.** {e.description}" for e in events))

    snap = hist.year_snapshot(all_data, year)
    if snap.empty:
        ui.empty_state(f"Data for {year}")
        return
    for category in CATEGORIES:
        rows = snap[snap["Category"] == category]
        if rows.empty:
            continue
        ui.section(category)
        view = pd.DataFrame({
            "Indicator": rows["Indicator"],
            str(year): [fmt.value(v, u) for v, u in zip(rows["Value"], rows["unit"])],
            "Year before": [fmt.value(v, u) for v, u in zip(rows["Previous year"], rows["unit"])],
            "Change": [fmt.change(c, "%" if cu == "pp" else "pct_change") for c, cu in zip(rows["Change"], rows["Change unit"])],
            "10-year average": [fmt.value(v, u) for v, u in zip(rows["10-year average"], rows["unit"])],
            "History": [detail_href(k) for k in rows["key"]],
        })
        st.dataframe(view, hide_index=True, width="stretch", column_config={
            "History": st.column_config.LinkColumn("History", display_text="Open", width="small")})
    ui.download_csv(snap.drop(columns=["key", "unit"]), f"sri_lanka_snapshot_{year}")


def _decades(all_data: dict[str, tuple[Indicator, pd.Series]]) -> None:
    available = [k for k in DECADE_KEYS if k in all_data]
    if not available:
        ui.empty_state("Decade data")
        return
    table = hist.decade_averages({all_data[k][0].short: all_data[k][1] for k in available})
    key = st.selectbox("Indicator", available, format_func=lambda k: all_data[k][0].label, key="dec_ind")
    col = all_data[key][0].short
    values = table[col].dropna()
    colors = [theme.SERIES[0] if v >= 0 else theme.SERIES[7] for v in values]
    charts.show(charts.bars(values.index, values.values, f"{all_data[key][0].label}, average by decade",
                                "%", colors=colors, text_format="%{y:.1f}%"), item=key)
    best = values.idxmax()
    ui.insight(f"The {best} had the highest average ({values.max():.1f}%) and the {values.idxmin()} the lowest "
               f"({values.min():.1f}%). Decade averages smooth out single-year shocks and show long-run shifts.")
    st.dataframe(table.round(2), width="stretch")


def _structure(start: int, end: int) -> None:
    data = _load(["agriculture", "industry", "services"])
    if len(data) < 3:
        ui.empty_state("Sector data")
        return
    frame = pd.DataFrame({WORLD_BANK[k].short: s for k, (_, s) in data.items()}).dropna()
    frame = frame[(frame.index >= min(start, end - 20)) & (frame.index <= end)]
    frame["Taxes and other"] = (100 - frame.sum(axis=1)).clip(lower=0)
    charts.show(charts.stacked_area({c: frame[c] for c in frame.columns}, "Share of GDP by sector", "% of GDP"))
    first, last = frame.index[0], frame.index[-1]
    ag_change = frame.loc[last, "Agriculture"] - frame.loc[first, "Agriculture"]
    sv_change = frame.loc[last, "Services"] - frame.loc[first, "Services"]
    ui.insight(f"Between {first} and {last} agriculture's share moved {ag_change:+.1f} pp and services' "
               f"{sv_change:+.1f} pp. A shrinking farm share and a growing services share is the typical path of "
               "structural transformation as incomes rise.")
    st.caption("Value added by sector. The remainder is net taxes on products, so the bands add up to 100%.")


def _timeline(all_data: dict[str, tuple[Indicator, pd.Series]]) -> None:
    growth = all_data.get("gdp_growth")
    if growth:
        charts.show(charts.lines({"Real GDP growth": growth[1]}, "Real GDP growth and major events since 1960",
                                     "%", events=True, reference=0, height=420), item="gdp_growth")
    ui.timeline(EVENTS)


# ------------------------------------------------------------------ page
def render() -> None:
    ui.page_header("History explorer",
                   "Look back over any period: how the economy grew, how prices moved and how its structure changed.")

    with st.spinner("Loading historical data"):
        all_data = _load(list(WORLD_BANK))
    if not all_data:
        ui.empty_state("Historical data")
        return
    latest_year = max(int(s.index.max()) for _, s in all_data.values())
    earliest_year = min(int(s.index.min()) for _, s in all_data.values())

    tab_trend, tab_year, tab_decade, tab_struct, tab_time = st.tabs(
        ["Trends", "Year snapshot", "Decades", "Economic structure", "Timeline"])

    with tab_trend:
        start, end = ui.period_picker(latest_year, earliest_year, key="hist_preset")
        options = [k for c in CATEGORIES for k, ind in WORLD_BANK.items() if ind.category == c and k in all_data]
        picked = st.multiselect(
            "Indicators", options, default=[k for k in DEFAULT_SELECTION if k in all_data],
            format_func=lambda k: f"{WORLD_BANK[k].label}", max_selections=MAX_SERIES, key="hist_pick",
            help=f"Choose up to {MAX_SERIES}. Each gets its own chart so different units are never mixed on one axis.")
        if not picked:
            st.info("Choose at least one indicator to see its history.")
        else:
            st.caption(f"Showing {start} to {end}. Events in this period: "
                       + (", ".join(f"{e.short} ({e.year})" for e in in_range(start, end)) or "none") + ".")
            _trends(start, end, {k: all_data[k] for k in picked})

    with tab_year:
        _snapshot(all_data, latest_year)
    with tab_decade:
        _decades(all_data)
    with tab_struct:
        _structure(latest_year - 29, latest_year)
    with tab_time:
        _timeline(all_data)
