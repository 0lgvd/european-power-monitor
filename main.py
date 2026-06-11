"""
main.py
-------
European Power Monitor — Pipeline entry point.

Usage:
    python main.py --token YOUR_ENTSOE_TOKEN
    python main.py --token YOUR_ENTSOE_TOKEN --days 14

Steps:
    1. Collect day-ahead prices from ENTSO-E API
    2. Validate and clean the data
    3. Export clean CSV + quality report
    4. Print summary to console
"""

import argparse
import logging
import sys

from collect  import fetch_day_ahead_prices
from validate import run_validation
from report   import export_prices, export_quality_report

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("data/pipeline.log", mode="a", encoding="utf-8"),
    ]
)
logger = logging.getLogger(__name__)


def parse_args():
    parser = argparse.ArgumentParser(description="European Power Price Monitor")
    parser.add_argument(
        "--token", required=True,
        help="Your ENTSO-E API security token"
    )
    parser.add_argument(
        "--days", type=int, default=7,
        help="Number of days to fetch (default: 7)"
    )
    return parser.parse_args()


def main():
    import os
    os.makedirs("data", exist_ok=True)

    args = parse_args()

    logger.info("╔══════════════════════════════════════════╗")
    logger.info("║   EUROPEAN POWER MONITOR — PIPELINE      ║")
    logger.info("╚══════════════════════════════════════════╝")

    # ── STEP 1: Collect ───────────────────────────────────────────────────────
    logger.info("\n── STEP 1: COLLECTING DATA FROM ENTSO-E ──")
    raw_df = fetch_day_ahead_prices(api_token=args.token, days_back=args.days)

    if raw_df.empty:
        logger.error("No data collected. Exiting.")
        sys.exit(1)

    # ── STEP 2: Validate & Clean ──────────────────────────────────────────────
    logger.info("\n── STEP 2: VALIDATING & CLEANING DATA ────")
    clean_df, quality_report = run_validation(raw_df, days_back=args.days)

    # ── STEP 3: Export ────────────────────────────────────────────────────────
    logger.info("\n── STEP 3: EXPORTING RESULTS ──────────────")
    prices_path  = export_prices(clean_df)
    quality_path = export_quality_report(quality_report)

    # ── SUMMARY ───────────────────────────────────────────────────────────────
    logger.info("\n══════════════════════════════════════════")
    logger.info("PIPELINE COMPLETE ✓")
    logger.info(f"  Clean prices   → {prices_path}")
    logger.info(f"  Quality report → data/quality_report.txt")
    logger.info(f"  Records        : {quality_report['total_clean_records']} clean rows")
    logger.info(f"  Countries      : {', '.join(quality_report['countries_collected'])}")
    logger.info(f"  Anomalies      : {quality_report['anomaly_count']}")
    logger.info("══════════════════════════════════════════")
    logger.info("➜  Now open Power BI and load data/prices_clean.csv")


if __name__ == "__main__":
    main()
