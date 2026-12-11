"""Plotly chart builders with one consistent house style.

Rules: one y-axis per chart, thin 2px lines, recessive grid, projections dashed,
text always in text colours (never in series colours).
"""
from __future__ import annotations

import hashlib
from typing import Iterable, Optional

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

from lankapulse.events import in_range
from lankapulse.ui import theme

pio.templates["lankapulse"] = go.layout.Template(
    layout=dict(
        font=dict(family=f"{theme.FONT_BODY}, Segoe UI, sans-serif", color=theme.MUTED, size=12),
        title=dict(font=dict(size=15, color=theme.INK, weight=600), x=0.02, xanchor="left", y=0.97, yanchor="top"),
        paper_bgcolor=theme.SURFACE, plot_bgcolor=theme.SURFACE,
        colorway=theme.SERIES,
        xaxis=dict(showgrid=False, linecolor="#C9CFD8", ticks="outside", tickcolor="#C9CFD8"),
        yaxis=dict(gridcolor="#EEF0F3", zerolinecolor="#BFC6D0", zerolinewidth=1),
        hoverlabel=dict(bgcolor=theme.SURFACE, bordercolor=theme.LINE, font=dict(color=theme.TEXT)),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0.01,
                    font=dict(color=theme.MUTED)),
        margin=dict(l=16, r=16, t=56, b=12),
        hovermode="x unified",
    )
)
pio.templates.default = "plotly_white+lankapulse"


def finish(fig: go.Figure, title: str = "", y_title: str = "", height: int = 360,
           legend: Optional[bool] = None) -> go.Figure:
    fig.update_layout(title=dict(text=title), height=height, yaxis_title=y_title,
                      margin=dict(t=72 if (legend or legend is None and len(fig.data) > 1) else 48))
    if legend is not None:
        fig.update_layout(showlegend=legend)
    return fig


def add_events(fig: go.Figure, start: float, end: float) -> None:
    """Dotted lines for historical events; labels placed in rows so they never overlap."""
    min_gap = max(2.5, (end - start) * 0.28)   # roughly the width of one label, in years
    row_last: list[float] = []
    for ev in in_range(int(start), int(end), major_only=True):
        row = next((i for i, last in enumerate(row_last) if ev.year - last >= min_gap), len(row_last))
        if row == len(row_last):
            row_last.append(ev.year)
        row_last[row] = ev.year
        fig.add_vline(x=ev.year, line=dict(color="#C4CAD3", width=1, dash="dot"))
        fig.add_annotation(x=ev.year, y=1 - 0.07 * row, yref="paper", text=ev.short, showarrow=False,
                           xanchor="right", yanchor="top", font=dict(size=10, color=theme.MUTED),
                           bgcolor="rgba(255,255,255,0.85)", hovertext=ev.description)


def lines(series: dict[str, pd.Series], title: str = "", y_title: str = "", *,
          events: bool = False, projections_from: Optional[int] = None,
          reference: Optional[float] = None, reference_label: str = "",
          colors: Optional[Iterable[str]] = None, height: int = 360, markers: bool = False) -> go.Figure:
    """Line chart of one or more series sharing a single y-axis."""
    fig = go.Figure()
    palette = list(colors or theme.SERIES)
    x_min, x_max = None, None
    for i, (name, s) in enumerate(series.items()):
        s = s.dropna()
        if s.empty:
            continue
        color = palette[i % len(palette)]
        x_min = s.index.min() if x_min is None else min(x_min, s.index.min())
        x_max = s.index.max() if x_max is None else max(x_max, s.index.max())
        mode = "lines+markers" if markers else "lines"
        marker = dict(size=7, line=dict(color="white", width=1.5))
        if projections_from is not None and (s.index >= projections_from).any():
            actual = s[s.index < projections_from]
            projected = s[s.index >= projections_from - 1] if not actual.empty else s
            fig.add_trace(go.Scatter(x=actual.index, y=actual.values, name=name, mode=mode, marker=marker,
                                     line=dict(color=color, width=2)))
            fig.add_trace(go.Scatter(x=projected.index, y=projected.values, name=f"{name}, IMF projection",
                                     mode="lines", line=dict(color=color, width=2, dash="dash")))
        else:
            fig.add_trace(go.Scatter(x=s.index, y=s.values, name=name, mode=mode, marker=marker,
                                     line=dict(color=color, width=2)))
    if reference is not None:
        fig.add_hline(y=reference, line=dict(color=theme.NEUTRAL, width=1, dash="dash"),
                      annotation_text=reference_label, annotation_position="top left",
                      annotation_font=dict(color=theme.MUTED, size=11))
    if events and x_min is not None and not isinstance(x_min, pd.Timestamp):
        add_events(fig, x_min, x_max)
    many = len(fig.data) > 1
    return finish(fig, title, y_title, height, legend=many)


