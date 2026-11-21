"""
02_collect_weather.py
=====================
Collect 3 years of hourly historical weather data from the Open-Meteo
free historical archive API for 6 representative Bengaluru coordinates.

NOTE: Coordinates are representative points chosen to give spatial
      coverage of the city. They are NOT official WMO/IMD weather
      stations and should not be cited as station data.

API: https://archive-api.open-meteo.com/v1/archive  (free, no key required)
License: Open-Meteo data is provided under CC BY 4.0
         https://creativecommons.org/licenses/by/4.0/
"""

import argparse
import json
import logging
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
    before_sleep_log,
)

# ---------------------------------------------------------------------------
# Project root is two levels up from this script (project/scripts/this.py)
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Directory layout
# ---------------------------------------------------------------------------
RAW_WEATHER_DIR = PROJECT_ROOT / "data" / "raw" / "weather"
STAGING_DIR = PROJECT_ROOT / "data" / "staging"
LOGS_DIR = PROJECT_ROOT / "logs"

for _d in (RAW_WEATHER_DIR, STAGING_DIR, LOGS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_FILE = LOGS_DIR / "weather_collection.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("weather_collector")

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
API_ENDPOINT = "https://archive-api.open-meteo.com/v1/archive"

LOCATIONS: dict[str, dict] = {
    "central": {
        "latitude": 12.9716,
        "longitude": 77.5946,
        "note": "Bengaluru city centre (representative point)",
    },
    "hebbal": {
        "latitude": 13.0350,
        "longitude": 77.5970,
        "note": "North Bengaluru / Hebbal area (representative point)",
    },
    "whitefield": {
        "latitude": 12.9698,
        "longitude": 77.7500,
        "note": "East Bengaluru / Whitefield IT corridor (representative point)",
    },
    "silk_board": {
        "latitude": 12.9170,
        "longitude": 77.6220,
        "note": "South-east Bengaluru / Silk Board junction (representative point)",
    },
    "yeshwanthpur": {
        "latitude": 13.0230,
        "longitude": 77.5500,
        "note": "North-west Bengaluru / Yeshwanthpur (representative point)",
    },
    "kengeri": {
        "latitude": 12.9080,
        "longitude": 77.4870,
        "note": "West Bengaluru / Kengeri (representative point)",
    },
}

HOURLY_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "rain",
    "wind_speed_10m",
    "weather_code",
]

TIMEZONE = "Asia/Kolkata"
DEFAULT_YEAR_START = 2022
DEFAULT_YEAR_END = 2024
REQUEST_TIMEOUT = 60  # seconds

# Hours we expect per year (non-leap vs leap)
_HOURS_PER_YEAR = {
    2022: 365 * 24,   # 8760
    2023: 365 * 24,   # 8760
    2024: 366 * 24,   # 8784  (2024 is a leap year)
}


# ---------------------------------------------------------------------------
# HTTP fetch with tenacity retry
# ---------------------------------------------------------------------------
@retry(
    retry=retry_if_exception_type((requests.RequestException, ValueError)),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=2, min=4, max=30),
    before_sleep=before_sleep_log(log, logging.WARNING),
    reraise=True,
)
def _fetch_year(location_id: str, loc: dict, year: int) -> dict:
    """Fetch one year of hourly data for a single location."""
    start_date = f"{year}-01-01"
    end_date = f"{year}-12-31"

    params = {
        "latitude": loc["latitude"],
        "longitude": loc["longitude"],
        "hourly": ",".join(HOURLY_VARIABLES),
        "timezone": TIMEZONE,
        "start_date": start_date,
        "end_date": end_date,
    }

    log.info("GET %s  location=%s  year=%d", API_ENDPOINT, location_id, year)
    resp = requests.get(API_ENDPOINT, params=params, timeout=REQUEST_TIMEOUT)

    # --- status check ---
    if resp.status_code != 200:
        msg = (
            f"HTTP {resp.status_code} for location={location_id} year={year}: "
            f"{resp.text[:200]}"
        )
        log.error(msg)
        raise ValueError(msg)

    data = resp.json()

    # --- schema check ---
    if "hourly" not in data:
        msg = f"Response missing 'hourly' key for location={location_id} year={year}"
        log.error(msg)
        raise ValueError(msg)

    return data


