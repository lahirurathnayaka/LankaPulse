"""Indicator catalogue - the single place that describes every data series.

Each indicator knows where it comes from, how to format it and whether it is a
*rate* (already a percentage: averaged and compared in percentage points) or a
*level* (an amount: compared with % change and compound annual growth).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Kind = Literal["rate", "level"]
Unit = Literal["%", "usd", "lkr", "lkr_bn", "count", "index", "rate_lkr"]


@dataclass(frozen=True)
class Indicator:
    key: str
    code: str
    label: str
    short: str
    category: str
    unit: Unit
    kind: Kind
    higher_is_better: bool | None = None   # None = neutral (e.g. exchange rate, interest rate)
    description: str = ""


CATEGORIES = [
    "Growth & output",
    "Prices & money",
    "External sector",
    "Labour & people",
    "Structure of the economy",
    "Debt",
]

# ------------------------------------------------------------------ World Bank WDI
WORLD_BANK: dict[str, Indicator] = {i.key: i for i in [
    Indicator("gdp_growth", "NY.GDP.MKTP.KD.ZG", "Real GDP growth (%)", "GDP growth",
              "Growth & output", "%", "rate", True, "Annual change in GDP at constant prices."),
    Indicator("gdp_usd", "NY.GDP.MKTP.CD", "GDP (current US$)", "GDP (US$)",
              "Growth & output", "usd", "level", True, "Size of the economy in US dollars."),
    Indicator("gdp_lkr", "NY.GDP.MKTP.CN", "GDP (current LKR)", "GDP (LKR)",
              "Growth & output", "lkr_bn", "level", True, "Size of the economy in rupees, current prices."),
    Indicator("gdp_real", "NY.GDP.MKTP.KN", "GDP (constant LKR)", "Real GDP",
              "Growth & output", "lkr_bn", "level", True, "GDP at constant prices - used for the output gap."),
    Indicator("gdp_pc", "NY.GDP.PCAP.CD", "GDP per capita (current US$)", "GDP per capita",
              "Growth & output", "usd", "level", True, "Average output per person."),
    Indicator("investment", "NE.GDI.TOTL.ZS", "Gross capital formation (% of GDP)", "Investment",
              "Growth & output", "%", "rate", True, "Investment in buildings, machinery and inventories."),
    Indicator("savings", "NY.GNS.ICTR.ZS", "Gross savings (% of GNI)", "Savings",
              "Growth & output", "%", "rate", True),

    Indicator("inflation", "FP.CPI.TOTL.ZG", "Inflation, consumer prices (%)", "Inflation",
              "Prices & money", "%", "rate", False, "Annual % change in consumer prices."),
    Indicator("cpi_index", "FP.CPI.TOTL", "Consumer price index (2010 = 100)", "CPI",
              "Prices & money", "index", "level", None),
    Indicator("fx_official", "PA.NUS.FCRF", "Exchange rate (LKR per US$, average)", "USD/LKR",
              "Prices & money", "rate_lkr", "level", None, "A higher number means a weaker rupee."),
    Indicator("lending_rate", "FR.INR.LEND", "Lending interest rate (%)", "Lending rate",
              "Prices & money", "%", "rate", None),
    Indicator("deposit_rate", "FR.INR.DPST", "Deposit interest rate (%)", "Deposit rate",
              "Prices & money", "%", "rate", None),
    Indicator("real_rate", "FR.INR.RINR", "Real interest rate (%)", "Real interest rate",
              "Prices & money", "%", "rate", None),
    Indicator("broad_money", "FM.LBL.BMNY.ZG", "Broad money growth (%)", "Money growth",
              "Prices & money", "%", "rate", None),

    Indicator("exports_gdp", "NE.EXP.GNFS.ZS", "Exports of goods & services (% of GDP)", "Exports",
              "External sector", "%", "rate", True),
    Indicator("imports_gdp", "NE.IMP.GNFS.ZS", "Imports of goods & services (% of GDP)", "Imports",
              "External sector", "%", "rate", None),
    Indicator("current_account", "BN.CAB.XOKA.GD.ZS", "Current account balance (% of GDP)", "Current account",
              "External sector", "%", "rate", True, "Positive = surplus."),
    Indicator("remittances", "BX.TRF.PWKR.CD.DT", "Personal remittances received (US$)", "Remittances",
              "External sector", "usd", "level", True),
    Indicator("reserves", "FI.RES.TOTL.CD", "Total reserves incl. gold (US$)", "Reserves",
              "External sector", "usd", "level", True),
    Indicator("tourist_arrivals", "ST.INT.ARVL", "International tourist arrivals", "Tourist arrivals",
              "External sector", "count", "level", True),
    Indicator("fdi", "BX.KLT.DINV.WD.GD.ZS", "FDI net inflows (% of GDP)", "FDI",
              "External sector", "%", "rate", True),

    Indicator("unemployment", "SL.UEM.TOTL.ZS", "Unemployment (% of labour force)", "Unemployment",
              "Labour & people", "%", "rate", False),
    Indicator("labour_participation", "SL.TLF.CACT.ZS", "Labour force participation (% of 15+)", "Participation",
              "Labour & people", "%", "rate", True),
    Indicator("population", "SP.POP.TOTL", "Population", "Population",
              "Labour & people", "count", "level", None),

    Indicator("agriculture", "NV.AGR.TOTL.ZS", "Agriculture, forestry & fishing (% of GDP)", "Agriculture",
              "Structure of the economy", "%", "rate", None),
    Indicator("industry", "NV.IND.TOTL.ZS", "Industry incl. construction (% of GDP)", "Industry",
              "Structure of the economy", "%", "rate", None),
    Indicator("services", "NV.SRV.TOTL.ZS", "Services (% of GDP)", "Services",
              "Structure of the economy", "%", "rate", None),

    Indicator("external_debt", "DT.DOD.DECT.CD", "External debt stocks (US$)", "External debt",
              "Debt", "usd", "level", False),
    Indicator("debt_service", "DT.TDS.DECT.EX.ZS", "Debt service (% of exports & income)", "Debt service",
              "Debt", "%", "rate", False),
]}

# ------------------------------------------------- IMF World Economic Outlook
IMF: dict[str, Indicator] = {i.key: i for i in [
    Indicator("gdp_growth", "NGDP_RPCH", "Real GDP growth (%)", "GDP growth", "Growth & output", "%", "rate", True),
    Indicator("inflation", "PCPIPCH", "Inflation, average consumer prices (%)", "Inflation",
              "Prices & money", "%", "rate", False),
    Indicator("unemployment", "LUR", "Unemployment rate (%)", "Unemployment", "Labour & people", "%", "rate", False),
    Indicator("current_account", "BCA_NGDPD", "Current account balance (% of GDP)", "Current account",
              "External sector", "%", "rate", True),
    Indicator("gov_debt", "GGXWDG_NGDP", "General government gross debt (% of GDP)", "Government debt",
              "Debt", "%", "rate", False),
    Indicator("fiscal_balance", "GGXCNL_NGDP", "Fiscal balance (% of GDP)", "Fiscal balance",
              "Debt", "%", "rate", True, "Net lending (+) / borrowing (-)."),
    Indicator("gdp_pc", "NGDPDPC", "GDP per capita (current US$)", "GDP per capita",
              "Growth & output", "usd", "level", True),
]}


def by_category(source: dict[str, Indicator]) -> dict[str, list[Indicator]]:
    out: dict[str, list[Indicator]] = {c: [] for c in CATEGORIES}
    for ind in source.values():
        out.setdefault(ind.category, []).append(ind)
    return {c: v for c, v in out.items() if v}
