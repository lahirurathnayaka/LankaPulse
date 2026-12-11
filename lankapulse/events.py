"""Milestones in Sri Lanka's economic history, used to annotate charts and timelines."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    year: int
    short: str
    description: str
    major: bool = False     # major events are marked on charts; all appear on the timeline


EVENTS: list[Event] = [
    Event(1977, "Liberalisation", "Open-economy reforms replace the closed, import-substitution regime.", major=True),
    Event(1983, "Civil war begins", "Start of the 26-year conflict; tourism and investment fall.", major=True),
    Event(2001, "First recession", "Airport attack, drought and power crisis push growth below zero."),
    Event(2004, "Tsunami", "Indian Ocean tsunami damages the coastal economy."),
    Event(2009, "War ends", "End of the civil war starts a post-war construction and tourism boom.", major=True),
    Event(2019, "Easter attacks", "Terror attacks hit tourism; large tax cuts follow late in the year."),
    Event(2020, "COVID-19", "Pandemic lockdowns; tourism collapses and the economy contracts.", major=True),
    Event(2022, "Default & crisis", "Foreign-debt default, fuel and food shortages, inflation above 60% at its peak.", major=True),
    Event(2023, "IMF programme", "IMF Extended Fund Facility approved; reforms and disinflation.", major=True),
    Event(2024, "Debt restructuring", "External debt restructuring advances; OPR becomes the policy rate."),
    Event(2025, "Cyclone Ditwah", "Severe cyclone late in the year disrupts activity."),
]


def in_range(start: int, end: int, major_only: bool = False) -> list[Event]:
    return [e for e in EVENTS if start <= e.year <= end and (e.major or not major_only)]
