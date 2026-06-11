"""
validate.py
-----------
Validates and cleans the raw price DataFrame collected from ENTSO-E.
Produces a cleaned DataFrame and a quality report (dict).

Checks performed:
  1. Missing values
  2. Duplicate timestamps per country
  3. Price anomalies (negative prices, extreme spikes)
  4. Time coverage completeness (expected vs actual hourly records)
  5. Zero-price hours (unusual but possible during high renewable output)
"""

import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)

# ── Thresholds ────────────────────────────────────────────────────────────────
PRICE_MIN_WARN   = -500.0   # EUR/MWh — negative prices exist but flag extremes
PRICE_MAX_WARN   =  800.0   # EUR/MWh — spike threshold (e.g. energy crises)
EXPECTED_HOURS_PER_DAY = 24


def check_missing_values(df: pd.DataFrame) -> dict:
    """Check for NaN values in key columns."""
    missing = df[["country", "datetime_utc", "price_eur_mwh"]].isnull().sum()
    result = missing.to_dict()
    total = sum(result.values())
    if total > 0:
        logger.warning(f"Missing values detected: {result}")
    else:
        logger.info("✓ No missing values.")
    return result


def check_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """
    Detect duplicate (country, datetime_utc) pairs.
    Returns a DataFrame of duplicates (empty if none).
    """
    dupes = df[df.duplicated(subset=["country", "datetime_utc"], keep=False)]
    if not dupes.empty:
        logger.warning(f"⚠ {len(dupes)} duplicate rows found.")
    else:
        logger.info("✓ No duplicates.")
    return dupes


def check_price_anomalies(df: pd.DataFrame) -> pd.DataFrame:
    """
    Flag prices outside expected bounds.
    Returns DataFrame of anomalous rows.
    """
    anomalies = df[
        (df["price_eur_mwh"] < PRICE_MIN_WARN) |
        (df["price_eur_mwh"] > PRICE_MAX_WARN)
    ].copy()
    anomalies["anomaly_reason"] = anomalies["price_eur_mwh"].apply(
        lambda p: "extreme_negative" if p < PRICE_MIN_WARN else "extreme_spike"
    )
    if not anomalies.empty:
        logger.warning(f"⚠ {len(anomalies)} price anomalies detected.")
        logger.warning(anomalies[["country", "datetime_utc", "price_eur_mwh", "anomaly_reason"]].to_string())
    else:
        logger.info("✓ No price anomalies beyond thresholds.")
    return anomalies


def check_zero_prices(df: pd.DataFrame) -> pd.DataFrame:
    """Flag zero-price hours (unusual — may indicate missing data or high renewables)."""
    zeros = df[df["price_eur_mwh"] == 0.0].copy()
    if not zeros.empty:
        logger.warning(f"⚠ {len(zeros)} zero-price hours detected (verify if intentional).")
    else:
        logger.info("✓ No zero-price hours.")
    return zeros


def check_coverage(df: pd.DataFrame, days_back: int = 7) -> dict:
    """
    Check hourly completeness per country.
    Expected: days_back * 24 hours per country.
    Returns dict: {country: completeness_pct}
    """
    expected = days_back * EXPECTED_HOURS_PER_DAY
    coverage = {}
    for country, group in df.groupby("country"):
        actual = group["datetime_utc"].nunique()
        pct    = round(actual / expected * 100, 1)
        coverage[country] = {"expected": expected, "actual": actual, "completeness_pct": pct}
        if pct < 95:
            logger.warning(f"⚠ {country}: only {pct}% coverage ({actual}/{expected} hours).")
        else:
            logger.info(f"✓ {country}: {pct}% coverage.")
    return coverage


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply cleaning steps:
    - Remove exact duplicates (keep first occurrence)
    - Drop rows with missing price or datetime
    - Add derived columns useful for Power BI (date, hour, day_of_week)
    """
    initial_len = len(df)

    # Drop NaNs in critical columns
    df = df.dropna(subset=["country", "datetime_utc", "price_eur_mwh"])

    # Remove duplicates
    df = df.drop_duplicates(subset=["country", "datetime_utc"], keep="first")

    # Derived columns for Power BI
    df = df.copy()
    df["date"]        = df["datetime_utc"].dt.date
    df["hour"]        = df["datetime_utc"].dt.hour
    df["day_of_week"] = df["datetime_utc"].dt.day_name()
    df["week"]        = df["datetime_utc"].dt.isocalendar().week.astype(int)
    df["month"]       = df["datetime_utc"].dt.month
    df["year"]        = df["datetime_utc"].dt.year

    # Flag negative prices (they exist — e.g. surplus renewables — but track them)
    df["is_negative_price"] = df["price_eur_mwh"] < 0

    removed = initial_len - len(df)
    if removed > 0:
        logger.info(f"Cleaning removed {removed} rows (duplicates / nulls).")
    else:
        logger.info("✓ No rows removed during cleaning.")

    return df.reset_index(drop=True)


def run_validation(df: pd.DataFrame, days_back: int = 7) -> tuple[pd.DataFrame, dict]:
    """
    Run all validation checks and return:
    - cleaned DataFrame
    - quality_report dict (suitable for logging and Power BI summary table)
    """
    logger.info("=" * 60)
    logger.info("STARTING DATA VALIDATION")
    logger.info("=" * 60)

    quality_report = {
        "total_raw_records":   len(df),
        "countries_collected": sorted(df["country"].unique().tolist()),
        "date_range_start":    str(df["datetime_utc"].min()),
        "date_range_end":      str(df["datetime_utc"].max()),
        "missing_values":      check_missing_values(df),
        "duplicate_count":     len(check_duplicates(df)),
        "anomaly_count":       len(check_price_anomalies(df)),
        "zero_price_count":    len(check_zero_prices(df)),
        "coverage_by_country": check_coverage(df, days_back),
    }

    cleaned_df = clean_data(df)
    quality_report["total_clean_records"] = len(cleaned_df)
    quality_report["records_removed"]     = quality_report["total_raw_records"] - quality_report["total_clean_records"]

    logger.info("=" * 60)
    logger.info(f"VALIDATION COMPLETE — {len(cleaned_df)} clean records ready.")
    logger.info("=" * 60)

    return cleaned_df, quality_report
