"""Exchange rate: live basket, converter, USD/LKR history, volatility and a short-term forecast."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from lankapulse.analysis.timeseries import arima_forecast, rolling_volatility
from lankapulse.services import repository as repo
from lankapulse.ui import charts, components as ui, live, theme

CURRENCY_NAMES = {"USD": "US dollar", "EUR": "Euro", "GBP": "British pound", "INR": "Indian rupee",
                  "JPY": "Japanese yen", "CNY": "Chinese yuan", "AUD": "Australian dollar",
                  "AED": "UAE dirham", "SAR": "Saudi riyal", "SGD": "Singapore dollar"}


def _live_rates() -> None:
    live.badge()
    spot = repo.fx_spot()
    if spot is None or spot.empty:
        ui.empty_state("Today's exchange rates")
        return
    ui.card_grid([ui.Card(CURRENCY_NAMES.get(r.currency, r.currency), f"Rs. {r.lkr_per_unit:,.2f}",
                          period=f"1 {r.currency}", item=f"fx:{r.currency}") for r in spot.itertuples()])
    ui.source_note(spot)
    intraday = repo.fx_intraday("USD")
    if intraday is not None and len(intraday) > 5:
        charts.show(charts.lines({"USD/LKR": intraday.set_index("date")["rate"]},
                                 "US dollar, last 5 trading days, every 5 minutes", "LKR",
                                 colors=[theme.SERIES[2]], height=320), key="fx_page_intraday", item="fx:USD")
        ui.source_note(intraday)


def _spot() -> None:
    live.live(_live_rates)
    spot = repo.fx_spot()
    if spot is None or spot.empty:
        return

    ui.section("Currency converter")
    c1, c2, c3 = st.columns([2, 2, 3], gap="medium")
    amount = c1.number_input("Amount", 0.0, 1e12, 100.0, key="conv_amount")
    currency = c2.selectbox("Currency", spot["currency"].tolist(),
                            format_func=lambda c: f"{c}, {CURRENCY_NAMES.get(c, c)}", key="conv_currency")
    rate = float(spot.loc[spot.currency == currency, "lkr_per_unit"].iloc[0])
    c3.metric("In rupees", f"Rs. {amount * rate:,.2f}", help=f"Rs. 1,000 = {1000 / rate:,.2f} {currency}")


def _history() -> None:
    period = st.segmented_control("Period", ["6mo", "1y", "2y", "5y", "10y", "max"], default="5y",
                                  key="fx_period") or "5y"
    data = repo.fx_history(period)
    if data is None or data.empty:
        ui.empty_state("USD/LKR history")
        return
    s = data.set_index("date")["usd_lkr"]
    change = (s.iloc[-1] / s.iloc[0] - 1) * 100
    ui.card_grid([
        ui.Card("Latest close", f"Rs. {s.iloc[-1]:,.2f}", f"{s.index[-1]:%d %b %Y}",
                f"{s.iloc[-1] - s.iloc[-2]:+.2f}", "bad" if s.iloc[-1] > s.iloc[-2] else "good", item="fx:USD"),
        ui.Card(f"Change over {period}", f"{change:+.1f}%", "positive = weaker rupee", tone="neutral"),
        ui.Card("Highest", f"Rs. {s.max():,.2f}", f"{s.idxmax():%d %b %Y}"),
        ui.Card("Lowest", f"Rs. {s.min():,.2f}", f"{s.idxmin():%d %b %Y}"),
    ])

    fig = charts.lines({"USD/LKR": s}, "US dollar in rupees, daily close", "LKR", colors=[theme.SERIES[2]], height=420)
    if len(s) > 60:
        fig.add_trace(go.Scatter(x=s.index, y=s.rolling(50).mean(), name="50-day average", mode="lines",
                                 line=dict(color=theme.SERIES[0], width=1.5, dash="dot")))
        fig.update_layout(showlegend=True)
    charts.show(fig, item="fx:USD")
    ui.source_note(data)

    tabs = st.tabs(["Monthly change", "Volatility", "90-day outlook"])
    with tabs[0]:
        monthly = (s.resample("ME").last().pct_change().dropna() * 100).tail(24)
        colors = [theme.SERIES[7] if v > 0 else theme.SERIES[5] for v in monthly.values]
        charts.show(charts.bars(monthly.index.strftime("%b %Y"), monthly.values,
                                    "Monthly change in USD/LKR (red: rupee weakened, green: strengthened)", "%",
                                    colors=colors), item="fx:USD")
    with tabs[1]:
        vol = rolling_volatility(s, 30).dropna()
        if vol.empty:
            st.info("Choose a longer period to see volatility.")
        else:
            charts.show(charts.lines({"30-day volatility": vol}, "Annualised 30-day volatility", "%",
                                         colors=[theme.SERIES[6]]), item="fx:USD")
            ui.insight(f"Volatility is {vol.iloc[-1]:.1f}% now against {vol.mean():.1f}% on average in this period. "
                       "High volatility makes import costs and business planning uncertain.")
    with tabs[2]:
        st.markdown("An **ARIMA** model fitted to the daily log exchange rate. It extends past patterns only and "
                    "cannot foresee policy changes or shocks.")
        if st.button("Run the forecast", key="fx_forecast", icon=":material/insights:"):
            with st.spinner("Fitting models"):
                base = repo.fx_history("2y")
                y = (base if base is not None else data).set_index("date")["usd_lkr"]
                fc = arima_forecast(y, 90, log=True)
            future = pd.bdate_range(y.index[-1] + pd.Timedelta(days=1), periods=90)
            recent = y[y.index >= y.index[-1] - pd.Timedelta(days=365)]
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=recent.index, y=recent.values, name="Actual",
                                     line=dict(color=theme.SERIES[2], width=2)))
            fig.add_trace(go.Scatter(x=list(future) + list(future[::-1]), y=list(fc.upper) + list(fc.lower[::-1]),
                                     fill="toself", fillcolor="rgba(37,125,224,0.15)", line=dict(width=0),
                                     name="80% range", hoverinfo="skip"))
            fig.add_trace(go.Scatter(x=future, y=fc.mean, name="Forecast",
                                     line=dict(color=theme.SERIES[0], width=2, dash="dash")))
            charts.show(charts.finish(fig, "USD/LKR, next 90 business days", "LKR", 420), item="fx:USD")
            st.caption(f"Model ARIMA{fc.order}, AIC {fc.aic:.1f}")
            ui.insight(f"Central estimate in 90 days: **Rs. {fc.mean.iloc[-1]:,.2f}**, with an 80% range of "
                       f"Rs. {fc.lower.iloc[-1]:,.2f} to Rs. {fc.upper.iloc[-1]:,.2f}.")
    ui.download_csv(data, f"usd_lkr_{period}")


def render() -> None:
    ui.page_header("Exchange rate", "The rupee against major currencies: today's rates, history, volatility and "
                   "outlook. Select a currency for its full history.")
    _spot()
    ui.section("US dollar history")
    _history()
