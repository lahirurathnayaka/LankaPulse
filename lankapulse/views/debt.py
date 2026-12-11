"""Public debt and the fiscal position, with a debt-dynamics simulator."""
from __future__ import annotations

from datetime import date

import plotly.graph_objects as go
import streamlit as st

from lankapulse.analysis import macro
from lankapulse.services import repository as repo
from lankapulse.ui import charts, components as ui, theme


def render() -> None:
    ui.page_header("Public debt and the budget",
                   "Government debt, the budget balance, and a simulator for debt sustainability.")
    this_year = date.today().year

    debt, debt_df = repo.imf_series("gov_debt")
    balance, bal_df = repo.imf_series("fiscal_balance")
    c1, c2 = st.columns(2, gap="medium")
    if debt is not None:
        with c1:
            charts.show(charts.lines({"Government debt": debt[debt.index >= 2000]}, "General government gross debt",
                                     "% of GDP", events=True, projections_from=this_year,
                                     colors=[theme.SERIES[7]]), item="imf:gov_debt")
    if balance is not None:
        with c2:
            charts.show(charts.lines({"Fiscal balance": balance[balance.index >= 2000]}, "Budget balance",
                                     "% of GDP (+ = surplus)", events=True, projections_from=this_year,
                                     reference=0), item="imf:fiscal_balance")
    ui.source_note(debt_df, bal_df)
    if debt is None and balance is None:
        ui.empty_state("IMF fiscal data")

    ui.section("Debt sustainability simulator",
               "The debt ratio evolves as d(t+1) = d(t) × (1 + r) / (1 + g) − pb, where r is the interest rate on "
               "debt, g is nominal GDP growth and pb is the primary balance.")
    start_default = float(debt.loc[this_year]) if debt is not None and this_year in debt.index else 100.0
    c1, c2, c3, c4 = st.columns(4)
    d0 = c1.number_input("Starting debt (% of GDP)", 0.0, 300.0, round(start_default, 1), 1.0)
    r = c2.slider("Interest rate r (%)", 0.0, 20.0, 8.0, 0.25)
    g = c3.slider("Nominal GDP growth g (%)", -10.0, 25.0, 9.0, 0.25)
    pb = c4.slider("Primary balance pb (% of GDP)", -8.0, 8.0, 2.3, 0.1,
                   help="The IMF programme targets a primary surplus of about 2.3% of GDP")
    years = st.slider("Years to project", 5, 25, 10)

    path = macro.debt_path(d0, r, g, pb, years)
    no_surplus = macro.debt_path(d0, r, g, 0.0, years)
    stabilising = macro.debt_stabilising_pb(d0, r, g)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=path.year + this_year, y=path.debt_gdp, name="Your scenario",
                             line=dict(color=theme.SERIES[0], width=2)))
    fig.add_trace(go.Scatter(x=no_surplus.year + this_year, y=no_surplus.debt_gdp, name="Balanced primary budget",
                             line=dict(color=theme.SERIES[1], width=2, dash="dash")))
    fig.add_hline(y=95, line=dict(color=theme.NEUTRAL, width=1, dash="dot"),
                  annotation_text="IMF programme anchor, about 95% by 2032", annotation_position="top left",
                  annotation_font=dict(color=theme.MUTED, size=11))
    charts.show(charts.finish(fig, "Projected debt", "% of GDP", 420))

    end = path.debt_gdp.iloc[-1]
    ui.card_grid([
        ui.Card(f"Debt after {years} years", f"{end:.1f}%", delta=f"{end - d0:+.1f} pp",
                tone="good" if end < d0 else "bad"),
        ui.Card("Primary balance that keeps debt stable", f"{stabilising:.2f}%", "of GDP"),
        ui.Card("Interest–growth gap (r − g)", f"{r - g:+.2f} pp"),
    ])
    if r < g:
        ui.insight("Growth exceeds the interest rate (**r < g**), so the debt ratio tends to fall on its own. "
                   "Strong growth is the easiest path to sustainability.")
    else:
        ui.insight(f"The interest rate exceeds growth (**r > g**), so debt snowballs unless the government runs a primary "
                   f"surplus of at least {stabilising:.1f}% of GDP. This is why fiscal consolidation and debt "
                   "restructuring were central to Sri Lanka's recovery.")
