# LankaPulse: Sri Lanka Economic Monitor

A Python web app that brings **live and historical data on Sri Lanka's economy** into one place and analyses
it with standard macroeconomic tools: inflation and real interest rates, exchange-rate pass-through, the
Phillips curve, the output gap, the Taylor rule, debt sustainability, ARIMA forecasting, regional comparison,
and a **History explorer** that goes back to 1960.

Built with **Streamlit**, **pandas**, **Plotly** and **statsmodels**.

---

## Quick start

### Visual Studio Code (recommended)

1. Open the `LankaPulse` folder (**File → Open Folder**).
2. Open a terminal (**Terminal → New Terminal**) and run, the first time only:

   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Start the app:

   ```powershell
   streamlit run app.py
   ```

   It opens at `http://localhost:8501`. Stop it with `Ctrl+C`.

If PowerShell says *"running scripts is disabled"*, run
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then activate again.

### Double-click (Windows)

Run **`setup.bat`** once, then **`run.bat`** each time.

The first visit to each page downloads data (10–20 seconds). Everything is then saved in
`data/lankapulse.db`, so the app keeps working **offline** with the last downloaded figures.

---

## Working with the app

- **Select anything to see its history.** Every card, every figure in the dark market tape, and the
  *Full history* link under each chart opens that indicator's own page: latest value, record high and
  low, a period picker (last 10 or 20 years, since 2000, since 1990, all years, custom), the long-run chart
  with historical events, best and worst years, a year-by-year table, a comparison with neighbours, and
  downloads. Currencies get live 5-minute prices and a zoomable daily chart.
- **Enlarge any chart.** *Enlarge* under a chart opens it full width. Drag to zoom into a period, scroll to
  zoom, double-click to reset; the camera icon saves a PNG for your report.
- **Auto refresh.** Choose *Off, 10 s, 30 s, 1 min* or *5 min* in the sidebar (default 30 s). Live sections
  (market tape, exchange rates, alerts) update on their own without reloading the page. Each source
  still publishes at its own pace: exchange rates every few minutes during trading, CBSL tables when you
  update them, World Bank and IMF a few times a year.

## Pages

| Page | What it shows | Economics behind it |
|---|---|---|
| **Indicator history** (opens when you select an item) | Full history of one indicator, currency, the OPR or monthly CCPI | CAGR, records, peer comparison |
| **Overview** | Market tape (USD/LKR, inflation, OPR, IMF growth forecast), 8 headline cards with 12-year sparklines, alerts, trend charts, automatic brief | Headline macro indicators |
| **History explorer** | **Trends** over the last 10 or 20 years, since 2000, since 1990, all years or a custom range: one chart per indicator, with start and end values, compound annual growth, average, and best and worst years · **Year snapshot**: every indicator for any year since 1960 · **Decades**: average growth, inflation, investment by decade · **Economic structure**: agriculture, industry and services shares · **Timeline** of major events · CSV and Excel export | CAGR, index numbers, structural transformation |
| **Inflation and prices** | History vs the 5% target · real deposit and lending rates · FD calculator · purchasing-power calculator · depreciation → inflation lag test · Phillips curve regression | Fisher equation, CPI deflating, pass-through, OLS |
| **Exchange rate** | Today's rates for 10 currencies · converter · USD/LKR daily history with 50-day average · monthly changes · volatility · 90-day ARIMA forecast | Depreciation, volatility, time-series forecasting |
| **Growth and trade** | GDP growth and per capita · output gap (HP filter) · exports, imports, current account · remittances, tourism, reserves | Business cycle, potential output, balance of payments |
| **Monetary policy** | CBSL OPR decisions and corridor · real policy rate · Taylor-rule calculator and history | Monetary-policy stance, Taylor rule |
| **Debt and budget** | IMF debt and budget-balance data with projections · debt-dynamics simulator | d(t+1) = d(t)(1 + r)/(1 + g) − pb, r − g |
| **Forecasting** | ARIMA forecast chosen by AIC, compared with IMF projections | Box–Jenkins, model selection |
| **Regional comparison** | Sri Lanka vs India, Bangladesh, Pakistan, Vietnam, Thailand, Malaysia, Nepal | Cross-country comparison |
| **AI analyst and report** | Rule-based written brief (no key needed), Markdown/HTML download, optional Gemini Q&A on the live data | — |
| **Data and alerts** | Edit CBSL tables in the app · alert thresholds · sources · offline copy | — |

Every chart names its **source and when it was downloaded**, and data tables can be exported.

