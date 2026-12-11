"""Indicator detail: the full history of one item, opened by clicking any card,
market-tape figure or chart's "Full history" link. The item comes from the URL,
for example /indicator?id=gdp_growth (see ui/navigation.py for the id format)."""
from __future__ import annotations

from datetime import date
from typing import Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from lankapulse.analysis import history as hist
from lankapulse.analysis.series import between, to_series
from lankapulse.catalog import IMF, WORLD_BANK, Indicator
from lankapulse.events import in_range
from lankapulse.services import repository as repo
from lankapulse.settings import INFLATION_TARGET, PEER_COUNTRIES
from lankapulse.sources.fx import BASKET, NAMES
from lankapulse.ui import charts, components as ui, formatting as fmt, live, navigation, theme

PEERS_SHOWN = ["LKA", "IND", "BGD", "VNM"]


# ======================================================================
# Annual indicators (World Bank, IMF)
# ======================================================================
def _annual(ind: Indicator, source: str) -> None:
    ui.page_header(ind.label, ind.description or f"{ind.category}. Annual data.")
    if source == "wb":
        s, df = repo.wb_series(ind.key)
        projections, proj_df = (repo.imf_series(ind.key) if ind.key in IMF else (None, None))
    else:
        s, df = repo.imf_series(ind.key)
        projections, proj_df = None, None
    if s is None or s.dropna().empty:
        ui.empty_state(ind.label)
        return
    s = s.dropna()
    if source == "imf":                      # split IMF data into actual and projected
        projections = s
        s = s[s.index < date.today().year]

    year, value, change = int(s.index[-1]), float(s.iloc[-1]), None
    if len(s) > 1:
        prev = float(s.iloc[-2])
        change = (value - prev) if ind.kind == "rate" else ((value / prev - 1) * 100 if prev else None)
    ten = s[s.index > year - 10]
    cards = [
        ui.Card("Latest", fmt.value(value, ind.unit), str(year),
                fmt.change(change, ind.unit if ind.kind == "rate" else "pct_change"),
                fmt.tone(change, ind.higher_is_better), "vs year before", spark=s.tail(15).tolist()),
        ui.Card("10-year average", fmt.value(ten.mean(), ind.unit), f"{ten.index[0]} to {year}"),
        ui.Card("Highest on record", fmt.value(s.max(), ind.unit), str(s.idxmax())),
        ui.Card("Lowest on record", fmt.value(s.min(), ind.unit), str(s.idxmin())),
    ]
    if ind.kind == "level" and len(ten) > 1:
        growth = hist.cagr(float(ten.iloc[0]), value, year - int(ten.index[0]))
        cards[1] = ui.Card("Growth over 10 years", fmt.value(growth, "%") + " a year" if growth is not None else "—",
                           f"{ten.index[0]} to {year}", note="compound")
    ui.card_grid(cards)

    ui.section("History")
    start, end = ui.period_picker(year, int(s.index[0]), key=f"detail_period_{ind.key}", default="All years")
    window = between(s, start, end)
    divisor, axis = fmt.scale_for_chart(ind.unit, window.max())
    series = {ind.short: window / divisor}
    proj_from = None
    if projections is not None:
        show_proj = st.toggle("Show IMF projections", value=True, key=f"detail_proj_{ind.key}")
        if show_proj:
            future = projections[projections.index >= date.today().year]
            if not future.empty:
                series = {ind.short: pd.concat([window, future]).sort_index() / divisor}
                proj_from = date.today().year
    reference, ref_label = None, ""
    if ind.key == "inflation":
        reference, ref_label = INFLATION_TARGET, "5% target"
    elif ind.unit == "%" and window.min() < 0:
        reference = 0
    fig = charts.lines(series, f"{ind.label}, {start} to {end}", axis, events=True, projections_from=proj_from,
                       reference=reference, reference_label=ref_label, markers=end - start <= 30, height=460)
    charts.show(fig, key=f"detail_{ind.key}")
    ui.source_note(df, proj_df)

    summ = hist.summarize(window, ind.kind)
    if summ:
        growth_stat = (("Compound growth", fmt.value(summ.cagr, "%") + " a year" if summ.cagr is not None else "—",
                        f"{fmt.change(summ.pct_change, 'pct_change')} in total") if ind.kind == "level" else
                       ("Change", fmt.change(summ.change, "%"), f"{summ.start_year} to {summ.end_year}"))
        ui.stat_strip([
            (f"{summ.start_year} to {summ.end_year}", f"{fmt.value(summ.start, ind.unit)} → {fmt.value(summ.end, ind.unit)}",
             f"{summ.n} years"),
            growth_stat,
            ("Average", fmt.value(summ.mean, ind.unit), f"variation ±{fmt.value(summ.std, ind.unit)}"),
            ("Highest and lowest", f"{summ.max_year} and {summ.min_year}",
             f"{fmt.value(summ.max_value, ind.unit)} and {fmt.value(summ.min_value, ind.unit)}"),
        ], wide=True)
    events = in_range(start, end)
    if events:
        with st.expander(f"What happened in this period ({len(events)} events)"):
            ui.timeline(events)

    # best and worst years
    top, bottom = hist.best_and_worst(window, 5)
    good_word = {True: ("Best years", "Worst years"), False: ("Worst years", "Best years")}.get(
        ind.higher_is_better, ("Highest years", "Lowest years"))
    c1, c2 = st.columns(2, gap="medium")
    for col, title, data in ((c1, good_word[0], top), (c2, good_word[1], bottom)):
        with col:
            ui.section(title)
            st.dataframe(pd.DataFrame({"Year": data.index.astype(str), "Value": [fmt.value(v, ind.unit) for v in data]}),
                         hide_index=True, width="stretch")

    # year-by-year table
    ui.section("Year by year", "Downloads keep the full, unrounded values.")
    table = pd.DataFrame({"Year": window.index, "Value": window.values})
    table["Change"] = (table["Value"].diff() if ind.kind == "rate" else table["Value"].pct_change() * 100)
    view = table.sort_values("Year", ascending=False)
    st.dataframe(pd.DataFrame({
        "Year": view["Year"].astype(str),
        ind.label: [fmt.value(v, ind.unit, 2) for v in view["Value"]],
        "Change": [fmt.change(c, "%" if ind.kind == "rate" else "pct_change") for c in view["Change"]],
    }), hide_index=True, width="stretch", height=min(460, 38 + 35 * len(view)))
    c1, c2, _ = st.columns([1, 1, 4])
    with c1:
        ui.download_csv(table, f"{ind.key}_{start}_{end}")
    with c2:
        ui.download_excel(table, f"{ind.key}_{start}_{end}")

    if source == "wb":
        _peers(ind, start, end)
    _related(ind)


