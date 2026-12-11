"""Links between pages.

Every card, market-tape figure and chart can open /indicator?id=<item id>, which
shows that item's full history. Item ids:

    gdp_growth, inflation, ...   World Bank indicators (see catalog.WORLD_BANK)
    imf:gov_debt, ...            IMF-only indicators (see catalog.IMF)
    fx:USD, fx:EUR, ...          exchange rate, LKR per unit of that currency
    opr                          CBSL Overnight Policy Rate
    ccpi                         monthly CCPI inflation (manual table)
"""
from __future__ import annotations

from urllib.parse import quote

import streamlit as st

DETAIL_PATH = "indicator"
_pages: dict[str, st.Page] = {}


def register(name: str, page: st.Page) -> None:
    """Remember a page object so other modules can link to it by name."""
    _pages[name] = page


def detail_href(item_id: str) -> str:
    """Relative URL of an item's history page, for HTML links (cards, market tape)."""
    return f"{DETAIL_PATH}?id={quote(item_id, safe=':')}"


def page(name: str, label: str, icon: str | None = None) -> None:
    if name in _pages:
        st.page_link(_pages[name], label=label, icon=icon)


def history_link(item_id: str, label: str = "Full history") -> None:
    """Link to an item's history page (switches page without reloading the app)."""
    if "detail" in _pages:
        st.page_link(_pages["detail"], label=label, icon=":material/timeline:", query_params={"id": item_id})
