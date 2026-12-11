"""Monetary policy: CBSL decisions, the real policy rate and a Taylor-rule benchmark."""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from lankapulse.analysis import macro
from lankapulse.analysis.series import latest
from lankapulse.analysis.timeseries import output_gap
from lankapulse.services import repository as repo
from lankapulse.settings import INFLATION_TARGET
from lankapulse.ui import charts, components as ui, theme


def _current_inflation() -> tuple[float | None, str]:
    monthly = repo.monthly()
    if monthly is not None and monthly["ccpi_inflation_yoy"].notna().any():
        row = monthly.dropna(subset=["ccpi_inflation_yoy"]).iloc[-1]
        return float(row.ccpi_inflation_yoy), f"CCPI {row.month:%b %Y}"
    s, _ = repo.wb_series("inflation")
    if s is not None:
        year, value, _ = latest(s)
        return value, f"annual {year}"
    return None, ""


def render() -> None:
    ui.page_header("Monetary policy",
                   "What the Central Bank of Sri Lanka is doing, and what economic theory says it should do.")
    pr = repo.policy_rates()
    if pr is None or pr.empty:
        ui.empty_state("The policy rate table (data/manual/cbsl_policy_rate.csv)")
        return

    last = pr.iloc[-1]
    prev = pr.iloc[-2].opr if len(pr) > 1 else last.opr
    ui.card_grid([
        ui.Card("Overnight Policy Rate", f"{last.opr:.2f}%", f"{last.date:%d %b %Y}",
                f"{last.opr - prev:+.2f} pp" if last.opr != prev else "", "neutral", last.decision,
                spark=pr["opr"].tolist(), item="opr"),
        ui.Card("Standing Deposit Facility", f"{last.opr - 0.5:.2f}%", "OPR − 0.50"),
        ui.Card("Standing Lending Facility", f"{last.opr + 0.5:.2f}%", "OPR + 0.50"),
    ])

    fig = go.Figure(go.Scatter(
        x=pr["date"], y=pr["opr"], mode="lines+markers", line_shape="hv", name="OPR",
        line=dict(color=theme.SERIES[0], width=2), marker=dict(size=8, line=dict(color="white", width=2)),
        customdata=pr[["decision"]], hovertemplate="%{x|%d %b %Y}<br>OPR %{y:.2f}%<br>%{customdata[0]}<extra></extra>"))
    charts.show(charts.finish(fig, "Overnight Policy Rate decisions", "%", legend=False), item="opr")
    ui.source_note(pr)
    with st.expander("Decision history"):
        st.dataframe(pr.assign(date=pr.date.dt.strftime("%Y-%m-%d")), hide_index=True, width="stretch")
        st.caption("Add each new decision on the Data and alerts page (six reviews a year).")

    ui.section("Real policy rate", "Policy rate minus inflation. Positive means policy is restraining demand.")
    infl_now, infl_label = _current_inflation()
    inflation = st.number_input(f"Current inflation, % (default: {infl_label or 'not available'})", -10.0, 100.0,
                                float(infl_now if infl_now is not None else INFLATION_TARGET), 0.1)
    rr = macro.real_rate(last.opr, inflation)
    st.metric("Real policy rate", f"{rr:.2f}%")
    stance = "restrictive" if rr > 1 else "roughly neutral" if rr > -1 else "accommodative"
    ui.insight(f"At {rr:.1f}%, policy is **{stance}**. A positive real rate cools demand and inflation; a negative "
               "one supports borrowing and spending.")

    ui.section("Taylor-rule benchmark",
               "i = r* + π + a(π − π*) + 0.5 × output gap. Adjust the assumptions and compare with the actual OPR.")
    real, _ = repo.wb_series("gdp_real")
    gap_now = float(output_gap(real)["gap_pct"].iloc[-1]) if real is not None else 0.0
    c1, c2, c3, c4 = st.columns(4)
    r_star = c1.number_input("Neutral real rate r* (%)", -2.0, 8.0, 2.0, 0.25)
    pi = c2.number_input("Inflation π (%)", -10.0, 100.0, float(inflation), 0.1, key="taylor_pi")
    gap = c3.number_input("Output gap (%)", -20.0, 20.0, round(gap_now, 1), 0.1,
                          help="Default: latest HP-filter estimate (Growth page)")
    a_pi = c4.number_input("Weight on inflation a", 0.0, 3.0, 0.5, 0.1)
    implied = macro.taylor_rate(pi, gap, INFLATION_TARGET, r_star, a_pi, 0.5)
    ui.card_grid([
        ui.Card("Taylor-rule rate", f"{implied:.2f}%"),
        ui.Card("Actual OPR", f"{last.opr:.2f}%"),
        ui.Card("Difference", f"{last.opr - implied:+.2f} pp", note="actual minus rule"),
    ])
    if last.opr > implied + 0.5:
        ui.insight("The actual rate is **above** the benchmark: policy is tighter than the rule implies, perhaps to "
                   "protect the rupee or anchor inflation expectations.")
    elif last.opr < implied - 0.5:
        ui.insight("The actual rate is **below** the benchmark: policy is looser than the rule implies, perhaps to "
                   "support the recovery.")
    else:
        ui.insight("The actual rate is close to the Taylor-rule benchmark.")

    infl_s, _ = repo.wb_series("inflation")
    if infl_s is not None and real is not None:
        gaps = output_gap(real)["gap_pct"]
        rule = (r_star + infl_s + a_pi * (infl_s - INFLATION_TARGET) + 0.5 * gaps).dropna()
        series = {"Taylor-rule rate": rule[rule.index >= 2000]}
        lend, _ = repo.wb_series("lending_rate")
        if lend is not None:
            series["Average lending rate"] = lend[lend.index >= 2000]
        charts.show(charts.lines(series, "Taylor-rule rate and the market lending rate", "%", events=True), item="lending_rate")
        st.caption("Annual data. The lending rate stands in for policy because the OPR only exists since November 2024.")
