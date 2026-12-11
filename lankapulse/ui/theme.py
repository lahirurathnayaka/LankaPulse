"""Design tokens and the global stylesheet.

Visual direction: a quiet, paper-like analyst workspace with a dark ink sidebar.
The one bold element is the "market tape" on the Overview page. Chart series use
a colour-blind-checked categorical palette that is kept separate from UI accents.
"""
from __future__ import annotations

import streamlit as st

# ------------------------------------------------------------------ colours
INK = "#15243B"          # sidebar, headings
INK_SOFT = "#2A3B57"
PAPER = "#F6F7F9"        # app background
SURFACE = "#FFFFFF"      # cards
LINE = "#E2E6EC"         # borders, grid
TEXT = "#1B2433"
MUTED = "#5B6575"
TEA = "#1E6B57"          # primary accent (links, active states)
TEA_TINT = "#E7F2EE"
SAFFRON = "#F5C04E"      # highlight on dark surfaces only (logo yellow)
MINT = "#48D6B2"         # logo green, used on dark surfaces only

GOOD = "#1D7A3A"
BAD = "#B93A32"
NEUTRAL = "#8A93A1"

# Categorical chart palette (validated order; never cycle - fold extras into "Other")
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]

FONT_BODY = "IBM Plex Sans"
FONT_NUMBERS = "IBM Plex Sans Condensed"

_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Condensed:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');

:root {{
  --ink: {INK}; --paper: {PAPER}; --surface: {SURFACE}; --line: {LINE};
  --text: {TEXT}; --muted: {MUTED}; --tea: {TEA}; --tea-tint: {TEA_TINT};
  --saffron: {SAFFRON}; --good: {GOOD}; --bad: {BAD};
  --num: '{FONT_NUMBERS}', '{FONT_BODY}', sans-serif;
}}

.block-container {{ padding-top: 2.2rem; padding-bottom: 4rem; max-width: 1280px; }}
h1, h2, h3 {{ color: var(--ink); letter-spacing: -0.01em; }}

/* ---------- page header ---------- */
.lp-header {{ margin: 0 0 1.6rem 0; }}
.lp-header h1 {{ font-size: 2.1rem; font-weight: 600; line-height: 1.15; margin: 0 0 .35rem 0; padding: 0; }}
.lp-header p {{ color: var(--muted); font-size: 1.02rem; max-width: 68ch; margin: 0; }}

/* ---------- section heading ---------- */
.lp-section {{ border-top: 1px solid var(--line); margin: 2.2rem 0 .9rem 0; padding-top: 1.1rem; }}
.lp-section h3 {{ font-size: 1.15rem; font-weight: 600; margin: 0; padding: 0; }}
.lp-section p {{ color: var(--muted); margin: .25rem 0 0 0; max-width: 72ch; font-size: .95rem; }}

/* ---------- market tape (Overview hero) ---------- */
.lp-tape {{ background: var(--ink); color: #E9EDF3; border-radius: 10px; padding: 18px 22px;
           display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 18px 28px;
           margin-bottom: 1.4rem; }}
