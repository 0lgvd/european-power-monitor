"""
report.py
---------
Exports the cleaned DataFrame and quality report to disk.

Outputs:
  - data/prices_clean.csv      → fed into Power BI
  - data/quality_report.csv    → data quality KPIs for Power BI summary page
  - data/quality_report.txt    → human-readable log
"""

import os
import json
import pandas as pd
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

OUTPUT_DIR = "data"


def _ensure_output_dir():
    os.makedirs(OUTPUT_DIR, exist_ok=True)


def export_prices(df: pd.DataFrame) -> str:
    """Export cleaned price data to CSV. Returns file path."""
    _ensure_output_dir()
    path = os.path.join(OUTPUT_DIR, "prices_clean.csv")
    df.to_csv(path, index=False, encoding="utf-8-sig")  # utf-8-sig for Excel/Power BI compatibility
    logger.info(f"✓ Prices exported → {path}  ({len(df)} rows)")
    return path


def export_quality_report(report: dict) -> str:
    """
    Export quality report in two formats:
    - JSON for machine reading
    - Flat CSV for Power BI quality dashboard page
    Returns path to CSV.
    """
    _ensure_output_dir()

    # ── JSON (full report) ────────────────────────────────────────────────────
    json_path = os.path.join(OUTPUT_DIR, "quality_report.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, default=str)

    # ── Flat CSV for Power BI ─────────────────────────────────────────────────
    # Coverage per country → one row per country
    coverage_rows = []
    for country, stats in report.get("coverage_by_country", {}).items():
        coverage_rows.append({
            "country":           country,
            "expected_hours":    stats["expected"],
            "actual_hours":      stats["actual"],
            "completeness_pct":  stats["completeness_pct"],
        })
    coverage_df = pd.DataFrame(coverage_rows)

    coverage_path = os.path.join(OUTPUT_DIR, "quality_coverage.csv")
    coverage_df.to_csv(coverage_path, index=False, encoding="utf-8-sig")

    # Summary KPIs → single-row CSV
    summary = {
        "run_timestamp":        datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        "total_raw_records":    report.get("total_raw_records", 0),
        "total_clean_records":  report.get("total_clean_records", 0),
        "records_removed":      report.get("records_removed", 0),
        "duplicate_count":      report.get("duplicate_count", 0),
        "anomaly_count":        report.get("anomaly_count", 0),
        "zero_price_count":     report.get("zero_price_count", 0),
        "date_range_start":     report.get("date_range_start", ""),
        "date_range_end":       report.get("date_range_end", ""),
        "countries_count":      len(report.get("countries_collected", [])),
    }
    summary_path = os.path.join(OUTPUT_DIR, "quality_summary.csv")
    pd.DataFrame([summary]).to_csv(summary_path, index=False, encoding="utf-8-sig")

    # ── Human-readable TXT ────────────────────────────────────────────────────
    txt_path = os.path.join(OUTPUT_DIR, "quality_report.txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("=" * 60 + "\n")
        f.write("EUROPEAN POWER MONITOR — QUALITY REPORT\n")
        f.write(f"Generated: {summary['run_timestamp']}\n")
        f.write("=" * 60 + "\n\n")

        f.write(f"Date range   : {summary['date_range_start']} → {summary['date_range_end']}\n")
        f.write(f"Countries    : {', '.join(report.get('countries_collected', []))}\n\n")

        f.write("RECORD COUNTS\n")
        f.write(f"  Raw records    : {summary['total_raw_records']}\n")
        f.write(f"  Clean records  : {summary['total_clean_records']}\n")
        f.write(f"  Removed        : {summary['records_removed']}\n\n")

        f.write("QUALITY CHECKS\n")
        f.write(f"  Duplicates     : {summary['duplicate_count']}\n")
        f.write(f"  Price anomalies: {summary['anomaly_count']}\n")
        f.write(f"  Zero prices    : {summary['zero_price_count']}\n\n")

        f.write("COVERAGE BY COUNTRY\n")
        for _, row in coverage_df.iterrows():
            bar_len = int(row["completeness_pct"] / 5)
            bar = "█" * bar_len + "░" * (20 - bar_len)
            f.write(f"  {row['country']:<15} {bar} {row['completeness_pct']}%\n")

    logger.info(f"✓ Quality report exported → {txt_path}, {coverage_path}, {summary_path}")
    return summary_path
