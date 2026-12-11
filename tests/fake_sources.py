"""Deterministic fake downloads so the app can be tested without internet access."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from lankapulse.sources import fx, imf, worldbank
from lankapulse.storage import database

_BASE = {  # code: (mean, std) for random-walk-free synthetic rates
    "NY.GDP.MKTP.KD.ZG": (4.5, 2.5), "NE.GDI.TOTL.ZS": (28, 4), "NY.GNS.ICTR.ZS": (24, 4),
    "FP.CPI.TOTL.ZG": (8, 6), "FR.INR.LEND": (12, 3), "FR.INR.DPST": (9, 2.5), "FR.INR.RINR": (3, 3),
    "FM.LBL.BMNY.ZG": (14, 5), "NE.EXP.GNFS.ZS": (25, 5), "NE.IMP.GNFS.ZS": (33, 6),
    "BN.CAB.XOKA.GD.ZS": (-3, 2), "BX.KLT.DINV.WD.GD.ZS": (1.2, 0.5), "SL.UEM.TOTL.ZS": (6, 1.5),
    "SL.TLF.CACT.ZS": (50, 2), "DT.TDS.DECT.EX.ZS": (20, 6),
}
_GROWING = {  # code: (value in 1960, annual growth)
    "NY.GDP.MKTP.CD": (1.4e9, 0.075), "NY.GDP.MKTP.CN": (7e9, 0.13), "NY.GDP.MKTP.KN": (8e11, 0.05),
    "NY.GDP.PCAP.CD": (140, 0.06), "FP.CPI.TOTL": (1.5, 0.08), "PA.NUS.FCRF": (4.8, 0.07),
    "BX.TRF.PWKR.CD.DT": (2e7, 0.10), "FI.RES.TOTL.CD": (1.5e8, 0.07), "ST.INT.ARVL": (2e4, 0.08),
    "SP.POP.TOTL": (9.9e6, 0.013), "DT.DOD.DECT.CD": (3e8, 0.09),
}
_SECTORS = {"NV.AGR.TOTL.ZS": (30, -0.35), "NV.IND.TOTL.ZS": (22, 0.1), "NV.SRV.TOTL.ZS": (40, 0.2)}


def _wb(code: str, countries) -> list[dict]:
    rng = np.random.default_rng(abs(hash(code)) % 2**32)
    rows = []
    for c in countries:
        for y in range(1960, 2026):
            t = y - 1960
            if code in _GROWING:
                v0, g = _GROWING[code]
                v = v0 * (1 + g) ** t * (0.93 if y == 2022 else 1)
            elif code in _SECTORS:
                v0, slope = _SECTORS[code]
                v = v0 + slope * t
            else:
                m, s = _BASE[code]
                v = m + s * rng.standard_normal()
            rows.append({"country": c, "year": y, "value": float(v)})
    return rows


def _imf(code: str, countries) -> list[dict]:
    rng = np.random.default_rng(7)
    centre = 100 if code == "GGXWDG_NGDP" else 5
    return [{"country": c, "year": y, "value": float(centre + rng.normal(0, 3))}
            for c in countries for y in range(1980, 2031)]


def _yahoo(symbol: str, period: str, interval: str) -> list[dict]:
    rng = np.random.default_rng(abs(hash(symbol)) % 2**32)
    base = 300 if symbol == "LKR=X" else 100
    if interval == "5m":
        dates = pd.date_range(end=pd.Timestamp.now().floor("5min"), periods=5 * 96, freq="5min")
        step = 0.0006
    else:
        dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=1300)
        step = 0.004
    values = base * np.exp(np.cumsum(rng.normal(0, step, len(dates))))
    return [{"date": d.isoformat(), "rate": float(v)} for d, v in zip(dates, values)]


def _fx_spot() -> dict:
    return {"updated": "test", "rates": {"USD": 305.0, "EUR": 330.0, "GBP": 390.0, "INR": 3.6, "JPY": 2.0}}


def install(db_path: Path | None = None) -> None:
    """Replace every network download with fake data (and optionally use a temporary database)."""
    worldbank._download = _wb
    imf._download = _imf
    fx._yahoo = _yahoo
    fx._spot_download = _fx_spot
    if db_path is not None:
        database.DB_PATH = db_path
    database.init_db()
