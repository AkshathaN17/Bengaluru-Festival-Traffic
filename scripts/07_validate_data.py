"""
07_validate_data.py
===================
Comprehensive data quality validation for the Bengaluru Festival Demand project.

Loads all processed files, runs a battery of checks, and writes:
  data/reports/table_row_counts.csv
  data/reports/missingness_report.csv
  data/reports/rejected_records.csv
  data/reports/collection_log.csv
  data/reports/data_quality_report.md
  data/reports/source_register.csv
"""

from __future__ import annotations

import csv
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT  = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR   = PROJECT_ROOT / "data" / "reports"
LOG_DIR       = PROJECT_ROOT / "logs"
RAW_DIR       = PROJECT_ROOT / "data" / "raw"

LOCATION_IDS = [
    "central", "hebbal", "whitefield",
    "silk_board", "yeshwanthpur", "kengeri",
]

DATE_START = "2022-01-01"
DATE_END   = "2024-12-31"

GDELT_QUERIES = [
    "Bengaluru Diwali shopping", "Bangalore Diwali traffic",
    "Bengaluru Ganesh Chaturthi", "Bengaluru Durga Puja",
    "Bengaluru Dasara", "Bengaluru festival travel",
    "Bengaluru holiday travel", "Bengaluru long weekend",
    "Bengaluru market festival", "Bengaluru traffic festival",
    "Bengaluru restaurant festival", "Bangalore traffic",
    "Karnataka festival travel", "Bengaluru Ugadi",
    "Bengaluru Sankranti", "Bangalore Diwali",
]

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s – %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "validation.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("07_validate_data")

# ---------------------------------------------------------------------------
# Status helpers
# ---------------------------------------------------------------------------
PASS    = "PASS"
FAIL    = "FAIL"
WARNING = "WARNING"
NA_STR  = "N/A"


class Check:
    """Lightweight container for a single validation check result."""

    __slots__ = ("name", "status", "detail")

    def __init__(self, name: str, status: str, detail: str = ""):
        self.name   = name
        self.status = status   # PASS | FAIL | WARNING
        self.detail = detail

    def as_dict(self) -> dict[str, str]:
        return {"check": self.name, "status": self.status, "detail": self.detail}

    def __repr__(self) -> str:
        return f"[{self.status}] {self.name}: {self.detail}"


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def _load(path: Path, label: str) -> pd.DataFrame | None:
    if not path.exists():
        logger.warning("%s not found: %s", label, path)
        return None
    try:
        df = pd.read_csv(path, low_memory=False)
        logger.info("Loaded %s: %d rows, %d cols", label, len(df), df.shape[1])
        return df
    except Exception as exc:
        logger.error("Failed to load %s: %s", label, exc)
        return None


# ---------------------------------------------------------------------------
# Generic checks
# ---------------------------------------------------------------------------

def check_row_counts(tables: dict[str, pd.DataFrame | None]) -> list[dict]:
    rows = []
    for name, df in tables.items():
        rows.append({
            "table": name,
            "row_count": len(df) if df is not None else 0,
            "available": df is not None,
        })
    return rows


def check_missingness(tables: dict[str, pd.DataFrame | None]) -> list[dict]:
    rows = []
    for name, df in tables.items():
        if df is None:
            continue
        for col in df.columns:
            n_null  = int(df[col].isna().sum())
            pct     = round(100 * n_null / max(len(df), 1), 2)
            rows.append({
                "table": name,
                "column": col,
                "null_count": n_null,
                "null_pct": pct,
            })
    return rows


def check_duplicate_pks(
    df: pd.DataFrame | None, table: str, pk_cols: list[str]
) -> Check:
    if df is None:
        return Check(f"{table} duplicate PKs", WARNING, "table not loaded")
    missing_pk = [c for c in pk_cols if c not in df.columns]
    if missing_pk:
        return Check(
            f"{table} duplicate PKs", WARNING,
            f"PK columns missing: {missing_pk}"
        )
    n_dupes = int(df.duplicated(subset=pk_cols, keep=False).sum())
    if n_dupes:
        return Check(
            f"{table} duplicate PKs", FAIL,
            f"{n_dupes} rows with duplicate ({', '.join(pk_cols)})"
        )
    return Check(f"{table} duplicate PKs", PASS, f"No duplicates on {pk_cols}")