# ---------------------------------------------------------------------------
# Flatten hourly JSON → DataFrame
# ---------------------------------------------------------------------------
def _flatten_hourly(raw: dict, location_id: str, year: int) -> pd.DataFrame:
    """Convert the 'hourly' dict of parallel lists into a tidy DataFrame."""
    hourly = raw["hourly"]
    df = pd.DataFrame(hourly)

    # Rename the time column if present
    if "time" in df.columns:
        df = df.rename(columns={"time": "timestamp"})

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df.insert(0, "location_id", location_id)
    df.insert(1, "year", year)
    df.insert(2, "latitude", raw.get("latitude"))
    df.insert(3, "longitude", raw.get("longitude"))
    df.insert(4, "elevation_m", raw.get("elevation"))

    return df


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------
def _check_duplicate_timestamps(df: pd.DataFrame, location_id: str) -> None:
    dupes = df.duplicated(subset=["location_id", "timestamp"])
    n_dupes = dupes.sum()
    if n_dupes > 0:
        log.warning(
            "location=%s: %d duplicate location+timestamp rows detected",
            location_id,
            n_dupes,
        )
    else:
        log.info("location=%s: no duplicate timestamps (OK)", location_id)


def _check_hourly_count(df: pd.DataFrame, location_id: str, year: int) -> None:
    expected = _HOURS_PER_YEAR.get(year, 365 * 24)
    actual = len(df)
    if actual != expected:
        log.warning(
            "location=%s year=%d: expected %d hourly rows, got %d (diff=%d)",
            location_id,
            year,
            expected,
            actual,
            expected - actual,
        )
    else:
        log.info(
            "location=%s year=%d: row count OK (%d)", location_id, year, actual
        )


# ---------------------------------------------------------------------------
# Metadata builder
# ---------------------------------------------------------------------------
def _build_metadata(
    location_id: str,
    loc: dict,
    year_start: int,
    year_end: int,
    record_count: int,
    csv_path: Path,
) -> dict:
    return {
        "source": "Open-Meteo Historical Archive API",
        "endpoint": API_ENDPOINT,
        "coordinates": {
            "latitude": loc["latitude"],
            "longitude": loc["longitude"],
            "note": loc.get("note", ""),
        },
        "variables": HOURLY_VARIABLES,
        "date_range": {
            "start": f"{year_start}-01-01",
            "end": f"{year_end}-12-31",
        },
        "timezone": TIMEZONE,
        "collection_timestamp": datetime.now(timezone.utc).isoformat(),
        "record_count": record_count,
        "file_size_bytes": csv_path.stat().st_size if csv_path.exists() else None,
        "license": {
            "name": "Creative Commons Attribution 4.0 International (CC BY 4.0)",
            "url": "https://creativecommons.org/licenses/by/4.0/",
            "attribution": "Weather data by Open-Meteo.com",
        },
        "disclaimer": (
            "Coordinates are representative geographic points chosen for spatial "
            "coverage of Bengaluru. They are NOT official WMO or IMD weather "
            "stations. Data should be treated as approximate grid-model estimates."
        ),
    }


