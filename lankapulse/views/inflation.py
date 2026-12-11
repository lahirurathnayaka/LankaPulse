"""Inflation and prices: history vs target, real interest rates, purchasing power,
exchange-rate pass-through and the Phillips curve."""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from lankapulse.analysis import macro
from lankapulse.analysis.series import pct_change
from lankapulse.analysis.statistics import lag_correlation, ols
from lankapulse.services import repository as repo
from lankapulse.settings import INFLATION_TARGET
from lankapulse.ui import charts, components as ui, theme


def _history(infl, infl_df) -> None:
    start = st.slider("From year", int(infl.index.min()), int(infl.index.max()) - 5, 1990, key="inf_start")
    s = infl[infl.index >= start]
    charts.show(charts.lines({"Inflation": s}, "Consumer price inflation", "% per year", events=True,
                                 reference=INFLATION_TARGET, reference_label="5% target",
                                 colors=[theme.SERIES[1]], height=400), item="inflation")
    ui.source_note(infl_df)
    within = ((s >= 4) & (s <= 6)).sum()
    ui.stat_strip([
        ("Average", f"{s.mean():.1f}%", f"{start} to {s.index[-1]}"),
        ("Highest", f"{s.max():.1f}%", str(s.idxmax())),
        ("Lowest", f"{s.min():.1f}%", str(s.idxmin())),
        ("Years near target (4–6%)", f"{within} of {len(s)}", f"{within / len(s) * 100:.0f}% of years"),
    ], wide=True)
    ui.insight(f"Since {start} prices have risen by {s.mean():.1f}% a year on average, against the Central Bank's "
               f"5% target. The peak was {s.max():.1f}% in {s.idxmax()}.")
    ui.download_csv(s.rename("inflation_pct").rename_axis("year").reset_index(), "inflation_history")


def _real_rates(infl, infl_df) -> None:
    st.markdown("The **real interest rate** is what a saver earns after inflation, using the Fisher equation "
                "(1 + i) / (1 + π) − 1.")
    dep, dep_df = repo.wb_series("deposit_rate")
    lend, lend_df = repo.wb_series("lending_rate")
    series = {"Inflation": infl}
    if dep is not None:
        series["Real deposit rate"] = macro.real_rate_series(dep, infl)
    if lend is not None:
        series["Real lending rate"] = macro.real_rate_series(lend, infl)
    series = {k: v[v.index >= 2000] for k, v in series.items()}
    charts.show(charts.lines(series, "Inflation and real interest rates", "%", events=True, reference=0,
                                 colors=[theme.SERIES[1], theme.SERIES[0], theme.SERIES[6]]), item="real_rate")
    ui.source_note(infl_df, dep_df, lend_df)

    ui.section("Is a fixed deposit beating inflation?")
    c1, c2, c3 = st.columns(3)
    nominal = c1.number_input("Deposit interest rate (%)", 0.0, 50.0, 9.0, 0.25)
    expected = c2.number_input("Expected inflation (%)", -10.0, 100.0, 5.0, 0.25)
    amount = c3.number_input("Amount deposited (Rs.)", 0.0, 1e10, 100000.0, 10000.0)
    rr = macro.real_rate(nominal, expected)
    c1, c2 = st.columns(2)
    c1.metric("Real return", f"{rr:.2f}%")
    c2.metric("Gain in buying power after one year", f"Rs. {amount * rr / 100:,.0f}")
    if rr < 0:
        st.error("The deposit loses buying power: inflation is higher than the interest rate.")
    else:
        st.success("The deposit grows in real terms.")


def _purchasing_power() -> None:
    cpi, cpi_df = repo.wb_series("cpi_index")
    if cpi is None:
        ui.empty_state("The consumer price index")
        return
    years = list(cpi.index)
    c1, c2, c3 = st.columns(3)
    amount = c1.number_input("Amount (Rs.)", 1.0, 1e10, 1000.0, 100.0)
    y0 = c2.selectbox("In the year", years, index=years.index(2010) if 2010 in years else 0)
    y1 = c3.selectbox("Is worth, in the year", years, index=len(years) - 1)
    worth = macro.purchasing_power(cpi, amount, y0, y1)
    st.metric(f"Rs. {amount:,.0f} in {y0} buys the same as", f"Rs. {worth:,.0f} in {y1}")
    ui.insight(f"Prices in {y1} are {cpi.loc[y1] / cpi.loc[y0]:.1f} times their {y0} level. Cash kept since {y0} "
               f"now buys only {100 * cpi.loc[y0] / cpi.loc[y1]:.0f}% of what it did.")
    path = cpi[cpi.index >= y0] / cpi.loc[y0] * amount
    charts.show(charts.lines({"Equivalent amount": path}, f"Cost of what Rs. {amount:,.0f} bought in {y0}", "Rs.",
                                 colors=[theme.SERIES[3]]), item="cpi_index")
    ui.source_note(cpi_df)