def _peers(ind: Indicator, start: int, end: int) -> None:
    df = repo.wb(ind.key, tuple(PEER_COUNTRIES))
    if df is None:
        return
    ui.section("Compared with neighbours")
    divisor, axis = fmt.scale_for_chart(ind.unit, df["value"].max())
    series = {PEER_COUNTRIES[c]: between(to_series(df, c), start, end) / divisor for c in PEERS_SHOWN}
    charts.show(charts.lines(series, f"{ind.short}: Sri Lanka and neighbours", axis, height=380),
                key=f"detail_peers_{ind.key}")


def _related(ind: Indicator) -> None:
    others = [i for i in WORLD_BANK.values() if i.category == ind.category and i.key != ind.key]
    if not others:
        return
    ui.section(f"More in {ind.category.lower()}")
    with st.container(horizontal=True, gap="small"):
        for other in others:
            navigation.history_link(other.key, other.label)


# ======================================================================
# Exchange rates
# ======================================================================
def _fx(currency: str) -> None:
    name = NAMES.get(currency, currency)
    ui.page_header(f"{name} in rupees", f"How many rupees one {name} costs: live prices and the full history.")

    def live_section() -> None:
        live.badge()
        intraday = repo.fx_intraday(currency)
        daily = repo.fx_history("1y", currency)
        cards = []
        if intraday is not None and not intraday.empty:
            last = intraday.iloc[-1]
            today = intraday[intraday["date"].dt.date == last["date"].date()]
            prev_close = intraday[intraday["date"].dt.date < last["date"].date()]
            change = last.rate - prev_close.iloc[-1].rate if not prev_close.empty else None
            cards.append(ui.Card("Latest price", fmt.value(last.rate, "lkr"), f"{last['date']:%d %b, %H:%M}",
                                 f"{change:+.2f}" if change is not None else "",
                                 "bad" if (change or 0) > 0 else "good" if (change or 0) < 0 else "neutral",
                                 "since yesterday's close"))
            if len(today) > 1:
                cards.append(ui.Card("Today's range", f"Rs. {today.rate.max() - today.rate.min():,.2f}",
                                     f"{today.rate.min():,.2f} to {today.rate.max():,.2f}",
                                     note=f"{len(today)} price updates"))
        if daily is not None and len(daily) > 1:
            s = daily.set_index("date")["rate"]
            if not cards:
                cards.append(ui.Card("Latest close", fmt.value(s.iloc[-1], "lkr"), f"{s.index[-1]:%d %b %Y}"))
            cards.append(ui.Card("12-month change", f"{(s.iloc[-1] / s.iloc[0] - 1) * 100:+.1f}%",
                                 "positive = weaker rupee"))
            cards.append(ui.Card("12-month high", fmt.value(s.max(), "lkr"), f"{s.idxmax():%d %b %Y}",
                                 note=f"low {s.min():,.2f} on {s.idxmin():%d %b}"))
        if cards:
            ui.card_grid(cards)
        if intraday is not None and len(intraday) > 5:
            fig = charts.lines({f"{currency}/LKR": intraday.set_index("date")["rate"]},
                               "Last 5 trading days, every 5 minutes (Sri Lanka time)", "LKR",
                               colors=[theme.SERIES[2]], height=340)
            charts.show(fig, key=f"fx_intraday_{currency}")
            ui.source_note(intraday)
        elif not cards:
            ui.empty_state(f"{currency}/LKR prices")

    live.live(live_section)

    ui.section("Daily history")
    period = st.segmented_control("Period", ["1mo", "6mo", "1y", "2y", "5y", "10y", "max"], default="5y",
                                  key=f"fx_detail_period_{currency}") or "5y"
    data = repo.fx_history(period, currency)
    if data is None or data.empty:
        ui.empty_state(f"{currency}/LKR history")
        return
    s = data.set_index("date")["rate"]
    fig = go.Figure(go.Scatter(x=s.index, y=s.values, name=f"{currency}/LKR", mode="lines",
                               line=dict(color=theme.SERIES[2], width=2)))
    fig.update_xaxes(rangeslider=dict(visible=True, thickness=0.06),
                     rangeselector=dict(x=1, xanchor="right", y=1.02, yanchor="bottom",
                                        bgcolor="#EEF1F4", activecolor="#CFE6DE", buttons=[dict(count=1, label="1m", step="month", stepmode="backward"),
                                                 dict(count=6, label="6m", step="month", stepmode="backward"),
                                                 dict(count=1, label="1y", step="year", stepmode="backward"),
                                                 dict(step="all", label="All")]))
    charts.show(charts.finish(fig, f"{name} in rupees, daily close", "LKR", 480, legend=False),
                key=f"fx_daily_{currency}")
    ui.source_note(data)
    st.caption("Drag the handles under the chart, or use the 1m / 6m / 1y buttons, to zoom into a period.")

    yearly = s.groupby(s.index.year).agg(["mean", "min", "max", "last"])
    yearly["change"] = yearly["last"].pct_change() * 100
    ui.section("Year by year")
    st.dataframe(pd.DataFrame({
        "Year": yearly.index.astype(str)[::-1],
        "Average": [f"{v:,.2f}" for v in yearly["mean"][::-1]],
        "Low": [f"{v:,.2f}" for v in yearly["min"][::-1]],
        "High": [f"{v:,.2f}" for v in yearly["max"][::-1]],
        "Year-end": [f"{v:,.2f}" for v in yearly["last"][::-1]],
        "Change": [fmt.change(v, "pct_change") for v in yearly["change"][::-1]],
    }), hide_index=True, width="stretch")
    ui.download_csv(data[["date", "rate"]], f"{currency.lower()}_lkr_{period}")

    ui.section("Other currencies")
    with st.container(horizontal=True, gap="small"):
        for other in [c for c in BASKET if c != currency]:
            navigation.history_link(f"fx:{other}", NAMES[other])