---

## Data sources

| Source | Data | How it updates |
|---|---|---|
| World Bank WDI API | 30 indicators from 1960: GDP, prices, trade, remittances, reserves, interest rates, tourism, sectors, debt, population | Automatic (annual data) |
| IMF DataMapper API (WEO) | Growth, inflation, debt, budget balance, current account, **with projections** | Automatic (twice a year) |
| Yahoo Finance (`LKR=X`, `EURLKR=X`, ...) | 5-minute and daily prices for 10 currencies | Automatic (every minute while open) |
| open.er-api.com | Rates for 10 currencies | Automatic (daily) |
| CBSL Monetary Policy Reviews | Overnight Policy Rate | **Manual**: `data/manual/cbsl_policy_rate.csv` (filled to 20 Nov 2026, OPR 9.00%) |
| CBSL / DCS releases | Monthly CCPI/NCPI, reserves, remittances, arrivals | **Manual**: `data/manual/monthly_indicators.csv` |

The Central Bank has no public API, so its latest figures are kept in two small tables. Update them on the
**Data and alerts** page after each announcement.

---

## Project structure

```
LankaPulse/
├── app.py                        # entry point: navigation, sidebar, theme
├── lankapulse/                   # the application package
│   ├── settings.py               # paths, cache lifetimes, constants
│   ├── catalog.py                # every indicator: code, label, unit, category, polarity
│   ├── events.py                 # historical events for charts and the timeline
│   ├── storage/
│   │   └── database.py           # SQLite: offline cache + alerts
│   ├── sources/                  # one module per data provider
│   │   ├── base.py               # HTTP, caching with offline fallback, provenance tags
│   │   ├── worldbank.py
│   │   ├── imf.py
│   │   ├── fx.py
│   │   └── cbsl.py
│   ├── analysis/                 # pure economics, no UI code
│   │   ├── series.py             # cleaning and slicing series
│   │   ├── macro.py              # Fisher, Taylor rule, debt dynamics
│   │   ├── statistics.py         # OLS, lagged correlation
│   │   ├── timeseries.py         # HP filter, ARIMA, volatility
│   │   └── history.py            # CAGR, period summaries, decades, snapshots
│   ├── services/
│   │   ├── repository.py         # safe data access for pages (never crashes a page)
│   │   └── brief.py              # latest-figures snapshot and written brief
│   ├── ui/
│   │   ├── theme.py              # design tokens and stylesheet
│   │   ├── components.py         # header, cards, market tape, stats, timeline
│   │   ├── charts.py             # Plotly house style, chart builders, Enlarge dialog
│   │   ├── navigation.py         # links to each indicator's history page
│   │   ├── live.py               # auto refresh (Streamlit fragments)
│   │   └── formatting.py         # number formatting
│   └── views/                    # one module per page, each with render()
├── data/manual/                  # CBSL tables you update
├── assets/                       # logo, icon and favicon
├── tests/                        # pytest: economics unit tests + page smoke tests
├── .streamlit/config.toml        # theme (colours, fonts, sidebar)
├── requirements.txt / requirements-dev.txt
└── setup.bat / run.bat
```

**Design decisions worth explaining in your report**

- **Layered architecture.** Data flows *sources → services → views*. Pages never call an API directly, and
  `analysis/` has no Streamlit code, so the economics can be tested or reused in a Jupyter notebook.
- **A catalogue drives the app.** Adding an indicator is one line in `catalog.py`; it then appears in the
  History explorer, snapshots and downloads automatically.
- **Resilience.** Every download is cached with a time limit. If a source is down, the last copy is used and
  the page says so.
- **Traceability.** Every chart shows its source and download time.
- **Tested.** `pytest` checks the formulas (Fisher, debt dynamics, Taylor, CAGR, OLS, ARIMA) and renders every
  page with fake data.

---

## Running the tests

```powershell
pip install -r requirements-dev.txt
python -m pytest
```

---

## Optional: AI question box

1. Get a free key at <https://aistudio.google.com>.
2. Copy `.env.example` to `.env` and paste the key after `GEMINI_API_KEY=`.
3. Restart the app. **Never upload `.env` to GitHub** (it is already in `.gitignore`).

---

## Limitations

- World Bank figures are annual and lag by about a year; the monthly CSV holds the newest CBSL figures.
- ARIMA only extends past patterns and cannot anticipate policy changes or shocks.
- End-of-sample HP-filter estimates are revised as new data arrive.
- For education and analysis, not financial advice.