def _pass_through(infl, infl_df) -> None:
    st.markdown("When the rupee **depreciates**, imported fuel, medicine and food cost more. This checks how "
                "strongly, and after how long, depreciation shows up in inflation.")
    fx, fx_df = repo.wb_series("fx_official")
    if fx is None:
        ui.empty_state("Exchange-rate history")
        return
    depreciation = pct_change(fx)
    res = lag_correlation(depreciation, infl, max_lag=3)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=depreciation.index, y=depreciation.values, name="Rupee depreciation against the US$",
                         marker=dict(color=theme.SERIES[2], line=dict(color="white", width=1))))
    fig.add_trace(go.Scatter(x=infl.index, y=infl.values, name="Inflation", mode="lines",
                             line=dict(color=theme.SERIES[1], width=2)))
    charts.show(charts.finish(fig, "Depreciation and inflation", "% per year", 380), item="fx_official")
    ui.source_note(fx_df, infl_df)
    if not res.table.empty:
        c1, c2 = st.columns([1, 2], gap="medium")
        c1.dataframe(res.table.rename(columns={"lag": "Lag (years)", "correlation": "Correlation", "n": "Years"}),
                     hide_index=True, column_config={"Correlation": st.column_config.NumberColumn(format="%.2f")})
        strength = abs(res.best_corr)
        word = "strong" if strength > 0.6 else "moderate" if strength > 0.3 else "weak"
        when = "in the same year" if res.best_lag == 0 else f"{res.best_lag} year(s) later"
        with c2:
            ui.insight(f"The link is **{word}** (correlation {res.best_corr:.2f}) and strongest {when}. A positive value "
                       "means depreciation is followed by higher inflation: the exchange-rate pass-through, "
                       "clearly visible in 2022.")


def _phillips(infl, infl_df) -> None:
    st.markdown("The **Phillips curve** suggests a trade-off: lower unemployment comes with higher inflation. "
                "Does it hold in Sri Lanka?")
    un, un_df = repo.wb_series("unemployment")
    if un is None:
        ui.empty_state("Unemployment data")
        return
    res = ols(un, infl)
    if res is None:
        st.info("There aren't enough overlapping years to estimate the relationship.")
        return
    d = res.data
    fig = go.Figure(go.Scatter(
        x=d["x"], y=d["y"], mode="markers+text", text=[str(y) for y in d.index], textposition="top center",
        textfont=dict(size=9, color=theme.MUTED), name="Year",
        marker=dict(size=10, color=theme.SERIES[0], line=dict(color="white", width=2)),
        hovertemplate="Unemployment %{x:.1f}%<br>Inflation %{y:.1f}%<extra></extra>"))
    xs = [d["x"].min(), d["x"].max()]
    fig.add_trace(go.Scatter(x=xs, y=[res.intercept + res.slope * x for x in xs], mode="lines", name="Fitted line",
                             line=dict(color=theme.SERIES[1], width=2, dash="dash")))
    fig.update_layout(hovermode="closest", xaxis_title="Unemployment (%)")
    charts.show(charts.finish(fig, "Inflation against unemployment", "Inflation (%)", 440), item="unemployment")
    st.caption("Regression: " + res.summary())
    if res.slope < 0 and res.significant:
        ui.insight("The slope is negative and significant: evidence of a Phillips-curve trade-off.")
    else:
        ui.insight("There is no clear, significant trade-off. Sri Lanka's inflation has been driven more by supply "
                   "shocks, money creation and the exchange rate than by labour-market slack.")
    ui.source_note(un_df, infl_df)


def render() -> None:
    ui.page_header("Inflation and prices", "How fast prices rise, what that does to your money, and what drives it.")
    infl, infl_df = repo.wb_series("inflation")
    if infl is None:
        ui.empty_state("Inflation data")
        return
    tabs = st.tabs(["History", "Real interest rates", "Purchasing power", "Exchange-rate pass-through", "Phillips curve"])
    with tabs[0]:
        _history(infl, infl_df)
    with tabs[1]:
        _real_rates(infl, infl_df)
    with tabs[2]:
        _purchasing_power()
    with tabs[3]:
        _pass_through(infl, infl_df)
    with tabs[4]:
        _phillips(infl, infl_df)