def check_date_range(
    df: pd.DataFrame | None,
    table: str,
    date_col: str,
    expected_start: str = DATE_START,
    expected_end: str   = DATE_END,
) -> Check:
    if df is None:
        return Check(f"{table} date range", WARNING, "table not loaded")
    if date_col not in df.columns:
        return Check(f"{table} date range", WARNING, f"column '{date_col}' not found")
    parsed = pd.to_datetime(df[date_col], errors="coerce", utc=True)
    actual_min = parsed.min()
    actual_max = parsed.max()
    detail = (
        f"actual {actual_min} → {actual_max} | "
        f"expected {expected_start} → {expected_end}"
    )
    if pd.isna(actual_min) or pd.isna(actual_max):
        return Check(f"{table} date range", FAIL, "all dates null")
    exp_start = pd.Timestamp(expected_start, tz="UTC")
    exp_end   = pd.Timestamp(expected_end,   tz="UTC")
    if actual_min > exp_start or actual_max < exp_end:
        return Check(f"{table} date range", WARNING, detail)
    return Check(f"{table} date range", PASS, detail)


# ---------------------------------------------------------------------------
# Rejected records
# ---------------------------------------------------------------------------

def collect_rejected_records(
    tables: dict[str, tuple[pd.DataFrame | None, str, str]],
) -> pd.DataFrame:
    """
    tables: {table_name: (df, flag_col, reason_prefix)}
    Returns combined rejected-records DataFrame.
    """
    frames: list[pd.DataFrame] = []
    for table_name, (df, flag_col, reason_prefix) in tables.items():
        if df is None or flag_col not in df.columns:
            continue
        rejected = df[df[flag_col] == 1].copy()
        rejected["source_table"] = table_name
        rejected["rejection_reason"] = reason_prefix
        frames.append(rejected)
    if not frames:
        return pd.DataFrame(columns=["source_table", "rejection_reason"])
    return pd.concat(frames, ignore_index=True)


# ---------------------------------------------------------------------------
# Source-specific checks
# ---------------------------------------------------------------------------

def validate_weather(weather: pd.DataFrame | None) -> list[Check]:
    checks: list[Check] = []

    if weather is None:
        checks.append(Check("Weather file", FAIL, "weather_cleaned.csv not found"))
        return checks

    checks.append(Check("Weather file loaded", PASS, f"{len(weather):,} rows"))

    # --- Expected hourly observations per location ---
    total_days = (
        pd.Timestamp(DATE_END) - pd.Timestamp(DATE_START)
    ).days + 1
    expected_per_loc = total_days * 24

    if "location_id" in weather.columns:
        for loc in LOCATION_IDS:
            loc_df = weather[weather["location_id"] == loc]
            actual = len(loc_df)
            gap_pct = round(100 * (expected_per_loc - actual) / max(expected_per_loc, 1), 2)
            status = PASS if gap_pct <= 1 else (WARNING if gap_pct <= 5 else FAIL)
            checks.append(Check(
                f"Weather hourly coverage [{loc}]", status,
                f"expected={expected_per_loc:,} actual={actual:,} gap={gap_pct}%"
            ))

        # --- Invalid values per location ---
        if "data_quality_flag" in weather.columns:
            for loc in LOCATION_IDS:
                loc_df = weather[weather["location_id"] == loc]
                n_invalid = int((loc_df["data_quality_flag"] == 1).sum())
                pct = round(100 * n_invalid / max(len(loc_df), 1), 2)
                status = PASS if pct <= 1 else (WARNING if pct <= 5 else FAIL)
                checks.append(Check(
                    f"Weather invalid values [{loc}]", status,
                    f"{n_invalid} flagged ({pct}%)"
                ))
        else:
            checks.append(Check("Weather data_quality_flag", WARNING, "column missing"))
    else:
        checks.append(Check("Weather location_id", WARNING, "column missing"))

    # Duplicate PK
    checks.append(check_duplicate_pks(weather, "weather", ["location_id", "timestamp_ist"]))

    # Date range
    ts_col = next((c for c in weather.columns if "timestamp" in c), None)
    if ts_col:
        checks.append(check_date_range(weather, "weather", ts_col))

    return checks


