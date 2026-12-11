"""Growth and the external sector: GDP, the business cycle, trade, remittances, tourism, reserves."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from lankapulse.analysis.timeseries import output_gap
from lankapulse.services import repository as repo
from lankapulse.ui import charts, components as ui, theme

KEYS = ["gdp_growth", "gdp_real", "gdp_pc", "exports_gdp", "imports_gdp", "current_account",
        "remittances", "tourist_arrivals", "reserves", "fdi"]


def _since(key: str, start: int = 1990, scale: float = 1.0):
    s, df = repo.wb_series(key)
    return (None, None) if s is None else (s[s.index >= start] / scale, df)


def _growth_tab() -> None:
    growth, gdf = _since("gdp_growth")
    pc, pdf = _since("gdp_pc")
    c1, c2 = st.columns(2, gap="medium")
    if growth is not None:
        with c1:
            charts.show(charts.lines({"Real GDP growth": growth}, "Real GDP growth", "%", events=True, reference=0), item="gdp_growth")
    if pc is not None:
        with c2:
            charts.show(charts.lines({"GDP per capita": pc}, "GDP per capita", "US$", events=True,
                                     colors=[theme.SERIES[2]]), item="gdp_pc")
    ui.source_note(gdf, pdf)

    ui.section("Output gap", "A Hodrick–Prescott filter splits real GDP into a smooth potential trend and the "
               "cyclical gap. A positive gap means the economy runs above capacity (inflation risk); a negative "
               "gap means spare capacity.")
    real, rdf = _since("gdp_real", 1980)
    if real is None or len(real) < 10:
        ui.empty_state("Real GDP")
        return
    lam = st.select_slider("Smoothing (λ)", [6.25, 25, 100, 400, 1600], value=100,
                           help="100 is the usual choice for annual data")
    gap = output_gap(real, lam)
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        charts.show(charts.lines({"Actual": gap["gdp"] / 1e12, "Potential (trend)": gap["potential"] / 1e12},
                                 "Real GDP and potential output", "LKR trillion, constant prices", events=True), item="gdp_real")
    with c2:
        charts.show(charts.lines({"Output gap": gap["gap_pct"]}, "Output gap", "% of potential", events=True,
                                 reference=0, colors=[theme.SERIES[6]]), item="gdp_real")
    last = gap["gap_pct"].iloc[-1]
    ui.insight(f"In {gap.index[-1]} the output gap was {last:+.1f}%. "
               + ("The economy is producing below potential, so there is spare capacity." if last < 0
                  else "The economy is running above trend; watch for inflation pressure.")
               + " End-of-sample estimates from an HP filter are revised as new data arrive.")
    ui.source_note(rdf)


def _trade_tab() -> None:
    exports, edf = _since("exports_gdp")
    imports, _ = _since("imports_gdp")
    ca, cdf = _since("current_account")
    if exports is not None and imports is not None:
        charts.show(charts.lines({"Exports": exports, "Imports": imports}, "Exports and imports", "% of GDP",
                                     events=True), item="exports_gdp")
        openness = (exports + imports).dropna()
        ui.insight(f"Trade openness (exports plus imports) was {openness.iloc[-1]:.0f}% of GDP in {openness.index[-1]}, "
                   f"against a peak of {openness.max():.0f}% in {openness.idxmax()}.")
    if ca is not None:
        charts.show(charts.lines({"Current account": ca}, "Current account balance", "% of GDP", events=True,
                                     reference=0, colors=[theme.SERIES[2]]), item="current_account")
    ui.source_note(edf, cdf)
    if exports is None and ca is None:
        ui.empty_state("Trade data")


def _flows_tab() -> None:
    rem, rdf = _since("remittances", scale=1e9)
    tour, tdf = _since("tourist_arrivals", scale=1e6)
    res, sdf = _since("reserves", scale=1e9)
    c1, c2 = st.columns(2, gap="medium")
    if rem is not None:
        with c1:
            charts.show(charts.lines({"Remittances": rem}, "Workers' remittances", "US$ bn", events=True,
                                     colors=[theme.SERIES[5]]), item="remittances")
    if tour is not None:
        with c2:
            charts.show(charts.lines({"Tourist arrivals": tour}, "International tourist arrivals", "million",
                                     events=True, colors=[theme.SERIES[3]]), item="tourist_arrivals")
    if res is not None:
        charts.show(charts.lines({"Reserves": res}, "Total reserves including gold", "US$ bn", events=True,
                                     colors=[theme.SERIES[6]]), item="reserves")
    ui.source_note(rdf, tdf, sdf)
    if rem is not None and res is not None:
        ui.insight(f"Remittances of ${rem.iloc[-1]:.1f} bn ({rem.index[-1]}) are one of Sri Lanka's largest sources of "
                   f"foreign exchange and helped rebuild reserves after 2022 (${res.iloc[-1]:.1f} bn in {res.index[-1]}).")
        parts = [rem.rename("remittances_usd_bn"), res.rename("reserves_usd_bn")]
        if tour is not None:
            parts.append(tour.rename("tourists_mn"))
        ui.download_csv(pd.concat(parts, axis=1).rename_axis("year").reset_index(), "external_sector")


def render() -> None:
    ui.page_header("Growth and the external sector",
                   "Output, the business cycle, and Sri Lanka's links with the world economy.")
    repo.prefetch(KEYS)
    tabs = st.tabs(["Growth and business cycle", "Trade and current account", "Remittances, tourism and reserves"])
    with tabs[0]:
        _growth_tab()
    with tabs[1]:
        _trade_tab()
    with tabs[2]:
        _flows_tab()
