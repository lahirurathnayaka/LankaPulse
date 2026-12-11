"""Snapshot of the newest figures and a plain-English economic brief built from them.

The brief is rule-based, so it works without any AI key.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Optional

from lankapulse.analysis.macro import real_rate
from lankapulse.analysis.series import latest
from lankapulse.services import repository as repo
from lankapulse.settings import INFLATION_TARGET

SNAPSHOT_WB = ["gdp_growth", "inflation", "unemployment", "current_account", "reserves",
               "remittances", "gdp_pc", "gdp_usd", "tourist_arrivals"]
SNAPSHOT_IMF = ["gdp_growth", "inflation", "gov_debt"]


@dataclass
class Reading:
    value: Optional[float] = None
    period: str = ""
    change: Optional[float] = None
    note: str = ""
    history: list[float] = field(default_factory=list)   # recent values for sparklines

    @property
    def ok(self) -> bool:
        return self.value is not None


def _wb_reading(key: str, spark_years: int = 12) -> Reading:
    s, _ = repo.wb_series(key)
    if s is None:
        return Reading()
    year, value, change = latest(s)
    return Reading(value, str(year), change, history=s.dropna().tail(spark_years).tolist())


def _imf_value(key: str, year: int) -> Optional[float]:
    s, _ = repo.imf_series(key)
    return float(s.loc[year]) if s is not None and year in s.index else None


def snapshot() -> dict[str, Any]:
    repo.prefetch(SNAPSHOT_WB, SNAPSHOT_IMF)
    snap: dict[str, Any] = {k: _wb_reading(k) for k in SNAPSHOT_WB}
    this_year = date.today().year
    snap["imf_growth_now"] = _imf_value("gdp_growth", this_year)
    snap["imf_growth_next"] = _imf_value("gdp_growth", this_year + 1)
    snap["imf_debt_now"] = _imf_value("gov_debt", this_year)

    fx = repo.fx_history("1y")
    intraday = repo.fx_intraday("USD")
    if fx is not None and len(fx) > 1:
        s = fx.set_index("date")["usd_lkr"]
        value, when, change = float(s.iloc[-1]), f"{s.index[-1]:%d %b %Y}", float(s.iloc[-1] - s.iloc[-2])
        if intraday is not None and not intraday.empty:      # prefer the newest 5-minute price
            last = intraday.iloc[-1]
            earlier = intraday[intraday["date"].dt.date < last["date"].date()]
            value, when = float(last.rate), f"{last['date']:%d %b, %H:%M}"
            change = float(last.rate - earlier.iloc[-1].rate) if not earlier.empty else change
        snap["fx"] = Reading(value, when, change,
                             note=f"{(value / s.iloc[0] - 1) * 100:+.1f}% over 12 months",
                             history=s.resample("W").last().dropna().tolist())
    else:
        spot = repo.fx_spot()
        usd = spot.loc[spot.currency == "USD", "lkr_per_unit"] if spot is not None else []
        snap["fx"] = Reading(float(usd.iloc[0]), "today") if len(usd) else Reading()

    pr = repo.policy_rates()
    if pr is not None and not pr.empty:
        last = pr.iloc[-1]
        snap["opr"] = Reading(float(last.opr), f"{last.date:%d %b %Y}",
                              float(last.opr - pr.iloc[-2].opr) if len(pr) > 1 else None,
                              note=str(last.decision), history=pr["opr"].tolist())
    else:
        snap["opr"] = Reading()

    monthly = repo.monthly()
    snap["ccpi"] = Reading()
    if monthly is not None:
        infl = monthly.dropna(subset=["ccpi_inflation_yoy"])
        if not infl.empty:
            snap["ccpi"] = Reading(float(infl.iloc[-1].ccpi_inflation_yoy), f"{infl.iloc[-1].month:%b %Y}",
                                   history=infl["ccpi_inflation_yoy"].tolist())
    return snap


def current_inflation(snap: dict[str, Any]) -> tuple[Optional[float], str]:
    """Newest available inflation figure and a label saying what it is."""
    if snap["ccpi"].ok:
        return snap["ccpi"].value, f"CCPI, {snap['ccpi'].period}"
    if snap["inflation"].ok:
        return snap["inflation"].value, f"annual average, {snap['inflation'].period}"
    return None, ""


def build_brief(snap: dict[str, Any]) -> str:
    """Markdown brief interpreting the snapshot."""
    out = [f"### Sri Lanka economic brief, {date.today():%d %B %Y}", ""]

    g = snap["gdp_growth"]
    if g.ok:
        mood = ("strong expansion" if g.value >= 4 else "moderate expansion" if g.value >= 1.5
                else "weak growth" if g.value >= 0 else "contraction")
        line = f"**Growth.** Real GDP grew {g.value:.1f}% in {g.period}, a {mood}."
        if snap.get("imf_growth_now") is not None:
            line += f" The IMF projects {snap['imf_growth_now']:.1f}% this year"
            line += (f" and {snap['imf_growth_next']:.1f}% next year." if snap.get("imf_growth_next") is not None else ".")
        out += [line, ""]

    infl, label = current_inflation(snap)
    if infl is not None:
        gap = infl - INFLATION_TARGET
        if infl < 0:
            verdict = "prices are falling (deflation), well below the 5% target"
        elif abs(gap) <= 1:
            verdict = "close to the Central Bank's 5% target"
        elif gap > 0:
            verdict = f"{gap:.1f} percentage points above the 5% target, so price pressure is a concern"
        else:
            verdict = f"{-gap:.1f} percentage points below the 5% target, leaving room for easier policy"
        line = f"**Inflation.** Inflation is {infl:.1f}% ({label}), {verdict}."
        opr = snap["opr"]
        if opr.ok:
            rr = real_rate(opr.value, infl)
            stance = ("restrictive (positive real rate)" if rr > 1 else "roughly neutral" if rr > -1
                      else "accommodative (negative real rate)")
            line += (f" With the Overnight Policy Rate at {opr.value:.2f}% (last decision on {opr.period}: "
                     f"{opr.note.lower()}), the real policy rate is about {rr:.1f}%, a {stance} stance.")
        out += [line, ""]

    fx = snap["fx"]
    if fx.ok:
        line = f"**Exchange rate.** One US dollar costs Rs. {fx.value:.2f} ({fx.period})."
        if fx.note:
            line += f" The rate has moved {fx.note}; a rise means a weaker rupee."
        out += [line, ""]

    ext = []
    if snap["reserves"].ok:
        ext.append(f"total reserves were ${snap['reserves'].value / 1e9:.1f} bn in {snap['reserves'].period}")
    ca = snap["current_account"]
    if ca.ok:
        ext.append(f"the current account showed a {'surplus' if ca.value >= 0 else 'deficit'} of "
                   f"{abs(ca.value):.1f}% of GDP ({ca.period})")
    if snap["remittances"].ok:
        ext.append(f"workers' remittances brought in ${snap['remittances'].value / 1e9:.1f} bn "
                   f"({snap['remittances'].period})")
    if ext:
        text = "; ".join(ext)
        out += [f"**External sector.** {text[0].upper()}{text[1:]}.", ""]

    debt = snap.get("imf_debt_now")
    if debt is not None:
        tail = (" This is still high, so fiscal discipline under the IMF programme remains important."
                if debt > 90 else "")
        out += [f"**Public debt.** The IMF estimates general government debt at {debt:.0f}% of GDP this year.{tail}", ""]

    u = snap["unemployment"]
    if u.ok:
        out += [f"**Labour market.** Unemployment was {u.value:.1f}% in {u.period}.", ""]

    out.append("_Generated by LankaPulse from World Bank, IMF, CBSL and market data. Annual figures lag by "
               "up to a year; CBSL press releases carry the newest monthly data._")
    return "\n".join(out)


def snapshot_as_text(snap: dict[str, Any]) -> str:
    """Compact plain text of the snapshot, used as context for the AI analyst."""
    lines = []
    for key, value in snap.items():
        if isinstance(value, Reading) and value.ok:
            lines.append(f"{key}: {value.value:.3f} ({value.period}) {value.note}".strip())
        elif isinstance(value, float):
            lines.append(f"{key}: {value:.2f}")
    return "\n".join(lines)
