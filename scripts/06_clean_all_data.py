"""
06_clean_all_data.py
====================
Master data cleaning and standardisation script for the Bengaluru Festival
Demand project.

Sources handled
---------------
1. Weather          – data/staging/weather_flat_{location_id}.csv  (6 locations)
2. Google Trends    – data/staging/google_trends_standardized.csv
3. GDELT articles   – data/staging/gdelt_articles.csv
4. Festival calendar– data/processed/festival_calendar.csv

Outputs
-------
data/processed/weather_cleaned.csv
data/processed/google_trends_cleaned.csv
data/processed/gdelt_articles_cleaned.csv
data/processed/festival_calendar.csv          (validation_status column added)
data/processed/cleaning_log.json
"""

from __future__ import annotations

import json
import logging
import re
import sys
import urllib.parse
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
import pytz

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
STAGING_DIR  = PROJECT_ROOT / "data" / "staging"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
LOG_DIR      = PROJECT_ROOT / "logs"

LOCATION_IDS = [
    "central", "hebbal", "whitefield",
    "silk_board", "yeshwanthpur", "kengeri",
]

IST = pytz.timezone("Asia/Kolkata")

FESTIVAL_DEMAND_KEYWORDS = [
    "diwali", "dasara", "ganesh", "chaturthi", "durga", "puja", "ugadi",
    "sankranti", "christmas", "eid", "navratri", "holi", "independence",
    "republic", "festival", "celebration", "shopping", "traffic", "demand",
    "travel", "holiday", "long weekend", "market", "sale", "offer",
    "bengaluru", "bangalore", "karnataka",
]

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s – %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "cleaning.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("06_clean_all_data")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def to_snake_case(name: str) -> str:
    """Convert column name to snake_case."""
    s = re.sub(r"[\s\-]+", "_", name.strip())
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", s)
    s = re.sub(r"([a-z\d])([A-Z])", r"\1_\2", s)
    return s.lower()


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Rename all columns to snake_case."""
    df.columns = [to_snake_case(c) for c in df.columns]
    return df


def extract_domain(url: str) -> str:
    """Extract netloc from a URL string."""
    try:
        parsed = urllib.parse.urlparse(str(url))
        return parsed.netloc or ""
    except Exception:
        return ""


def _safe_to_float(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def _safe_to_int(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").astype("Int64")


# ---------------------------------------------------------------------------
# 1. Weather cleaning
# ---------------------------------------------------------------------------

def clean_weather() -> dict[str, Any]:
    """Clean all 6 weather location files and merge into one CSV."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    frames: list[pd.DataFrame] = []
    total_in = 0
    total_flagged = 0
    total_dupes = 0
    issues: list[str] = []

    for loc in LOCATION_IDS:
        src = STAGING_DIR / f"weather_flat_{loc}.csv"
        if not src.exists():
            msg = f"Weather staging file missing: {src}"
            logger.warning(msg)
            issues.append(msg)
            continue

        logger.info("Loading weather data for %s …", loc)
        df = pd.read_csv(src, low_memory=False)
        total_in += len(df)

        # --- Normalise column names ---
        df = normalize_columns(df)

        # --- Ensure location_id column ---
        if "location_id" not in df.columns:
            df.insert(0, "location_id", loc)

        # --- Timestamp → IST datetime ---
        # Open-Meteo returns timestamps in chosen timezone already
        ts_col = next(
            (c for c in df.columns if "time" in c or "timestamp" in c), None
        )
        if ts_col is None:
            msg = f"[{loc}] No timestamp column found; skipping."
            logger.error(msg)
            issues.append(msg)
            continue

        df.rename(columns={ts_col: "timestamp_raw"}, inplace=True)

        try:
            df["timestamp_ist"] = pd.to_datetime(
                df["timestamp_raw"], utc=False, errors="coerce"
            )
            # If tz-naive assume already IST
            if df["timestamp_ist"].dt.tz is None:
                df["timestamp_ist"] = df["timestamp_ist"].dt.tz_localize(
                    IST, ambiguous="NaT", nonexistent="NaT"
                )
            else:
                df["timestamp_ist"] = df["timestamp_ist"].dt.tz_convert(IST)
        except Exception as exc:
            msg = f"[{loc}] Timestamp parse error: {exc}"
            logger.error(msg)
            issues.append(msg)
            df["timestamp_ist"] = pd.NaT

        # --- Cast numeric dtypes ---
        temp_col     = next((c for c in df.columns if "temperature" in c), None)
        humidity_col = next((c for c in df.columns if "humidity" in c), None)
        precip_col   = next((c for c in df.columns if "precipitation" in c or "precip" in c), None)
        wind_col     = next((c for c in df.columns if "wind_speed" in c or "wind" in c), None)
        code_col     = next((c for c in df.columns if "weather_code" in c or "code" in c), None)

        rename_map: dict[str, str] = {}
        if temp_col     and temp_col     != "temperature_2m":   rename_map[temp_col]     = "temperature_2m"
        if humidity_col and humidity_col != "relative_humidity_2m": rename_map[humidity_col] = "relative_humidity_2m"
        if precip_col   and precip_col   != "precipitation":    rename_map[precip_col]   = "precipitation"
        if wind_col     and wind_col     != "wind_speed_10m":   rename_map[wind_col]     = "wind_speed_10m"
        if code_col     and code_col     != "weather_code":     rename_map[code_col]     = "weather_code"
        if rename_map:
            df.rename(columns=rename_map, inplace=True)

        for col in ["temperature_2m", "relative_humidity_2m", "precipitation", "wind_speed_10m"]:
            if col in df.columns:
                df[col] = _safe_to_float(df[col])
            else:
                df[col] = np.nan

        if "weather_code" in df.columns:
            df["weather_code"] = _safe_to_int(df["weather_code"])
        else:
            df["weather_code"] = pd.NA

        # --- data_quality_flag ---
        flag = pd.Series(0, index=df.index, dtype=int)

        if "temperature_2m" in df.columns:
            bad_temp = (df["temperature_2m"] < -5) | (df["temperature_2m"] > 50)
            flag = flag.where(~bad_temp, 1)

        if "relative_humidity_2m" in df.columns:
            bad_hum = (df["relative_humidity_2m"] < 0) | (df["relative_humidity_2m"] > 100)
            flag = flag.where(~bad_hum, 1)

        if "precipitation" in df.columns:
            bad_precip = df["precipitation"] < 0
            flag = flag.where(~bad_precip, 1)

        if "wind_speed_10m" in df.columns:
            bad_wind = (df["wind_speed_10m"] < 0) | (df["wind_speed_10m"] > 200)
            flag = flag.where(~bad_wind, 1)

        df["data_quality_flag"] = flag
        loc_flagged = int(flag.sum())
        total_flagged += loc_flagged

        # --- Duplicate check on (location_id, timestamp_ist) ---
        dupe_mask = df.duplicated(subset=["location_id", "timestamp_ist"], keep="first")
        n_dupes = int(dupe_mask.sum())
        total_dupes += n_dupes
        if n_dupes:
            msg = f"[{loc}] {n_dupes} duplicate (location_id, timestamp_ist) rows; marking with data_quality_flag=1 (kept, not dropped)."
            logger.warning(msg)
            issues.append(msg)
            df.loc[dupe_mask, "data_quality_flag"] = 1

        logger.info(
            "[%s] rows=%d flagged=%d dupes=%d", loc, len(df), loc_flagged, n_dupes
        )
        frames.append(df)

    if not frames:
        logger.error("No weather data loaded at all.")
        return {
            "records_in": total_in,
            "records_out": 0,
            "records_flagged": total_flagged,
            "records_duplicated": total_dupes,
            "issues_found": issues,
        }

    combined = pd.concat(frames, ignore_index=True)
    out_path = PROCESSED_DIR / "weather_cleaned.csv"
    combined.to_csv(out_path, index=False)
    logger.info("Weather cleaned → %s (%d rows)", out_path, len(combined))

    return {
        "records_in": total_in,
        "records_out": len(combined),
        "records_flagged": total_flagged,
        "records_duplicated": total_dupes,
        "issues_found": issues,
    }


