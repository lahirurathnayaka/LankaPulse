"""LankaPulse - Sri Lanka Economic Monitor.

Start the app with:

    streamlit run app.py
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import streamlit as st

from lankapulse.services import repository as repo
from lankapulse.settings import APP_NAME, APP_TAGLINE, REFRESH_CHOICES
from lankapulse.storage import database as db
from lankapulse.ui import live, navigation, theme
from lankapulse.views import (
    analyst, compare, data_manager, debt, detail, exchange, forecast, growth, history, inflation, monetary, overview,
)

ASSETS = Path(__file__).resolve().parent / "assets"

st.set_page_config(page_title=f"{APP_NAME}, {APP_TAGLINE}", page_icon=str(ASSETS / "favicon.png"), layout="wide")
db.init_db()
theme.apply()
st.logo(str(ASSETS / "logo.png"), icon_image=str(ASSETS / "icon.png"), size="large")

OVERVIEW = st.Page(overview.render, title="Overview", icon=":material/space_dashboard:", url_path="overview",
                   default=True)
HISTORY = st.Page(history.render, title="History explorer", icon=":material/history:", url_path="history")
DETAIL = st.Page(detail.render, title="Indicator history", icon=":material/timeline:",
                 url_path=navigation.DETAIL_PATH, visibility="hidden")
for name, page in {"overview": OVERVIEW, "history": HISTORY, "detail": DETAIL}.items():
    navigation.register(name, page)

PAGES = {
    "Dashboard": [OVERVIEW, HISTORY, DETAIL],
    "Analysis": [
        st.Page(inflation.render, title="Inflation and prices", icon=":material/shopping_cart:", url_path="inflation"),
        st.Page(exchange.render, title="Exchange rate", icon=":material/currency_exchange:", url_path="exchange"),
        st.Page(growth.render, title="Growth and trade", icon=":material/factory:", url_path="growth"),
        st.Page(monetary.render, title="Monetary policy", icon=":material/account_balance:", url_path="monetary"),
        st.Page(debt.render, title="Debt and budget", icon=":material/request_quote:", url_path="debt"),
        st.Page(forecast.render, title="Forecasting", icon=":material/query_stats:", url_path="forecast"),
        st.Page(compare.render, title="Regional comparison", icon=":material/public:", url_path="compare"),
    ],
    "Tools": [
        st.Page(analyst.render, title="AI analyst and report", icon=":material/auto_awesome:", url_path="analyst"),
        st.Page(data_manager.render, title="Data and alerts", icon=":material/tune:", url_path="data"),
    ],
}


def sidebar() -> None:
    with st.sidebar:
        st.caption(APP_TAGLINE)
        choice = st.segmented_control("Auto refresh", list(REFRESH_CHOICES), default=live.interval_label(),
                                      key="auto_refresh", help="How often live figures (exchange rates, policy "
                                      "rate, monthly tables) update on screen. Sources publish at their own pace.")
        if choice and choice != live.interval_label():
            live.set_interval(choice)
            st.rerun()
        if st.button("Download everything now", icon=":material/refresh:", width="stretch",
                     help="Ignore saved copies and download the newest figures from every source"):
            repo.force_refresh()
            st.rerun()
        stats = db.cache_stats()
        if stats["last"]:
            st.caption(f"Last download {datetime.fromtimestamp(stats['last']):%d %b %Y, %H:%M}")
        problems = repo.errors()
        if problems:
            with st.expander(f"{len(problems)} source(s) unreachable", icon=":material/warning:"):
                for name, message in problems.items():
                    st.caption(f"**{name}**: {message[:160]}")


navigation_ = st.navigation(PAGES)
sidebar()
navigation_.run()