def validate_google_trends(trends: pd.DataFrame | None) -> list[Check]:
    checks: list[Check] = []

    if trends is None:
        checks.append(Check("Google Trends file", WARNING, "google_trends_cleaned.csv not found"))
        return checks

    checks.append(Check("Google Trends file loaded", PASS, f"{len(trends):,} rows"))

    # Keyword coverage
    kw_col = next((c for c in trends.columns if "keyword" in c or "term" in c), None)
    if kw_col:
        n_keywords = trends[kw_col].nunique()
        checks.append(Check(
            "Google Trends keyword coverage", PASS if n_keywords > 0 else FAIL,
            f"{n_keywords} unique keywords"
        ))
    else:
        checks.append(Check("Google Trends keyword column", WARNING, "keyword column not found"))

    # Date range
    ws_col = "week_start" if "week_start" in trends.columns else None
    if ws_col:
        checks.append(check_date_range(trends, "google_trends", ws_col))
    else:
        checks.append(Check("Google Trends date range", WARNING, "week_start column missing"))

    # Geography warning
    geo_col = next((c for c in trends.columns if "geo" in c or "region" in c), None)
    if geo_col:
        geos = trends[geo_col].dropna().unique().tolist()
        checks.append(Check(
            "Google Trends geography", WARNING if len(geos) > 1 else PASS,
            f"Geographies present: {geos[:5]}"
        ))
    else:
        checks.append(Check(
            "Google Trends geography", WARNING,
            "No geography column; confirm data is scoped to India/Karnataka"
        ))

    # Missing interest_value
    if "interest_value" in trends.columns:
        n_miss = int(trends["interest_value"].isna().sum())
        checks.append(Check(
            "Google Trends interest_value completeness",
            PASS if n_miss == 0 else WARNING,
            f"{n_miss} missing values"
        ))

    # Duplicate PKs
    pk = [c for c in ["keyword", "week_start", "geo"] if c in trends.columns]
    if pk:
        checks.append(check_duplicate_pks(trends, "google_trends", pk))

    return checks


def validate_gdelt(gdelt: pd.DataFrame | None) -> list[Check]:
    checks: list[Check] = []

    if gdelt is None:
        checks.append(Check("GDELT file", WARNING, "gdelt_articles_cleaned.csv not found"))
        return checks

    checks.append(Check("GDELT file loaded", PASS, f"{len(gdelt):,} rows"))

    # Article count
    checks.append(Check("GDELT article count", PASS, f"{len(gdelt):,} articles"))

    # Missing title
    if "missing_title_flag" in gdelt.columns:
        n = int(gdelt["missing_title_flag"].sum())
        checks.append(Check(
            "GDELT missing titles", PASS if n == 0 else WARNING, f"{n} articles missing title"
        ))
    elif "title" in gdelt.columns:
        n = int(gdelt["title"].isna().sum())
        checks.append(Check(
            "GDELT missing titles", PASS if n == 0 else WARNING, f"{n} articles missing title"
        ))

    # Missing URL
    if "missing_url_flag" in gdelt.columns:
        n = int(gdelt["missing_url_flag"].sum())
        checks.append(Check(
            "GDELT missing URLs", PASS if n == 0 else FAIL, f"{n} articles missing URL"
        ))
    elif "url" in gdelt.columns:
        n = int(gdelt["url"].isna().sum())
        checks.append(Check(
            "GDELT missing URLs", PASS if n == 0 else FAIL, f"{n} articles missing URL"
        ))

    # Duplicate URLs
    if "url" in gdelt.columns:
        n_dupes = int(gdelt["url"].duplicated().sum())
        checks.append(Check(
            "GDELT duplicate URLs", PASS if n_dupes == 0 else FAIL,
            f"{n_dupes} duplicate URLs"
        ))
    else:
        checks.append(Check("GDELT url column", WARNING, "url column not found"))

    # Query coverage — check raw GDELT directory for query slugs
    gdelt_raw = RAW_DIR / "gdelt"
    if gdelt_raw.exists():
        present_slugs = {f.stem.replace("gdelt_", "") for f in gdelt_raw.glob("gdelt_*.json")}
        expected_slugs = {
            q.lower().replace(" ", "_") for q in GDELT_QUERIES
        }
        missing = expected_slugs - present_slugs
        status = PASS if not missing else WARNING
        checks.append(Check(
            "GDELT query coverage", status,
            f"{len(present_slugs)}/{len(expected_slugs)} query files present"
            + (f"; missing: {list(missing)[:3]}" if missing else "")
        ))
    else:
        checks.append(Check("GDELT query coverage", WARNING, "raw/gdelt directory not found"))

    # Duplicate PK
    pk = [c for c in ["url"] if c in gdelt.columns]
    if pk:
        checks.append(check_duplicate_pks(gdelt, "gdelt", pk))

    # Date range
    ts_col = next((c for c in gdelt.columns if "publish" in c or "date" in c), None)
    if ts_col:
        checks.append(check_date_range(gdelt, "gdelt", ts_col, "2022-01-01", "2026-11-21"))

    return checks


