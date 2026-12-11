"""Overview: the market tape, headline indicators, alerts, trends and the automatic brief."""
from __future__ import annotations

from datetime import date

import streamlit as st

from lankapulse.services import brief
from lankapulse.services import repository as repo
from lankapulse.settings import INFLATION_TARGET
from lankapulse.storage import database as db
from lankapulse.ui import charts, components as ui, formatting as fmt, live, theme
from lankapulse.views.common import reading_card, wb

ALERT_METRICS = {
    "USD/LKR rate": "fx",
    "Inflation (%)": "_inflation",
    "Policy rate OPR (%)": "opr",
    "GDP growth (%)": "gdp_growth",
    "Unemployment (%)": "unemployment",
}


def alert_value(snap: dict, metric: str):
    if metric == "Inflation (%)":
        return brief.current_inflation(snap)[0]
    reading = snap.get(ALERT_METRICS[metric])
    return reading.value if reading is not None else None


def _tape(snap: dict) -> None:
    fx, opr = snap["fx"], snap["opr"]
    infl, infl_label = brief.current_inflation(snap)
    items = [
        ui.TapeItem("US dollar in rupees", fmt.value(fx.value, "lkr"),
                    f"{fx.change:+.2f} since yesterday" if fx.change is not None else "", fx.period, item="fx:USD"),
        ui.TapeItem("Inflation", fmt.value(infl, "%"), f"target {INFLATION_TARGET:.0f}%", infl_label,
                    item="ccpi" if snap["ccpi"].ok else "inflation"),
        ui.TapeItem("Policy rate (OPR)", fmt.value(opr.value, "%", 2), opr.note, opr.period, item="opr"),
    ]
    if snap.get("imf_growth_now") is not None:
        items.append(ui.TapeItem(f"GDP growth forecast {date.today().year}",
                                 fmt.value(snap["imf_growth_now"], "%"),
                                 f"next year {snap['imf_growth_next']:.1f}%" if snap.get("imf_growth_next") is not None else "",
                                 "IMF World Economic Outlook", item="gdp_growth"))
    ui.market_tape(items)


def render() -> None:
    ui.page_header("Sri Lanka's economy today",
                   "The latest exchange rate, inflation and policy rate, with the long-run indicators behind them.")

    def live_block() -> None:
        live.badge()
        snap_now = brief.snapshot()
        for alert in db.list_alerts():
            v = alert_value(snap_now, alert["metric"])
            if v is None:
                continue
            crossed = v > alert["threshold"] if alert["direction"] == "above" else v < alert["threshold"]
            if crossed:
                st.error(f"**{alert['metric']}** is {v:,.2f}, {alert['direction']} your limit of "
                         f"{alert['threshold']:,.2f}.", icon=":material/notifications_active:")
        _tape(snap_now)

    with st.spinner("Collecting the latest figures"):
        snap = brief.snapshot()
    if not snap["gdp_growth"].ok and not snap["fx"].ok:
        st.warning("Live data couldn't be downloaded. Check the internet connection, then select **Download "
                   "everything now** in the sidebar. The policy rate and monthly figures still come from your "
                   "local tables.")
    live.live(live_block)
    st.caption("Select any figure, card or chart link to open its full history.")

    ui.section("Headline indicators", "Latest annual values with their last 12 years as a sparkline. Select a card for its full history.")
    ui.card_grid([
        reading_card(snap["gdp_growth"], wb("gdp_growth")),
        reading_card(snap["gdp_usd"], wb("gdp_usd"), "Size of the economy"),
        reading_card(snap["gdp_pc"], wb("gdp_pc")),
        reading_card(snap["unemployment"], wb("unemployment")),
        reading_card(snap["reserves"], wb("reserves")),
        reading_card(snap["remittances"], wb("remittances")),
        reading_card(snap["current_account"], wb("current_account")),
        reading_card(snap["tourist_arrivals"], wb("tourist_arrivals")),
    ])

    ui.section("Trends since 2000", "Dashed lines are IMF projections; dotted lines mark major events.")
    this_year = date.today().year
    left, right = st.columns(2, gap="medium")
    with left:
        growth, gdf = repo.imf_series("gdp_growth")
        if growth is None:
            growth, gdf = repo.wb_series("gdp_growth")
        if growth is not None:
            charts.show(charts.lines({"Real GDP growth": growth[growth.index >= 2000]}, "Real GDP growth", "%",
                                         events=True, projections_from=this_year, reference=0), item="gdp_growth")
            ui.source_note(gdf)
    with right:
        infl, idf = repo.imf_series("inflation")
        if infl is None:
            infl, idf = repo.wb_series("inflation")
        if infl is not None:
            charts.show(charts.lines({"Inflation": infl[infl.index >= 2000]}, "Inflation", "%",
                                         events=True, projections_from=this_year, colors=[theme.SERIES[1]],
                                         reference=INFLATION_TARGET, reference_label="5% target"), item="inflation")
            ui.source_note(idf)

    left, right = st.columns(2, gap="medium")
    with left:
        fx = repo.fx_history("5y")
        if fx is not None and not fx.empty:
            charts.show(charts.lines({"USD/LKR": fx.set_index("date")["usd_lkr"]},
                                         "US dollar in rupees, last 5 years", "LKR",
                                         colors=[theme.SERIES[2]]), item="fx:USD")
            ui.source_note(fx)
    with right:
        reserves, rdf = repo.wb_series("reserves")
        if reserves is not None:
            s = reserves[reserves.index >= 2000] / 1e9
            charts.show(charts.lines({"Reserves": s}, "Total reserves", "US$ bn", events=True,
                                         colors=[theme.SERIES[6]]), item="reserves")
            ui.source_note(rdf)

    ui.section("Automatic brief", "A written reading of the numbers above. Download it from the AI Analyst page.")
    with st.container(border=True):
        st.markdown(brief.build_brief(snap))