.lp-tape .item {{ border-left: 2px solid {INK_SOFT}; padding: 2px 0 2px 12px; display: block; border-radius: 0 6px 6px 0; }}
.lp-tape .label {{ font-size: .8rem; color: #AEB8C7; }}
.lp-tape .value {{ font-family: var(--num); font-size: 1.75rem; font-weight: 500; line-height: 1.2;
                  font-variant-numeric: tabular-nums; color: #FFFFFF; }}
.lp-tape .delta {{ font-family: var(--num); font-size: .85rem; color: var(--saffron); }}
.lp-tape .label {{ color: #AEB8C7; }}
.lp-tape .when {{ font-size: .75rem; color: #8D99AB; }}

/* ---------- clickable cards and tape items ---------- */
a.lp-link {{ text-decoration: none !important; color: inherit !important; cursor: pointer; }}
a.lp-card.lp-link:hover {{ border-color: var(--tea); box-shadow: 0 0 0 1px var(--tea); }}
a.lp-link:focus-visible {{ outline: 3px solid {MINT}; outline-offset: 2px; }}
.lp-go {{ float: right; font-size: .72rem; color: var(--tea); opacity: 0; }}
a.lp-card:hover .lp-go, a.lp-card:focus-visible .lp-go {{ opacity: 1; }}
.lp-tape a.item:hover {{ border-left-color: {MINT}; background: rgba(255,255,255,.04); }}

/* ---------- live indicator ---------- */
.lp-live {{ font-size: .8rem; color: var(--muted); margin: -.6rem 0 .7rem 0; display: flex; align-items: center; gap: 7px; }}
.lp-live .dot {{ width: 8px; height: 8px; border-radius: 50%; background: #1FA36F; display: inline-block; }}
.lp-live.off .dot {{ background: #B4BBC6; }}

/* ---------- KPI cards ---------- */
.lp-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px;
           margin-bottom: .6rem; }}
.lp-card {{ background: var(--surface); border: 1px solid var(--line); border-radius: 10px;
           padding: 14px 16px 12px 16px; display: flex; flex-direction: column; gap: 2px; }}
.lp-card .label {{ font-size: .86rem; color: var(--muted); }}
.lp-card .row {{ display: flex; align-items: flex-end; justify-content: space-between; gap: 10px;
                margin-top: 2px; }}
.lp-card .value {{ font-family: var(--num); font-size: 1.8rem; font-weight: 500; color: var(--text);
                  font-variant-numeric: tabular-nums; line-height: 1.15; white-space: nowrap; }}
.lp-card svg {{ flex: none; }}
.lp-card .meta {{ font-size: .8rem; color: var(--muted); display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }}
.lp-pill {{ font-family: var(--num); font-size: .8rem; padding: 1px 7px; border-radius: 999px; }}
.lp-pill.good {{ background: #E3F2E8; color: var(--good); }}
.lp-pill.bad {{ background: #F8E5E3; color: var(--bad); }}
.lp-pill.neutral {{ background: #EDEFF3; color: var(--muted); }}

/* ---------- compact stats under a chart ---------- */
.lp-stats {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); margin: .2rem 0 1.6rem 0;
            border: 1px solid var(--line); border-radius: 10px; background: var(--surface); overflow: hidden; }}
.lp-stats > div {{ padding: 9px 14px; }}
.lp-stats > div:nth-child(even) {{ border-left: 1px solid var(--line); }}
.lp-stats > div:nth-child(n+3) {{ border-top: 1px solid var(--line); }}
.lp-stats .k {{ font-size: .78rem; color: var(--muted); }}
.lp-stats .v {{ font-family: var(--num); font-size: 1.1rem; color: var(--text); font-variant-numeric: tabular-nums; }}
.lp-stats .s {{ font-size: .78rem; color: var(--muted); }}
.lp-stats.wide {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }}
.lp-stats.wide > div {{ border-top: none !important; border-left: 1px solid var(--line); }}
.lp-stats.wide > div:first-child {{ border-left: none; }}
@media (max-width: 760px) {{ .lp-stats.wide {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}

/* ---------- insight & notes ---------- */
.lp-insight {{ background: var(--tea-tint); border-left: 3px solid var(--tea); border-radius: 0 8px 8px 0;
              padding: 11px 15px; margin: .5rem 0 1.1rem 0; color: var(--text); max-width: 90ch; }}
.lp-source {{ font-size: .78rem; color: var(--muted); margin: -.4rem 0 1rem 0; }}
.lp-source .stale {{ color: #A0611B; }}

/* ---------- timeline (History page) ---------- */
.lp-timeline {{ border-left: 2px solid var(--line); margin: .4rem 0 1rem .4rem; padding-left: 18px; }}
.lp-timeline .ev {{ position: relative; margin-bottom: 12px; }}
.lp-timeline .ev::before {{ content: ""; position: absolute; left: -24px; top: 6px; width: 10px; height: 10px;
                           border-radius: 50%; background: var(--surface); border: 2px solid var(--tea); }}
.lp-timeline .yr {{ font-family: var(--num); font-weight: 600; color: var(--ink); margin-right: 8px; }}
.lp-timeline .tx {{ color: var(--muted); }}

/* ---------- Streamlit widgets ---------- */
div[data-testid="stMetric"] {{ background: var(--surface); border: 1px solid var(--line); border-radius: 10px;
                              padding: 12px 14px; }}
div[data-testid="stMetricValue"] {{ font-family: var(--num); font-variant-numeric: tabular-nums; }}
div[data-testid="stTabs"] button p {{ font-size: .95rem; }}
div[data-testid="stPlotlyChart"] {{ background: var(--surface); border: 1px solid var(--line);
                                   border-radius: 10px; overflow: hidden; }}

section[data-testid="stSidebar"] .lp-brand {{ font-size: 1.25rem; font-weight: 700; color: #FFFFFF; margin: 0; }}
section[data-testid="stSidebar"] .lp-brand-sub {{ font-size: .85rem; color: #AEB8C7; margin: 0 0 .6rem 0; }}

@media (prefers-reduced-motion: reduce) {{ * {{ transition: none !important; animation: none !important; }} }}
</style>
"""


def apply() -> None:
    """Inject the stylesheet. Call once per run, before rendering a page."""
    st.markdown(_CSS, unsafe_allow_html=True)