def validate_festival_calendar(cal: pd.DataFrame | None) -> list[Check]:
    checks: list[Check] = []

    if cal is None:
        checks.append(Check("Festival calendar", WARNING, "festival_calendar.csv not found"))
        return checks

    checks.append(Check("Festival calendar loaded", PASS, f"{len(cal):,} events"))

    # Unverified events
    status_col = "validation_status" if "validation_status" in cal.columns else None
    if status_col:
        n_fail = int((cal[status_col].astype(str).str.startswith("FAIL")).sum())
        checks.append(Check(
            "Festival calendar validation_status", PASS if n_fail == 0 else WARNING,
            f"{n_fail} events with FAIL status"
        ))

    # Source URLs present
    url_col = next((c for c in cal.columns if "source" in c and "url" in c), None)
    if url_col:
        n_missing = int(cal[url_col].isna().sum())
        checks.append(Check(
            "Festival calendar source URLs", PASS if n_missing == 0 else WARNING,
            f"{n_missing} events missing source URL"
        ))
    else:
        checks.append(Check("Festival calendar source URL column", WARNING, "not found"))

    # Multi-day events
    start_col = next((c for c in cal.columns if "start" in c and "date" in c), None)
    end_col   = next((c for c in cal.columns if "end" in c   and "date" in c), None)
    if start_col and end_col:
        s = pd.to_datetime(cal[start_col], errors="coerce")
        e = pd.to_datetime(cal[end_col],   errors="coerce")
        n_multi = int(((e - s).dt.days > 0).sum())
        checks.append(Check(
            "Festival calendar multi-day events", PASS,
            f"{n_multi} multi-day events"
        ))

    # Duplicate event_id
    id_col = next((c for c in cal.columns if "event_id" in c), None)
    if id_col:
        checks.append(check_duplicate_pks(cal, "festival_calendar", [id_col]))

    return checks


def validate_referential_integrity(
    weather: pd.DataFrame | None,
    gdelt:   pd.DataFrame | None,
    cal:     pd.DataFrame | None,
) -> list[Check]:
    checks: list[Check] = []

    # Weather location_ids should be in known set
    if weather is not None and "location_id" in weather.columns:
        unknown = set(weather["location_id"].unique()) - set(LOCATION_IDS)
        checks.append(Check(
            "Weather location_ids valid", PASS if not unknown else FAIL,
            f"Unknown IDs: {unknown}" if unknown else "All location_ids valid"
        ))

    # GDELT domain should not be blank for articles with URLs
    if gdelt is not None and "domain" in gdelt.columns and "url" in gdelt.columns:
        has_url      = gdelt["url"].notna() & (gdelt["url"].astype(str).str.strip() != "")
        missing_dom  = gdelt["domain"].isna() | (gdelt["domain"].astype(str).str.strip() == "")
        n_bad = int((has_url & missing_dom).sum())
        checks.append(Check(
            "GDELT domain extracted from URL", PASS if n_bad == 0 else WARNING,
            f"{n_bad} rows with URL but no domain"
        ))

    return checks


# ---------------------------------------------------------------------------
# Collection log summary
# ---------------------------------------------------------------------------

