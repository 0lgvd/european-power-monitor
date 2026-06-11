"""
collect.py
----------
Fetches day-ahead electricity prices (EUR/MWh) from the ENTSO-E
Transparency Platform for a set of European bidding zones.

ENTSO-E API doc:
https://transparency.entsoe.eu/content/static_content/Static%20content/web%20api/Guide.html
"""

import requests
import xml.etree.ElementTree as ET
import pandas as pd
from datetime import datetime, timedelta
import time
import logging

# ── Logging setup ─────────────────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# ── ENTSO-E endpoint ──────────────────────────────────────────────────────────
BASE_URL = "https://web-api.tp.entsoe.eu/api"

# ── Bidding zones (EIC codes) — European power markets ───────────────────────
BIDDING_ZONES = {
    "France":      "10YFR-RTE------C",
    "Germany":     "10Y1001A1001A83F",
    "Spain":       "10YES-REE------0",
    "Italy_North": "10Y1001A1001A73I",
    "Greece":      "10YGR-HTSO-----Y",
    "Netherlands": "10YNL----------L",
    "Belgium":     "10YBE----------2",
}

# ── Document type for Day-Ahead prices ───────────────────────────────────────
DOCUMENT_TYPE   = "A44"   # Price document
CONTRACT_TYPE   = "A01"   # Day-ahead


def _build_params(api_token: str, domain: str, start: datetime, end: datetime) -> dict:
    """Build query parameters for ENTSO-E REST API."""
    return {
        "securityToken": api_token,
        "documentType":  DOCUMENT_TYPE,
        "contract_MarketAgreement.Type": CONTRACT_TYPE,
        "in_Domain":  domain,
        "out_Domain": domain,
        "periodStart": start.strftime("%Y%m%d%H00"),
        "periodEnd":   end.strftime("%Y%m%d%H00"),
    }


def _parse_xml(xml_text: str, country: str) -> list[dict]:
    """
    Parse ENTSO-E XML response and extract hourly prices.
    Returns a list of dicts: {country, datetime_utc, price_eur_mwh}
    """
    records = []
    try:
        root = ET.fromstring(xml_text)
        ns = {"ns": "urn:iec62325.351:tc57wg16:451-3:publicationdocument:7:3"}

        for timeseries in root.findall(".//ns:TimeSeries", ns):
            period = timeseries.find("ns:Period", ns)
            if period is None:
                continue

            # Period start
            start_str = period.find("ns:timeInterval/ns:start", ns).text
            period_start = datetime.strptime(start_str, "%Y-%m-%dT%H:%MZ")

            # Resolution: PT60M (hourly) or PT15M (15-min, standard since 2025)
            resolution = period.find("ns:resolution", ns).text
            RESOLUTION_MINUTES = {
                "PT60M": 60,
                "PT15M": 15,
                "PT30M": 30,
            }
            if resolution not in RESOLUTION_MINUTES:
                logger.warning(f"{country}: unsupported resolution {resolution}, skipping.")
                continue

            interval_minutes = RESOLUTION_MINUTES[resolution]

            for point in period.findall("ns:Point", ns):
                position = int(point.find("ns:position", ns).text)
                price    = float(point.find("ns:price.amount", ns).text)
                dt_utc   = period_start + timedelta(minutes=interval_minutes * (position - 1))

                records.append({
                    "country":           country,
                    "datetime_utc":      dt_utc.strftime("%Y-%m-%d %H:%M"),
                    "price_eur_mwh":     price,
                    "resolution_min":    interval_minutes,
                })

    except ET.ParseError as e:
        logger.error(f"{country}: XML parse error — {e}")

    return records


def fetch_day_ahead_prices(api_token: str, days_back: int = 7) -> pd.DataFrame:
    """
    Fetch day-ahead prices for all bidding zones over the last `days_back` days.

    Parameters
    ----------
    api_token : str   Your ENTSO-E security token
    days_back : int   How many days of history to retrieve (default: 7)

    Returns
    -------
    pd.DataFrame with columns: country, datetime_utc, price_eur_mwh
    """
    end   = datetime.utcnow().replace(minute=0, second=0, microsecond=0)
    start = end - timedelta(days=days_back)

    logger.info(f"Fetching prices from {start.date()} to {end.date()} "
                f"for {len(BIDDING_ZONES)} zones.")

    all_records = []

    for country, domain in BIDDING_ZONES.items():
        logger.info(f"  → {country} ({domain})")
        params = _build_params(api_token, domain, start, end)

        try:
            response = requests.get(BASE_URL, params=params, timeout=30)

            if response.status_code == 200:
                records = _parse_xml(response.text, country)
                if records:
                    logger.info(f"     ✓ {len(records)} hourly records retrieved.")
                    all_records.extend(records)
                else:
                    logger.warning(f"     ⚠ No data parsed for {country}.")
            else:
                logger.error(f"     ✗ HTTP {response.status_code} for {country}.")

        except requests.RequestException as e:
            logger.error(f"     ✗ Request failed for {country}: {e}")

        # Respect ENTSO-E rate limit (400 req/min) — small pause between calls
        time.sleep(0.5)

    if not all_records:
        logger.warning("No data collected. Check your API token and connectivity.")
        return pd.DataFrame(columns=["country", "datetime_utc", "price_eur_mwh"])

    df = pd.DataFrame(all_records)
    df["datetime_utc"] = pd.to_datetime(df["datetime_utc"])
    df = df.sort_values(["country", "datetime_utc"]).reset_index(drop=True)

    logger.info(f"Collection complete — {len(df)} total records for {df['country'].nunique()} countries.")
    return df