def bars(x, y, title: str = "", y_title: str = "", *, colors=None, horizontal: bool = False,
         text_format: str = "", height: int = 340) -> go.Figure:
    marker = dict(color=colors or theme.SERIES[0], line=dict(color="white", width=2), cornerradius=4)
    bar = go.Bar(y=x, x=y, orientation="h", marker=marker) if horizontal else go.Bar(x=x, y=y, marker=marker)
    if text_format:
        bar.update(texttemplate=text_format, textposition="outside", textfont=dict(color=theme.TEXT),
                   cliponaxis=False)
    fig = go.Figure(bar)
    fig.update_layout(hovermode="closest", bargap=0.3)
    return finish(fig, title, y_title, height, legend=False)


def stacked_area(series: dict[str, pd.Series], title: str = "", y_title: str = "", height: int = 380) -> go.Figure:
    """Composition over time (e.g. sector shares). Series should add up to a whole."""
    fig = go.Figure()
    for i, (name, s) in enumerate(series.items()):
        s = s.dropna()
        fig.add_trace(go.Scatter(x=s.index, y=s.values, name=name, mode="lines", stackgroup="one",
                                 line=dict(color="white", width=1.5),
                                 fillcolor=theme.SERIES[i % len(theme.SERIES)]))
    return finish(fig, title, y_title, height, legend=True)


PLOTLY_CONFIG = {
    "displaylogo": False,
    "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
    "toImageButtonOptions": {"format": "png", "scale": 2},   # camera icon saves a sharp PNG
}


@st.dialog("Chart", width="large")
def _enlarged(fig: go.Figure, item: Optional[str]) -> None:
    big = go.Figure(fig)
    big.update_layout(height=620)
    st.plotly_chart(big, width="stretch", theme=None, config={**PLOTLY_CONFIG, "scrollZoom": True})
    st.caption("Drag to zoom into a period, scroll to zoom, double-click to reset. "
               "The camera icon saves the chart as a picture.")
    if item:
        from lankapulse.ui.navigation import history_link
        history_link(item)


def _key_for(fig: go.Figure, key: Optional[str]) -> str:
    if key:
        return str(key)
    title = fig.layout.title.text or ""
    names = "|".join(t.name or "" for t in fig.data)
    return hashlib.md5(f"{title}|{names}".encode()).hexdigest()[:10]


def show(fig: go.Figure, key: Optional[str] = None, item: Optional[str] = None, enlarge: bool = True) -> None:
    """Render a chart in the house style, with an Enlarge button and, when `item` is
    given, a link to that item's full history page."""
    k = _key_for(fig, key)
    st.plotly_chart(fig, width="stretch", theme=None, key=f"chart_{k}", config=PLOTLY_CONFIG)
    if not enlarge and not item:
        return
    with st.container(horizontal=True, gap="medium", vertical_alignment="center"):
        if enlarge and st.button("Enlarge", key=f"enlarge_{k}", icon=":material/open_in_full:", type="tertiary"):
            _enlarged(fig, item)
        if item:
            from lankapulse.ui.navigation import history_link
            history_link(item)
