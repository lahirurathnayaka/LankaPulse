"""Application-wide settings: names, paths, cache lifetimes, policy constants."""
from __future__ import annotations

from pathlib import Path

APP_NAME = "LankaPulse"
APP_TAGLINE = "Sri Lanka Economic Monitor"

# ----------------------------------------------------------------- paths
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
MANUAL_DIR = DATA_DIR / "manual"
DB_PATH = DATA_DIR / "lankapulse.db"
ENV_FILE = PROJECT_DIR / ".env"

# ------------------------------------------------------------- countries
HOME_COUNTRY = "LKA"
PEER_COUNTRIES = {
    "LKA": "Sri Lanka",
    "IND": "India",
    "BGD": "Bangladesh",
    "PAK": "Pakistan",
    "VNM": "Vietnam",
    "THA": "Thailand",
    "MYS": "Malaysia",
    "NPL": "Nepal",
}

# ------------------------------------------------- cache lifetimes (sec)
TTL_ANNUAL = 24 * 3600       # World Bank / IMF publish a few times a year
TTL_FX_HISTORY = 30 * 60     # daily closes
TTL_FX_INTRADAY = 60         # 5-minute intraday prices
TTL_FX_SPOT = 60             # spot basket
RETRY_AFTER = 5 * 60         # wait before retrying a source that just failed
HTTP_TIMEOUT = 15

# ----------------------------------------------------- policy constants
INFLATION_TARGET = 5.0       # CBSL target under the Monetary Policy Framework Agreement
FIRST_YEAR = 1960            # earliest year requested from the World Bank

# ------------------------------------------------------------ auto refresh
REFRESH_CHOICES = {"Off": 0, "10 s": 10, "30 s": 30, "1 min": 60, "5 min": 300}
DEFAULT_REFRESH = "30 s"
