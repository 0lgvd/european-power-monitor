# European Power Monitor

A Python data pipeline that collects, validates, and reports on **day-ahead electricity prices** across major European bidding zones, using the [ENTSO-E Transparency Platform](https://transparency.entsoe.eu/) — the official open data source for European electricity markets.

The clean output feeds directly into a **Power BI dashboard** for visual analysis.

---

## Purpose

This project replicates the core workflow of an **Energy Data Management** team:

1. **Collect** — automated API calls to ENTSO-E for 7 European markets
2. **Validate** — detect missing values, duplicates, price anomalies, and coverage gaps
3. **Report** — export clean CSVs and a structured quality report
4. **Visualise** — Power BI dashboard with price trends, country comparisons, and data quality KPIs

---

## Dashboard Preview

### Page 1 — Price Trends
Daily average prices per country over the last 7 days, with one line per market.

![Price Trends](screenshots/page1_prix_tendances.png)

### Page 2 — Country Comparison
Side-by-side average price ranking and min/max volatility per bidding zone.

![Country Comparison](screenshots/page2_comparaison_pays.png)

### Page 3 — Data Quality
Pipeline KPIs: total records collected, zero-price hours, anomalies detected, and data coverage per country.

![Data Quality](screenshots/page3_qualite_donnees.png)

---

## Markets Covered

| Country | Bidding Zone | EIC Code |
|---|---|---|
| France | FR | 10YFR-RTE------C |
| Germany | DE-LU | 10Y1001A1001A83F |
| Spain | ES | 10YES-REE------0 |
| Italy (North) | IT-North | 10Y1001A1001A73I |
| Greece | GR | 10YGR-HTSO-----Y |
| Netherlands | NL | 10YNL----------L |
| Belgium | BE | 10YBE----------2 |

---

## Project Structure

```
european-power-monitor/
│
├── main.py              # Pipeline entry point
├── collect.py           # ENTSO-E API data collection
├── validate.py          # Data validation & quality checks
├── report.py            # CSV + quality report export
├── requirements.txt     # Python dependencies
├── european-power-monitor-dashboard.pbix  # Power BI dashboard
│
├── screenshots/         # Dashboard previews
│   ├── page1_prix_tendances.png
│   ├── page2_comparaison_pays.png
│   └── page3_qualite_donnees.png
│
└── data/                # Generated outputs (not versioned)
    ├── prices_clean.csv       # Clean price data → Power BI
    ├── quality_summary.csv    # KPI summary → Power BI
    ├── quality_coverage.csv   # Coverage by country → Power BI
    ├── quality_report.txt     # Human-readable quality log
    └── pipeline.log           # Full execution log
```

---

## Setup

### 1. Clone the repository
```bash
git clone https://github.com/0lgvd/european-power-monitor.git
cd european-power-monitor
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Get your ENTSO-E API token
- Register at [transparency.entsoe.eu](https://transparency.entsoe.eu)
- Send an email to `transparency@entsoe.eu` with subject **"RESTful API access"**
- Once granted, generate your token under *My Account Settings → Web API Access*

---

## Usage

```bash
# Fetch last 7 days (default)
python main.py --token YOUR_TOKEN_HERE

# Fetch last 14 days
python main.py --token YOUR_TOKEN_HERE --days 14
```

### Console output example
```
2026-06-11 15:00:06 [INFO]   → France (10YFR-RTE------C)
2026-06-11 15:00:06 [INFO]      ✓ 616 records retrieved.
...
2026-06-11 15:01:34 [INFO] PIPELINE COMPLETE ✓
2026-06-11 15:01:34 [INFO]   Records   : 4045 clean rows
2026-06-11 15:01:34 [INFO]   Countries : Belgium, France, Greece, Italy_North, Netherlands, Spain
2026-06-11 15:01:34 [INFO]   Anomalies : 0
```

---

## Quality Checks Performed

| Check | Description |
|---|---|
| Missing values | NaN detection in all critical columns |
| Duplicates | Duplicate (country, datetime) pairs |
| Price anomalies | Prices below -500 or above 800 EUR/MWh |
| Zero prices | Unusual zero-price hours flagged |
| Coverage | Expected vs actual records per country |

---

## Key Concepts

**Day-ahead prices** are set the day before delivery in a market auction. They are the main reference price for wholesale electricity in Europe. High prices often signal supply constraints or low renewable output; negative prices occur when there is excess generation (typically solar/wind peaks) that producers pay the grid to absorb.

**ENTSO-E** (European Network of Transmission System Operators for Electricity) is the association of European electricity transmission operators. Their Transparency Platform publishes real-time and historical electricity data — generation, consumption, cross-border flows, and prices — as mandated by EU Regulation 543/2013.

---

## License

MIT — free to use and adapt.