# ======================================================================
# CBSL tables
# ======================================================================
def _opr() -> None:
    ui.page_header("Overnight Policy Rate", "The Central Bank of Sri Lanka's policy interest rate, decision by decision.")
    pr = repo.policy_rates()
    if pr is None or pr.empty:
        ui.empty_state("The policy rate table")
        return
    last = pr.iloc[-1]
    ui.card_grid([
        ui.Card("Current OPR", f"{last.opr:.2f}%", f"{last.date:%d %b %Y}", note=last.decision, spark=pr.opr.tolist()),
        ui.Card("Highest since introduced", f"{pr.opr.max():.2f}%", f"{pr.loc[pr.opr.idxmax(), 'date']:%b %Y}"),
        ui.Card("Lowest since introduced", f"{pr.opr.min():.2f}%", f"{pr.loc[pr.opr.idxmin(), 'date']:%b %Y}"),
        ui.Card("Decisions recorded", str(len(pr)), f"since {pr.date.iloc[0]:%b %Y}"),
    ])
    fig = go.Figure(go.Scatter(x=pr["date"], y=pr["opr"], mode="lines+markers", line_shape="hv",
                               line=dict(color=theme.SERIES[0], width=2),
                               marker=dict(size=8, line=dict(color="white", width=2)), customdata=pr[["decision"]],
                               hovertemplate="%{x|%d %b %Y}<br>OPR %{y:.2f}%<br>%{customdata[0]}<extra></extra>"))
    charts.show(charts.finish(fig, "OPR decisions", "%", 420, legend=False), key="detail_opr")
    ui.source_note(pr)
    st.dataframe(pr.sort_values("date", ascending=False).assign(date=lambda d: d.date.dt.strftime("%d %b %Y")),
                 hide_index=True, width="stretch")
    st.caption("Add new decisions on the Data and alerts page.")