# ---------------------------------------------------------------------------
# 2. Google Trends cleaning
# ---------------------------------------------------------------------------

def clean_google_trends() -> dict[str, Any]:
    """Clean google_trends_standardized.csv."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    src = STAGING_DIR / "google_trends_standardized.csv"
    issues: list[str] = []

    if not src.exists():
        msg = f"Google Trends staging file not found: {src}"
        logger.warning(msg)
        return {
            "records_in": 0,
            "records_out": 0,
            "records_flagged": 0,
            "records_duplicated": 0,
            "issues_found": [msg],
        }

    df = pd.read_csv(src, low_memory=False)
    records_in = len(df)
    df = normalize_columns(df)

    # --- week_start validation ---
    ws_col = next(
        (c for c in df.columns if "week_start" in c or "week" in c), None
    )
    if ws_col is None:
        msg = "week_start column not found in Google Trends data."
        logger.error(msg)
        issues.append(msg)
        ws_col = "week_start"
        df[ws_col] = pd.NaT

    df.rename(columns={ws_col: "week_start"}, inplace=True)
    df["week_start"] = pd.to_datetime(df["week_start"], errors="coerce")

    # Correct week_start to nearest Monday
    not_monday = df["week_start"].notna() & (df["week_start"].dt.dayofweek != 0)
    n_corrected = int(not_monday.sum())
    if n_corrected:
        msg = f"Corrected {n_corrected} week_start values to Monday."
        logger.warning(msg)
        issues.append(msg)
        # Roll back to Monday
        df.loc[not_monday, "week_start"] = df.loc[not_monday, "week_start"] - pd.to_timedelta(
            df.loc[not_monday, "week_start"].dt.dayofweek, unit="d"
        )

    # week_end = week_start + 6 days
    df["week_end"] = df["week_start"] + pd.Timedelta(days=6)

    # --- interest_value ---
    iv_col = next((c for c in df.columns if "interest" in c or "value" in c), None)
    if iv_col and iv_col != "interest_value":
        df.rename(columns={iv_col: "interest_value"}, inplace=True)
    if "interest_value" not in df.columns:
        df["interest_value"] = np.nan
        issues.append("interest_value column not found; set to NaN.")

    df["interest_value"] = _safe_to_float(df["interest_value"])

    # <1 → 0.5 (below threshold encoding)
    sub_one = df["interest_value"].notna() & (df["interest_value"] < 1)
    df.loc[sub_one, "interest_value"] = 0.5

    # Flag blank/NaN
    df["interest_missing_flag"] = df["interest_value"].isna().astype(int)
    n_missing = int(df["interest_missing_flag"].sum())
    if n_missing:
        issues.append(f"{n_missing} rows with missing interest_value flagged.")

    records_flagged = n_missing

    # --- Remove exact duplicates ---
    before = len(df)
    df.drop_duplicates(inplace=True)
    records_duplicated = before - len(df)
    if records_duplicated:
        logger.info("Removed %d exact duplicate Trends rows.", records_duplicated)

    out_path = PROCESSED_DIR / "google_trends_cleaned.csv"
    df.to_csv(out_path, index=False)
    logger.info("Google Trends cleaned → %s (%d rows)", out_path, len(df))

    return {
        "records_in": records_in,
        "records_out": len(df),
        "records_flagged": records_flagged,
        "records_duplicated": records_duplicated,
        "issues_found": issues,
    }


# ---------------------------------------------------------------------------
# 3. GDELT cleaning
# ---------------------------------------------------------------------------

def clean_gdelt() -> dict[str, Any]:
    """Clean gdelt_articles.csv."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    src = STAGING_DIR / "gdelt_articles.csv"
    issues: list[str] = []

    if not src.exists():
        msg = f"GDELT staging file not found: {src}"
        logger.warning(msg)
        return {
            "records_in": 0,
            "records_out": 0,
            "records_flagged": 0,
            "records_duplicated": 0,
            "issues_found": [msg],
        }

    df = pd.read_csv(src, low_memory=False)
    records_in = len(df)
    df = normalize_columns(df)

    # --- Standardise published_at to IST ---
    ts_col = next(
        (c for c in df.columns if "publish" in c or "date" in c or "time" in c), None
    )
    if ts_col and ts_col != "published_at":
        df.rename(columns={ts_col: "published_at"}, inplace=True)
    if "published_at" not in df.columns:
        df["published_at"] = pd.NaT
        issues.append("published_at column not found; set to NaT.")

    def parse_published_at(val: Any) -> pd.Timestamp:
        if pd.isna(val) or str(val).strip() == "":
            return pd.NaT
        try:
            ts = pd.to_datetime(str(val), utc=True, errors="coerce")
            if pd.isna(ts):
                # Try without utc inference
                ts = pd.to_datetime(str(val), errors="coerce")
                if not pd.isna(ts) and ts.tzinfo is None:
                    ts = ts.tz_localize("UTC")
            return ts.tz_convert(IST) if not pd.isna(ts) else pd.NaT
        except Exception:
            return pd.NaT

    df["published_at"] = df["published_at"].apply(parse_published_at)
    n_bad_ts = int(df["published_at"].isna().sum())
    if n_bad_ts:
        issues.append(f"{n_bad_ts} rows with unparseable published_at.")

    # --- Normalise domain ---
    url_col = next((c for c in df.columns if c == "url"), None)
    if "domain" not in df.columns:
        df["domain"] = ""
        if url_col:
            df["domain"] = df[url_col].apply(
                lambda u: extract_domain(u) if pd.notna(u) else ""
            )
    else:
        # Fill missing domain from URL
        missing_domain = df["domain"].isna() | (df["domain"].astype(str).str.strip() == "")
        if url_col and missing_domain.any():
            df.loc[missing_domain, "domain"] = df.loc[missing_domain, url_col].apply(
                lambda u: extract_domain(u) if pd.notna(u) else ""
            )

    # --- Relevance flag ---
    title_col = next((c for c in df.columns if c == "title"), None)

    def _has_keyword(text: Any) -> int:
        if pd.isna(text):
            return 0
        text_lower = str(text).lower()
        return int(any(kw in text_lower for kw in FESTIVAL_DEMAND_KEYWORDS))

    if title_col:
        df["relevance_flag"] = df[title_col].apply(_has_keyword)
    else:
        df["relevance_flag"] = 0
        issues.append("title column not found; relevance_flag set to 0 for all.")

    # --- Flag missing title / URL ---
    df["missing_title_flag"] = 0
    df["missing_url_flag"] = 0
    if title_col:
        df["missing_title_flag"] = (
            df[title_col].isna() | (df[title_col].astype(str).str.strip() == "")
        ).astype(int)
        n_mt = int(df["missing_title_flag"].sum())
        if n_mt:
            issues.append(f"{n_mt} rows missing title.")

    if url_col:
        df["missing_url_flag"] = (
            df[url_col].isna() | (df[url_col].astype(str).str.strip() == "")
        ).astype(int)
        n_mu = int(df["missing_url_flag"].sum())
        if n_mu:
            issues.append(f"{n_mu} rows missing URL.")

    records_flagged = int(
        (df["missing_title_flag"] | df["missing_url_flag"]).sum()
    )

    # --- Deduplicate by URL ---
    before = len(df)
    if url_col:
        df.drop_duplicates(subset=[url_col], keep="first", inplace=True)
    else:
        df.drop_duplicates(inplace=True)
    records_duplicated = before - len(df)
    if records_duplicated:
        logger.info("Removed %d duplicate GDELT rows (by URL).", records_duplicated)

    out_path = PROCESSED_DIR / "gdelt_articles_cleaned.csv"
    df.to_csv(out_path, index=False)
    logger.info("GDELT cleaned → %s (%d rows)", out_path, len(df))

    return {
        "records_in": records_in,
        "records_out": len(df),
        "records_flagged": records_flagged,
        "records_duplicated": records_duplicated,
        "issues_found": issues,
    }


