"""Forecasting: an ARIMA model compared with the IMF's official projections."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from lankapulse.analysis.timeseries import arima_forecast
from lankapulse.services import repository as repo
from lankapulse.ui import charts, components as ui, theme

CHOICES = {
    "gdp_growth": "Real GDP growth (%)",
    "inflation": "Inflation (%)",
    "unemployment": "Unemployment (%)",
    "current_account": "Current account (% of GDP)",
}
ANNUAL_ORDERS = [(1, 0, 0), (2, 0, 0), (1, 0, 1), (0, 1, 1), (1, 1, 0)]


def render() -> None:
    ui.page_header("Forecasting", "Build a statistical forecast and compare it with the IMF's official projections.")
    st.markdown("An **ARIMA** model learns from the series' own past. The app fits several specifications and keeps "
                "the one with the lowest **AIC**, the best fit after a penalty for complexity.")

    c1, c2, c3 = st.columns(3, gap="medium")
    key = c1.selectbox("Indicator", list(CHOICES), format_func=CHOICES.get)
    horizon = c2.slider("Years ahead", 1, 6, 4)
    start = c3.slider("Train on data from", 1980, 2015, 1990)

    history, wb_df = repo.wb_series(key)
    if history is None:
        ui.empty_state(CHOICES[key])
        return
    history = history[history.index >= start]
    if len(history) < 12:
        st.warning("At least 12 years of data are needed. Choose an earlier start year.")
        return

    fc = arima_forecast(history, horizon, orders=ANNUAL_ORDERS)
    years = list(range(history.index[-1] + 1, history.index[-1] + 1 + horizon))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=history.index, y=history.values, name="Actual (World Bank)",
                             line=dict(color=theme.SERIES[0], width=2)))
    fig.add_trace(go.Scatter(x=years + years[::-1], y=list(fc.upper) + list(fc.lower[::-1]), fill="toself",
                             fillcolor="rgba(37,125,224,0.15)", line=dict(width=0), name="80% range", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[history.index[-1]] + years, y=[history.iloc[-1]] + list(fc.mean),
                             name="ARIMA forecast", line=dict(color=theme.SERIES[0], width=2, dash="dash")))

    comparison = pd.DataFrame({"Year": years, "ARIMA": fc.mean.round(2).values})
    imf, imf_df = repo.imf_series(key)
    if imf is not None:
        projected = imf[imf.index > history.index[-1]]
        if not projected.empty:
            fig.add_trace(go.Scatter(x=projected.index, y=projected.values, name="IMF projection",
                                     mode="lines+markers", line=dict(color=theme.SERIES[1], width=2),
                                     marker=dict(size=8, line=dict(color="white", width=2))))
            comparison["IMF"] = comparison["Year"].map(projected.round(2))
    charts.show(charts.finish(fig, f"{CHOICES[key]}: history and forecast", height=440), item=key)
    ui.source_note(wb_df, imf_df)

    c1, c2 = st.columns(2, gap="medium")
    c1.dataframe(comparison, hide_index=True, width="stretch")
    with c2:
        st.caption(f"Model ARIMA{fc.order}, AIC {fc.aic:.1f}, trained on {len(history)} years.")
        if "IMF" in comparison and comparison["IMF"].notna().any():
            gap = (comparison["ARIMA"] - comparison["IMF"]).abs().mean()
            ui.insight(f"The two forecasts differ by {gap:.1f} percentage points on average. The IMF adds economists' "
                       "judgement, policy plans and global conditions, while ARIMA only extends history, so a large "
                       "gap usually signals a structural change such as the post-2022 reforms.")