def _ccpi() -> None:
    ui.page_header("Monthly inflation (CCPI)", "Colombo Consumer Price Index, year-on-year, from your monthly table.")
    m = repo.monthly()
    rows = m.dropna(subset=["ccpi_inflation_yoy"]) if m is not None else None
    if rows is None or rows.empty:
        ui.empty_state("Monthly CCPI figures")
        return
    s = rows.set_index("month")["ccpi_inflation_yoy"]
    charts.show(charts.lines({"CCPI inflation": s}, "CCPI inflation, year on year", "%", markers=True,
                             reference=INFLATION_TARGET, reference_label="5% target", colors=[theme.SERIES[1]],
                             height=420), key="detail_ccpi")
    ui.source_note(m)
    st.dataframe(rows[["month", "ccpi_inflation_yoy", "ncpi_inflation_yoy", "notes"]]
                 .sort_values("month", ascending=False).assign(month=lambda d: d.month.dt.strftime("%b %Y")),
                 hide_index=True, width="stretch")
    st.caption("Add each month's figure on the Data and alerts page. For the annual series since 1960, open:")
    navigation.history_link("inflation", "Inflation, annual history")


# ======================================================================
def _resolve(item: str) -> Optional[tuple]:
    if item in WORLD_BANK:
        return _annual, (WORLD_BANK[item], "wb")
    if item.startswith("imf:") and item[4:] in IMF:
        return _annual, (IMF[item[4:]], "imf")
    if item.startswith("fx:") and item[3:] in BASKET:
        return _fx, (item[3:],)
    if item == "opr":
        return _opr, ()
    if item == "ccpi":
        return _ccpi, ()
    return None


def render() -> None:
    item = st.query_params.get("id", "gdp_growth")
    st.markdown("<div style='height:.4rem'></div>", unsafe_allow_html=True)
    with st.container(horizontal=True, gap="medium"):
        navigation.page("overview", "Back to overview", ":material/arrow_back:")
        navigation.page("history", "History explorer", ":material/history:")
    target = _resolve(item)
    if target is None:
        ui.page_header("Item not found", f"There is no indicator called '{item}'.")
        st.info("Open an indicator from the Overview or the History explorer.")
        return
    fn, args = target
    fn(*args)
