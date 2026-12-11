"""Data and alerts: edit the CBSL tables, manage alert thresholds, review sources and the cache."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from lankapulse.sources import cbsl
from lankapulse.storage import database as db
from lankapulse.ui import components as ui
from lankapulse.views.overview import ALERT_METRICS

SOURCES = [
    ("World Bank, World Development Indicators", "https://data.worldbank.org/country/sri-lanka", "Annual, automatic"),
    ("IMF World Economic Outlook (DataMapper)", "https://www.imf.org/external/datamapper/profile/LKA",
     "Annual with projections, automatic"),
    ("Yahoo Finance, USD/LKR (LKR=X)", "https://finance.yahoo.com/quote/LKR=X", "Daily, automatic"),
    ("ExchangeRate-API, open access", "https://www.exchangerate-api.com", "Daily, automatic"),
    ("CBSL Monetary Policy Reviews", "https://www.cbsl.gov.lk/en/press/press-releases/monetary-policy-review",
     "Manual, six a year"),
    ("CBSL inflation releases (CCPI)", "https://www.cbsl.gov.lk/en/measures-of-consumer-price-inflation", "Manual, monthly"),
    ("Department of Census and Statistics", "https://www.statistics.gov.lk", "Manual (NCPI, labour force)"),
]


def _editor(path: Path, date_col: str, hint: str) -> None:
    df = pd.read_csv(path, parse_dates=[date_col])
    st.caption(hint)
    edited = st.data_editor(df, num_rows="dynamic", width="stretch", key=f"editor_{path.name}",
                            column_config={date_col: st.column_config.DateColumn(date_col, format="YYYY-MM-DD")})
    if st.button("Save table", key=f"save_{path.name}", icon=":material/save:"):
        rows = cbsl.save(edited, path, date_col)
        st.success(f"Saved {rows} rows to {path.name}.")


def render() -> None:
    ui.page_header("Data and alerts",
                   "Keep the Central Bank figures current, set alerts and see where every number comes from.")
    tabs = st.tabs(["Central Bank tables", "Alerts", "Sources and offline copy"])

    with tabs[0]:
        st.markdown("The Central Bank has no public API, so its announcements are kept in two small tables. "
                    "Add a row after each release and every page updates straight away.")
        ui.section("Policy rate decisions")
        _editor(cbsl.POLICY_RATE_FILE, "date", "One row per Monetary Policy Review: date, OPR, decision, source.")
        ui.section("Monthly indicators")
        _editor(cbsl.MONTHLY_FILE, "month", "Use the first day of the month, for example 2026-11-01. "
                "Leave unknown cells empty. The newest CCPI value appears on the Overview.")

    with tabs[1]:
        st.markdown("An alert appears at the top of the Overview when an indicator crosses your limit.")
        with st.form("new_alert", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            metric = c1.selectbox("Indicator", list(ALERT_METRICS))
            direction = c2.selectbox("Alert me when it goes", ["above", "below"])
            threshold = c3.number_input("Limit", value=300.0, step=0.5)
            if st.form_submit_button("Add alert", icon=":material/add_alert:"):
                db.add_alert(metric, direction, threshold)
                st.success("Alert added.")
        alerts = db.list_alerts()
        if not alerts:
            st.caption("No alerts yet. Add one above.")
        for a in alerts:
            c1, c2 = st.columns([6, 1])
            c1.markdown(f"**{a['metric']}** {a['direction']} **{a['threshold']:,.2f}**")
            if c2.button("Delete", key=f"delete_alert_{a['id']}"):
                db.delete_alert(a["id"])
                st.rerun()

    with tabs[2]:
        st.dataframe(pd.DataFrame(SOURCES, columns=["Source", "Link", "Updates"]), hide_index=True, width="stretch",
                     column_config={"Link": st.column_config.LinkColumn()})
        stats = db.cache_stats()
        last = f"{datetime.fromtimestamp(stats['last']):%d %b %Y, %H:%M}" if stats["last"] else "never"
        st.markdown(f"**{stats['entries']}** datasets are saved for offline use. Most recent download: {last}.")
        if st.button("Delete the offline copy", icon=":material/delete:"):
            db.cache_clear()
            st.success("Offline copy deleted. Data will download again on the next visit to each page.")