# ---------------------------------------------------------------------------
# 4. Festival calendar cleaning
# ---------------------------------------------------------------------------

def clean_festival_calendar() -> dict[str, Any]:
    """Add validation_status column to festival_calendar.csv."""
    src = PROCESSED_DIR / "festival_calendar.csv"
    issues: list[str] = []

    if not src.exists():
        msg = f"Festival calendar not found: {src}"
        logger.warning(msg)
        return {
            "records_in": 0,
            "records_out": 0,
            "records_flagged": 0,
            "records_duplicated": 0,
            "issues_found": [msg],
        }

    df = pd.read_csv(src, low_memory=False)
    records_in = len(df)
    df = normalize_columns(df)

    validation_status: list[str] = []

    # Date format validation
    date_cols = [c for c in df.columns if "date" in c or "start" in c or "end" in c]
    for dc in date_cols:
        parsed = pd.to_datetime(df[dc], errors="coerce")
        n_bad = int(parsed.isna().sum())
        if n_bad:
            issues.append(f"Festival calendar: {n_bad} invalid dates in '{dc}'.")

    # Duplicate event_id check
    id_col = next((c for c in df.columns if "event_id" in c or "id" == c), None)
    records_duplicated = 0
    if id_col:
        dupes = df[id_col].dropna().duplicated()
        records_duplicated = int(dupes.sum())
        if records_duplicated:
            issues.append(f"Festival calendar: {records_duplicated} duplicate event_ids.")

    # Build per-row validation_status
    for idx, row in df.iterrows():
        statuses = []
        for dc in date_cols:
            val = row.get(dc)
            if pd.isna(pd.to_datetime(val, errors="coerce")):
                statuses.append(f"bad_date_{dc}")
        if id_col and pd.notna(row.get(id_col)):
            if df[id_col].tolist().count(row[id_col]) > 1:
                statuses.append("duplicate_event_id")
        validation_status.append("FAIL: " + "; ".join(statuses) if statuses else "PASS")

    df["validation_status"] = validation_status
    records_flagged = sum(1 for s in validation_status if s.startswith("FAIL"))

    df.to_csv(src, index=False)
    logger.info("Festival calendar validated → %s (%d rows, %d flagged)", src, len(df), records_flagged)

    return {
        "records_in": records_in,
        "records_out": len(df),
        "records_flagged": records_flagged,
        "records_duplicated": records_duplicated,
        "issues_found": issues,
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    logger.info("=" * 60)
    logger.info("Starting master data cleaning pipeline")
    logger.info("=" * 60)

    cleaning_log: dict[str, Any] = {}

    # Run all cleaners
    cleaning_log["weather"] = clean_weather()
    cleaning_log["google_trends"] = clean_google_trends()
    cleaning_log["gdelt"] = clean_gdelt()
    cleaning_log["festival_calendar"] = clean_festival_calendar()

    # Add run metadata
    cleaning_log["_meta"] = {
        "run_timestamp": datetime.now(tz=timezone.utc).isoformat(),
        "script": "06_clean_all_data.py",
        "project": "Bengaluru Festival Demand",
    }

    # Write cleaning log
    log_path = PROCESSED_DIR / "cleaning_log.json"
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    with open(log_path, "w", encoding="utf-8") as fh:
        json.dump(cleaning_log, fh, indent=2, default=str)
    logger.info("Cleaning log written → %s", log_path)

    # Print summary table
    print("\n" + "=" * 60)
    print("CLEANING SUMMARY")
    print("=" * 60)
    fmt = "{:<22} {:>10} {:>10} {:>10} {:>12}"
    print(fmt.format("Source", "In", "Out", "Flagged", "Duplicated"))
    print("-" * 66)
    for src_name, stats in cleaning_log.items():
        if src_name.startswith("_"):
            continue
        print(fmt.format(
            src_name,
            stats.get("records_in", 0),
            stats.get("records_out", 0),
            stats.get("records_flagged", 0),
            stats.get("records_duplicated", 0),
        ))
    print("=" * 60)
    print(f"\nCleaning log: {log_path}")


if __name__ == "__main__":
    main()