def build_collection_log() -> pd.DataFrame:
    """Read cleaning_log.json and build a tidy collection log DataFrame."""
    log_path = PROCESSED_DIR / "cleaning_log.json"
    if not log_path.exists():
        logger.warning("cleaning_log.json not found.")
        return pd.DataFrame()
    with open(log_path, encoding="utf-8") as fh:
        log = json.load(fh)
    rows = []
    for src, stats in log.items():
        if src.startswith("_"):
            continue
        rows.append({
            "source": src,
            "records_in": stats.get("records_in", 0),
            "records_out": stats.get("records_out", 0),
            "records_flagged": stats.get("records_flagged", 0),
            "records_duplicated": stats.get("records_duplicated", 0),
            "issues_count": len(stats.get("issues_found", [])),
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Source register
# ---------------------------------------------------------------------------

SOURCE_REGISTER_ROWS = [
    {
        "source_name": "Open-Meteo Historical Weather",
        "source_url": "https://archive-api.open-meteo.com/v1/archive",
        "license": "CC BY 4.0",
        "access_restrictions": "None (free API, no key required)",
        "date_range": "2022-01-01 to 2024-12-31",
        "geo_scope": "6 Bengaluru locations (central, hebbal, whitefield, silk_board, yeshwanthpur, kengeri)",
        "record_count": "TBD after collection",
        "collection_status": "automated via scripts/02_collect_weather.py",
        "limitations": "Representative grid points, not official WMO stations; possible NWP model biases",
    },
    {
        "source_name": "Google Trends",
        "source_url": "https://trends.google.com/trends/",
        "license": "Google Terms of Service (non-commercial research)",
        "access_restrictions": "Manual export (pytrends unofficial API); rate-limited",
        "date_range": "2022-01-01 to 2024-12-31 (weekly)",
        "geo_scope": "India (IN) / Karnataka (IN-KA)",
        "record_count": "TBD after collection",
        "collection_status": "semi-automated via scripts/04_collect_google_trends.py",
        "limitations": "Relative index (0-100); data normalised per query; no absolute volume; unofficial API may break",
    },
    {
        "source_name": "GDELT DOC API v2",
        "source_url": "https://api.gdeltproject.org/api/v2/doc/doc",
        "license": "GDELT Open License (open research use)",
        "access_restrictions": "None (public API); 250 records/query; rolling ~3-month window",
        "date_range": "2026-08-01 to 2026-11-21 (approx collection window)",
        "geo_scope": "Global (filtered to Bengaluru/Bangalore queries)",
        "record_count": "TBD after collection",
        "collection_status": "automated via scripts/03_collect_gdelt.py",
        "limitations": "Limited to recent 3-month window; 250 records per query; article text not retrieved; may miss local-language sources",
    },
    {
        "source_name": "Festival Calendar",
        "source_url": "data/processed/festival_calendar.csv",
        "license": "Manually curated / public domain",
        "access_restrictions": "None",
        "date_range": "2022-01-01 to 2024-12-31",
        "geo_scope": "Karnataka / India national holidays",
        "record_count": "TBD",
        "collection_status": "manually curated via scripts/05_build_festival_calendar.py",
        "limitations": "May miss regional / unofficial observances; dates may shift by community",
    },
]


# ---------------------------------------------------------------------------
# Markdown report builder
# ---------------------------------------------------------------------------

def _status_badge(status: str) -> str:
    badges = {PASS: "✅ PASS", FAIL: "❌ FAIL", WARNING: "⚠️ WARNING"}
    return badges.get(status, status)


def build_markdown_report(
    all_checks: dict[str, list[Check]],
    row_counts: list[dict],
    missingness: list[dict],
    collection_log: pd.DataFrame,
) -> str:
    now = datetime.now(tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines: list[str] = []

    lines.append("# Bengaluru Festival Demand — Data Quality Report")
    lines.append(f"\n_Generated: {now}_\n")

    # Executive summary
    total_checks = sum(len(v) for v in all_checks.values())
    n_pass    = sum(c.status == PASS    for v in all_checks.values() for c in v)
    n_fail    = sum(c.status == FAIL    for v in all_checks.values() for c in v)
    n_warning = sum(c.status == WARNING for v in all_checks.values() for c in v)

    overall = PASS if n_fail == 0 and n_warning == 0 else (FAIL if n_fail > 0 else WARNING)
    lines.append("## Executive Summary\n")
    lines.append(f"**Overall status:** {_status_badge(overall)}\n")
    lines.append(f"| Total checks | PASS | FAIL | WARNING |")
    lines.append(f"|---|---|---|---|")
    lines.append(f"| {total_checks} | {n_pass} | {n_fail} | {n_warning} |\n")

    # Row counts
    lines.append("## Table Row Counts\n")
    lines.append("| Table | Row Count | Available |")
    lines.append("|---|---|---|")
    for r in row_counts:
        lines.append(f"| {r['table']} | {r['row_count']:,} | {'Yes' if r['available'] else 'No'} |")
    lines.append("")

    # Per-source sections
    section_order = ["weather", "google_trends", "gdelt", "festival_calendar", "referential_integrity"]
    section_labels = {
        "weather": "Weather",
        "google_trends": "Google Trends",
        "gdelt": "GDELT Articles",
        "festival_calendar": "Festival Calendar",
        "referential_integrity": "Referential Integrity",
    }

    for key in section_order:
        checks = all_checks.get(key, [])
        label  = section_labels.get(key, key)
        lines.append(f"## {label}\n")
        if not checks:
            lines.append("_No checks performed._\n")
            continue
        lines.append("| Check | Status | Detail |")
        lines.append("|---|---|---|")
        for c in checks:
            lines.append(f"| {c.name} | {_status_badge(c.status)} | {c.detail} |")
        lines.append("")

    # Missingness summary (top offenders)
    lines.append("## Missingness Summary (Top 20 by null %)\n")
    if missingness:
        sorted_miss = sorted(missingness, key=lambda r: r["null_pct"], reverse=True)[:20]
        lines.append("| Table | Column | Null Count | Null % |")
        lines.append("|---|---|---|---|")
        for r in sorted_miss:
            lines.append(
                f"| {r['table']} | {r['column']} | {r['null_count']:,} | {r['null_pct']}% |"
            )
        lines.append("")
    else:
        lines.append("_No missingness data._\n")

    # Collection log
    if not collection_log.empty:
        lines.append("## Cleaning / Collection Log\n")
        lines.append("| Source | In | Out | Flagged | Duplicated | Issues |")
        lines.append("|---|---|---|---|---|---|")
        for _, row in collection_log.iterrows():
            lines.append(
                f"| {row['source']} | {row['records_in']:,} | {row['records_out']:,} "
                f"| {row['records_flagged']:,} | {row['records_duplicated']:,} "
                f"| {row['issues_count']} |"
            )
        lines.append("")

    # Recommendations
    lines.append("## Recommendations\n")
    recs: list[str] = []
    if n_fail > 0:
        recs.append(
            f"**{n_fail} FAIL checks require immediate attention** — "
            "review rejected_records.csv for details."
        )
    if n_warning > 0:
        recs.append(
            f"**{n_warning} WARNING checks** — investigate before modelling; "
            "may indicate data gaps or collection issues."
        )
    recs += [
        "Re-run `02_collect_weather.py` for any location with >5% gap in hourly coverage.",
        "Verify Google Trends data is scoped to India/Karnataka only.",
        "GDELT data covers only the recent ~3-month API window; supplement with NewsAPI or Common Crawl for historical coverage.",
        "Festival calendar should be reviewed annually for date accuracy.",
        "Re-run `06_clean_all_data.py` after any raw data refresh before modelling.",
    ]
    for i, rec in enumerate(recs, 1):
        lines.append(f"{i}. {rec}")
    lines.append("")

    lines.append("---")
    lines.append("_End of report_")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    logger.info("=" * 60)
    logger.info("Starting data quality validation pipeline")
    logger.info("=" * 60)

    # --- Load processed files ---
    weather = _load(PROCESSED_DIR / "weather_cleaned.csv",       "weather_cleaned")
    trends  = _load(PROCESSED_DIR / "google_trends_cleaned.csv", "google_trends_cleaned")
    gdelt   = _load(PROCESSED_DIR / "gdelt_articles_cleaned.csv","gdelt_articles_cleaned")
    cal     = _load(PROCESSED_DIR / "festival_calendar.csv",     "festival_calendar")

    tables: dict[str, pd.DataFrame | None] = {
        "weather":          weather,
        "google_trends":    trends,
        "gdelt":            gdelt,
        "festival_calendar": cal,
    }

    # --- Row counts ---
    row_counts = check_row_counts(tables)
    rc_df = pd.DataFrame(row_counts)
    rc_path = REPORTS_DIR / "table_row_counts.csv"
    rc_df.to_csv(rc_path, index=False)
    logger.info("Row counts → %s", rc_path)

    # --- Missingness ---
    missingness = check_missingness(tables)
    miss_df = pd.DataFrame(missingness)
    miss_path = REPORTS_DIR / "missingness_report.csv"
    miss_df.to_csv(miss_path, index=False)
    logger.info("Missingness report → %s", miss_path)

    # --- Source-specific validation ---
    all_checks: dict[str, list[Check]] = {}
    all_checks["weather"]            = validate_weather(weather)
    all_checks["google_trends"]      = validate_google_trends(trends)
    all_checks["gdelt"]              = validate_gdelt(gdelt)
    all_checks["festival_calendar"]  = validate_festival_calendar(cal)
    all_checks["referential_integrity"] = validate_referential_integrity(weather, gdelt, cal)

    # --- Rejected records ---
    rejected_sources = {
        "weather": (
            weather,
            "data_quality_flag",
            "data_quality_flag=1 (suspicious values or duplicate)",
        ),
        "gdelt": (
            gdelt,
            "missing_url_flag",
            "missing_url_flag=1",
        ),
    }
    rejected = collect_rejected_records(rejected_sources)
    rej_path = REPORTS_DIR / "rejected_records.csv"
    rejected.to_csv(rej_path, index=False)
    logger.info("Rejected records → %s (%d rows)", rej_path, len(rejected))

    # --- Collection log ---
    clog = build_collection_log()
    clog_path = REPORTS_DIR / "collection_log.csv"
    if not clog.empty:
        clog.to_csv(clog_path, index=False)
        logger.info("Collection log → %s", clog_path)
    else:
        pd.DataFrame().to_csv(clog_path, index=False)

    # --- Markdown quality report ---
    report_md = build_markdown_report(all_checks, row_counts, missingness, clog)
    report_path = REPORTS_DIR / "data_quality_report.md"
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write(report_md)
    logger.info("Quality report → %s", report_path)

    # --- Source register ---
    sr_df = pd.DataFrame(SOURCE_REGISTER_ROWS)
    # Update record counts from loaded tables
    count_map = {
        "Open-Meteo Historical Weather": len(weather) if weather is not None else 0,
        "Google Trends":                 len(trends)  if trends  is not None else 0,
        "GDELT DOC API v2":              len(gdelt)   if gdelt   is not None else 0,
        "Festival Calendar":             len(cal)     if cal     is not None else 0,
    }
    sr_df["record_count"] = sr_df["source_name"].map(count_map).fillna(0).astype(int).astype(str)
    sr_path = REPORTS_DIR / "source_register.csv"
    sr_df.to_csv(sr_path, index=False)
    logger.info("Source register → %s", sr_path)

    # --- Print terminal summary ---
    print("\n" + "=" * 70)
    print("VALIDATION SUMMARY")
    print("=" * 70)
    all_flat = [c for v in all_checks.values() for c in v]
    n_pass    = sum(c.status == PASS    for c in all_flat)
    n_fail    = sum(c.status == FAIL    for c in all_flat)
    n_warning = sum(c.status == WARNING for c in all_flat)
    print(f"Total checks: {len(all_flat)}  PASS: {n_pass}  FAIL: {n_fail}  WARNING: {n_warning}")
    print("-" * 70)
    for section, checks in all_checks.items():
        for c in checks:
            badge = {"PASS": "✓", "FAIL": "✗", "WARNING": "⚠"}.get(c.status, "?")
            print(f"  [{badge}] {c.name}: {c.detail}")
    print("=" * 70)
    print(f"\nReports written to: {REPORTS_DIR}")
    print(f"  {rc_path.name}")
    print(f"  {miss_path.name}")
    print(f"  {rej_path.name}")
    print(f"  {clog_path.name}")
    print(f"  {report_path.name}")
    print(f"  {sr_path.name}")

    if n_fail > 0:
        logger.error("%d FAIL checks found — review data_quality_report.md", n_fail)
        sys.exit(1)


if __name__ == "__main__":
    main()