# ---------------------------------------------------------------------------
# Main collection logic
# ---------------------------------------------------------------------------
def collect_location(
    location_id: str, year_start: int, year_end: int
) -> tuple[pd.DataFrame | None, dict]:
    """Collect all years for one location; return (DataFrame, summary_dict)."""
    if location_id not in LOCATIONS:
        log.error("Unknown location_id: %s", location_id)
        return None, {"location_id": location_id, "status": "unknown_location"}

    loc = LOCATIONS[location_id]
    year_frames: list[pd.DataFrame] = []

    for year in range(year_start, year_end + 1):
        raw_path = RAW_WEATHER_DIR / f"{location_id}_{year}.json"

        # --- load from cache if already on disk ---
        if raw_path.exists():
            log.info("Cache hit: %s — loading from disk", raw_path.name)
            with raw_path.open("r", encoding="utf-8") as fh:
                raw = json.load(fh)
        else:
            try:
                raw = _fetch_year(location_id, loc, year)
            except Exception as exc:  # noqa: BLE001
                log.error(
                    "Failed to fetch location=%s year=%d after retries: %s",
                    location_id,
                    year,
                    exc,
                )
                continue  # never fabricate — skip this year

            # Save raw JSON
            with raw_path.open("w", encoding="utf-8") as fh:
                json.dump(raw, fh, ensure_ascii=False, indent=2)
            log.info("Saved raw JSON → %s", raw_path)

        # --- flatten ---
        df_year = _flatten_hourly(raw, location_id, year)
        _check_hourly_count(df_year, location_id, year)
        year_frames.append(df_year)

    if not year_frames:
        log.error("No data collected for location=%s", location_id)
        return None, {"location_id": location_id, "status": "no_data"}

    df_all = pd.concat(year_frames, ignore_index=True)
    _check_duplicate_timestamps(df_all, location_id)

    # --- save flattened CSV ---
    csv_path = STAGING_DIR / f"weather_flat_{location_id}.csv"
    df_all.to_csv(csv_path, index=False)
    log.info("Saved flat CSV → %s  (%d rows)", csv_path, len(df_all))

    # --- write metadata ---
    meta = _build_metadata(
        location_id, loc, year_start, year_end, len(df_all), csv_path
    )
    meta_path = RAW_WEATHER_DIR / f"metadata_{location_id}.json"
    with meta_path.open("w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)
    log.info("Saved metadata → %s", meta_path)

    # Build per-year missing hour counts for the summary
    missing_per_year: dict[int, int] = {}
    for yr_df in year_frames:
        yr = int(yr_df["year"].iloc[0])
        expected = _HOURS_PER_YEAR.get(yr, 365 * 24)
        missing_per_year[yr] = expected - len(yr_df)

    summary = {
        "location_id": location_id,
        "status": "ok",
        "total_rows": len(df_all),
        "date_min": str(df_all["timestamp"].min()),
        "date_max": str(df_all["timestamp"].max()),
        "missing_hours_per_year": missing_per_year,
        "total_missing_hours": sum(missing_per_year.values()),
    }
    return df_all, summary


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Collect hourly historical weather data from Open-Meteo for "
            "representative Bengaluru coordinates."
        )
    )
    parser.add_argument(
        "--location",
        nargs="+",
        choices=list(LOCATIONS.keys()) + ["all"],
        default=["all"],
        help=(
            "One or more location IDs to collect, or 'all' (default). "
            f"Available: {', '.join(LOCATIONS)}"
        ),
    )
    parser.add_argument(
        "--year-start",
        type=int,
        default=DEFAULT_YEAR_START,
        help=f"First year to collect (default: {DEFAULT_YEAR_START})",
    )
    parser.add_argument(
        "--year-end",
        type=int,
        default=DEFAULT_YEAR_END,
        help=f"Last year to collect (default: {DEFAULT_YEAR_END})",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.year_start > args.year_end:
        log.error("--year-start (%d) must be <= --year-end (%d)", args.year_start, args.year_end)
        sys.exit(1)

    target_locations: list[str]
    if "all" in args.location:
        target_locations = list(LOCATIONS.keys())
    else:
        target_locations = args.location

    log.info(
        "Starting collection: locations=%s  years=%d–%d",
        target_locations,
        args.year_start,
        args.year_end,
    )

    all_summaries: list[dict] = []
    total_rows = 0
    global_min_ts: pd.Timestamp | None = None
    global_max_ts: pd.Timestamp | None = None

    for loc_id in target_locations:
        df, summary = collect_location(loc_id, args.year_start, args.year_end)
        all_summaries.append(summary)

        if df is not None:
            total_rows += summary["total_rows"]
            ts_min = pd.Timestamp(summary["date_min"])
            ts_max = pd.Timestamp(summary["date_max"])
            if global_min_ts is None or ts_min < global_min_ts:
                global_min_ts = ts_min
            if global_max_ts is None or ts_max > global_max_ts:
                global_max_ts = ts_max

    # -------------------------------------------------------------------
    # Print summary
    # -------------------------------------------------------------------
    print("\n" + "=" * 70)
    print("  WEATHER COLLECTION SUMMARY")
    print("=" * 70)
    ok_locs = [s["location_id"] for s in all_summaries if s.get("status") == "ok"]
    fail_locs = [
        s["location_id"] for s in all_summaries if s.get("status") != "ok"
    ]
    print(f"  Locations collected OK : {len(ok_locs)}  {ok_locs}")
    if fail_locs:
        print(f"  Locations FAILED       : {len(fail_locs)}  {fail_locs}")
    print(f"  Total rows             : {total_rows:,}")
    if global_min_ts and global_max_ts:
        print(f"  Date range             : {global_min_ts}  →  {global_max_ts}")
    print()
    print("  Missing hours per location:")
    for s in all_summaries:
        if s.get("status") == "ok":
            per_year = s.get("missing_hours_per_year", {})
            total_miss = s.get("total_missing_hours", 0)
            detail = "  ".join(f"{yr}:{n}" for yr, n in sorted(per_year.items()))
            flag = " ⚠" if total_miss > 0 else " ✓"
            print(f"    {s['location_id']:<18} total={total_miss:4d}   [{detail}]{flag}")
        else:
            print(f"    {s['location_id']:<18} STATUS={s.get('status')}")
    print("=" * 70)
    print(f"  Log file: {LOG_FILE}")
    print(f"  Raw JSON: {RAW_WEATHER_DIR}")
    print(f"  Flat CSV: {STAGING_DIR}")
    print("=" * 70 + "\n")

    if fail_locs:
        sys.exit(1)


if __name__ == "__main__":
    main()
