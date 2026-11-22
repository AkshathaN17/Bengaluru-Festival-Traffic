"""
04_process_google_trends.py
----------------------------
Processes manually-downloaded Google Trends CSV files from data/raw/google_trends/.

Google Trends CSV format:
  Row 0: "Category: All categories"  (or similar metadata)
  Row 1: blank or second metadata line
  Row 2: column headers  e.g. "Week,<keyword1>,<keyword2>"
  Row 3+: data rows

This script:
  - Scans data/raw/google_trends/ for all .csv files (no hardcoded filenames)
  - Detects and skips metadata rows automatically
  - Detects date format (weekly YYYY-MM-DD or daily)
  - Detects geographic scope from filename and file content
  - Handles <1 values (documented and converted to 0.5)
  - Outputs standardised long-format DataFrame
  - Saves to data/staging/google_trends_standardized.csv
  - Creates per-file metadata JSON
  - If NO files found: prints download checklist, writes missing report, exits with code 2
  - Validates: date ranges, duplicate date+keyword, geography consistency, normalisation scope warnings
  - Logs to logs/google_trends_processing.log
"""

import sys
import os
import json
import logging
import re
import hashlib
from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import Optional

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

import pandas as pd
import numpy as np

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR      = PROJECT_ROOT / "data" / "raw" / "google_trends"
STAGING_DIR  = PROJECT_ROOT / "data" / "staging"
REPORTS_DIR  = PROJECT_ROOT / "data" / "reports"
LOG_DIR      = PROJECT_ROOT / "logs"

for d in [RAW_DIR, STAGING_DIR, REPORTS_DIR, LOG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_PATH = LOG_DIR / "google_trends_processing.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.FileHandler(LOG_PATH, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("google_trends")

# ---------------------------------------------------------------------------
# Constants / helpers
# ---------------------------------------------------------------------------

# Value Google Trends uses for "less than 1 %"
LT1_PLACEHOLDER = 0.5
LT1_MARKER      = "<1"

MANUAL_DOWNLOAD_INSTRUCTIONS = """
=============================================================================
  GOOGLE TRENDS CSV FILES NOT FOUND
=============================================================================

No .csv files were found in:
  {raw_dir}

Google Trends data must be downloaded MANUALLY because the Google Trends
site requires a browser session and human verification.

HOW TO DOWNLOAD
---------------
1. Open each URL below in your browser (sign in to your Google account for
   higher resolution data, though it is not strictly required).

2. Set the date range to: 2022-01-01 → 2024-12-31

3. Set the region to: India  (or Karnataka if the topic allows sub-national)

4. Click the ↓ button (top-right of the chart) to download the CSV.

5. Save the file into:
   {raw_dir}
   with the filename shown below.

REQUIRED FILES & URLS
---------------------

A) trends_shopping.csv
   Keywords: online shopping, offline shopping, mall, ecommerce
   URL: https://trends.google.com/trends/explore?date=2022-01-01%202024-12-31&geo=IN&q=online%20shopping,offline%20shopping,mall,ecommerce

B) trends_food_gifting.csv
   Keywords: food delivery, gift, sweets, restaurant
   URL: https://trends.google.com/trends/explore?date=2022-01-01%202024-12-31&geo=IN&q=food%20delivery,gift,sweets,restaurant

C) trends_travel.csv
   Keywords: flight booking, train ticket, hotel booking, travel
   URL: https://trends.google.com/trends/explore?date=2022-01-01%202024-12-31&geo=IN&q=flight%20booking,train%20ticket,hotel%20booking,travel

D) trends_festival_interest.csv
   Keywords: Diwali, Ganesh Chaturthi, Dasara, Ugadi
   URL: https://trends.google.com/trends/explore?date=2022-01-01%202024-12-31&geo=IN&q=Diwali,Ganesh%20Chaturthi,Dasara,Ugadi

TIPS
----
• Downloading multiple keywords together keeps them on the same normalisation
  scale (they can be directly compared).  Downloading separately means they
  CANNOT be directly compared — the script will warn you if it detects this.
• Prefer "Weekly data" (shown for ranges > 90 days automatically).
• The downloaded filename from Google is usually "multiTimeline.csv" — rename
  it to the filename listed above before placing it in the raw folder.

=============================================================================
"""

# ---------------------------------------------------------------------------
# Core parsing logic
# ---------------------------------------------------------------------------

def _infer_demand_category(filepath: Path) -> str:
    """Derive a human-readable category tag from the filename."""
    stem = filepath.stem.lower()
    # strip common prefixes
    stem = re.sub(r"^trends_", "", stem)
    # replace underscores/hyphens with spaces, title-case
    return stem.replace("_", " ").replace("-", " ").strip().title()


def _detect_geo(filepath: Path, raw_lines: list[str]) -> str:
    """
    Try to detect geographic scope.
    Google Trends CSVs contain a line like:
      "Interest over time"
    or in regional breakdowns:
      "Interest by region"
    The header metadata also sometimes contains the geo string.
    Fall back to 'IN' (India) if not detectable.
    """
    name_lower = filepath.stem.lower()
    for candidate, code in [
        ("karnataka", "IN-KA"),
        ("bengaluru", "IN-KA-BLR"),
        ("bangalore", "IN-KA-BLR"),
        ("india", "IN"),
    ]:
        if candidate in name_lower:
            return code

    # Scan metadata rows for geo hints
    for line in raw_lines[:6]:
        line_l = line.lower()
        if "karnataka" in line_l:
            return "IN-KA"
        if "bengaluru" in line_l or "bangalore" in line_l:
            return "IN-KA-BLR"
        # Google Trends sometimes writes the country code after a comma
        m = re.search(r"\bIN-\w+\b", line)
        if m:
            return m.group(0)

    return "IN"  # default: India


def _find_header_row(raw_lines: list[str]) -> int:
    """
    Google Trends CSVs look like:
        Line 0: "Category: All categories"
        Line 1: ""
        Line 2: "Week,keyword1,keyword2,..."   ← this is the header
        Line 3: "2022-01-02,45,32,..."

    Strategy: find the first line that starts with "Week" or "Day" or a
    date-like token (YYYY-MM-DD), or whose first column parses as a date.
    """
    date_re = re.compile(r"^\d{4}-\d{2}-\d{2}")

    for idx, line in enumerate(raw_lines):
        stripped = line.strip()
        if not stripped:
            continue
        first_col = stripped.split(",")[0].strip().strip('"')
        # Header row: first col is "Week" or "Day"
        if first_col.lower() in ("week", "day", "date"):
            return idx
        # Data row reached without finding labelled header → header is just above
        if date_re.match(first_col):
            # The row just before must be the header (or we treat it as header-less)
            if idx > 0 and raw_lines[idx - 1].strip():
                return idx - 1
            return idx  # treat first data row as self-describing (unusual)

    raise ValueError("Could not locate header row in Google Trends CSV")


def _detect_date_frequency(dates: pd.Series) -> str:
    """Return 'weekly' or 'daily' based on median gap between consecutive dates."""
    if len(dates) < 2:
        return "unknown"
    gaps = dates.sort_values().diff().dropna().dt.days
    median_gap = gaps.median()
    if median_gap >= 6:
        return "weekly"
    return "daily"


def _handle_lt1(series: pd.Series) -> tuple[pd.Series, bool]:
    """
    Replace '<1' strings with LT1_PLACEHOLDER (0.5) and return
    (cleaned_series, had_lt1_values).
    Documents: Google Trends rounds values < 1 to '<1'; we convert to 0.5
    which is the midpoint of [0, 1). This slightly over-estimates very low
    interest values and should be treated as a flag, not a precise figure.
    """
    had_lt1 = series.astype(str).str.strip().eq(LT1_MARKER).any()
    cleaned = series.replace(LT1_MARKER, str(LT1_PLACEHOLDER))
    cleaned = pd.to_numeric(cleaned, errors="coerce")
    return cleaned, had_lt1


def parse_trends_csv(filepath: Path) -> tuple[pd.DataFrame, dict]:
    """
    Parse a single Google Trends CSV file.

    Returns:
        (long_df, metadata_dict)

    long_df columns:
        week_start, week_end, keyword, demand_category, geo,
        interest_value, source, source_file, collected_at
    """
    log.info(f"Parsing: {filepath.name}")

    # --- Read raw text ---
    raw_text = filepath.read_text(encoding="utf-8-sig", errors="replace")
    raw_lines = raw_text.splitlines()

    geo = _detect_geo(filepath, raw_lines)
    demand_category = _infer_demand_category(filepath)

    # --- Locate header row ---
    try:
        header_idx = _find_header_row(raw_lines)
    except ValueError as exc:
        log.error(f"  {filepath.name}: {exc}")
        raise

    log.info(f"  Header at line {header_idx}, geo={geo}, category={demand_category}")

    # --- Read CSV from header row onward ---
    df_raw = pd.read_csv(
        filepath,
        skiprows=header_idx,
        encoding="utf-8-sig",
        # Google sometimes emits a trailing blank line and a footnote like
        # "Note: Partial data for the most recent week."
        # We'll filter those below.
    )

    # Rename first column to 'date'
    df_raw.rename(columns={df_raw.columns[0]: "date"}, inplace=True)

    # Drop rows where 'date' is not date-like (footnotes, blank rows)
    date_re_pattern = re.compile(r"^\d{4}-\d{2}-\d{2}")
    df_raw = df_raw[df_raw["date"].astype(str).str.match(date_re_pattern)].copy()

    if df_raw.empty:
        raise ValueError(f"{filepath.name}: No data rows found after header")

    # --- Parse dates ---
    df_raw["date"] = pd.to_datetime(df_raw["date"], format="%Y-%m-%d", errors="coerce")
    n_bad_dates = df_raw["date"].isna().sum()
    if n_bad_dates:
        log.warning(f"  {filepath.name}: {n_bad_dates} rows with unparseable dates — dropped")
        df_raw = df_raw.dropna(subset=["date"])

    freq = _detect_date_frequency(df_raw["date"])
    log.info(f"  Detected frequency: {freq}")

    # --- Identify keyword columns (all cols except 'date') ---
    keyword_cols = [c for c in df_raw.columns if c != "date"]
    if not keyword_cols:
        raise ValueError(f"{filepath.name}: No keyword columns found")

    log.info(f"  Keywords: {keyword_cols}")

    # --- Melt to long format ---
    rows = []
    had_lt1_overall = False
    for kw in keyword_cols:
        sub = df_raw[["date", kw]].copy()
        sub.rename(columns={kw: "raw_value"}, inplace=True)
        cleaned_vals, had_lt1 = _handle_lt1(sub["raw_value"])
        if had_lt1:
            had_lt1_overall = True
            log.info(f"  '<1' values detected in keyword '{kw}' — converted to {LT1_PLACEHOLDER}")
        sub["interest_value"] = cleaned_vals
        sub["keyword"] = kw.strip()
        rows.append(sub[["date", "keyword", "interest_value"]])

    long_df = pd.concat(rows, ignore_index=True)

    # --- Compute week_start / week_end ---
    if freq == "weekly":
        long_df["week_start"] = long_df["date"]
        long_df["week_end"]   = long_df["date"] + timedelta(days=6)
    else:
        # Daily data: round down to Monday for week_start
        long_df["week_start"] = long_df["date"] - pd.to_timedelta(long_df["date"].dt.weekday, unit="D")
        long_df["week_end"]   = long_df["week_start"] + timedelta(days=6)

    # --- Add metadata columns ---
    collected_at = datetime.now(timezone.utc).isoformat()
    long_df["demand_category"] = demand_category
    long_df["geo"]             = geo
    long_df["source"]          = "Google_Trends"
    long_df["source_file"]     = filepath.name
    long_df["collected_at"]    = collected_at

    # --- Validation ---
    # Duplicate date+keyword check
    dup_mask = long_df.duplicated(subset=["date", "keyword"])
    n_dups = dup_mask.sum()
    if n_dups:
        log.warning(f"  {filepath.name}: {n_dups} duplicate date+keyword rows — keeping first")
        long_df = long_df[~dup_mask]

    # Date range check
    date_min = long_df["date"].min()
    date_max = long_df["date"].max()
    log.info(f"  Date range: {date_min.date()} → {date_max.date()}, rows={len(long_df)}")

    # Drop helper column
    long_df.drop(columns=["date"], inplace=True)

    # Final column order
    final_cols = [
        "week_start", "week_end", "keyword", "demand_category",
        "geo", "interest_value", "source", "source_file", "collected_at",
    ]
    long_df = long_df[final_cols]

    # --- Build metadata dict ---
    metadata = {
        "source_file":      filepath.name,
        "source_path":      str(filepath),
        "file_sha256":      hashlib.sha256(filepath.read_bytes()).hexdigest(),
        "processed_at":     collected_at,
        "demand_category":  demand_category,
        "geo":              geo,
        "frequency":        freq,
        "keywords":         keyword_cols,
        "date_min":         str(date_min.date()),
        "date_max":         str(date_max.date()),
        "row_count":        len(long_df),
        "had_lt1_values":   had_lt1_overall,
        "lt1_treatment":    f"'<1' replaced with {LT1_PLACEHOLDER} (midpoint of [0,1)); flag had_lt1_values=true",
        "normalisation_note": (
            "Google Trends scores are relative within THIS FILE only. "
            "Values from different downloads/files are NOT directly comparable "
            "unless they were downloaded in a single request with all keywords together."
        ),
        "header_row_index": header_idx,
        "warnings": [],
    }

    return long_df, metadata


# ---------------------------------------------------------------------------
# Multi-file orchestrator
# ---------------------------------------------------------------------------

def check_geo_consistency(all_meta: list[dict]) -> list[str]:
    """Warn if files span different geographic scopes."""
    geos = {m["source_file"]: m["geo"] for m in all_meta}
    unique_geos = set(geos.values())
    warnings = []
    if len(unique_geos) > 1:
        msg = (
            f"Geographic scope mismatch across files: {geos}. "
            "Interest scores from different geo scopes CANNOT be directly compared."
        )
        warnings.append(msg)
        log.warning(msg)
    return warnings


def write_missing_report(raw_dir: Path, reports_dir: Path) -> None:
    """Write a markdown report explaining how to download the missing files."""
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path = reports_dir / "google_trends_missing.md"
    content = f"""# Google Trends Files Missing

**Generated:** {datetime.now(timezone.utc).isoformat()}

## Status

No Google Trends CSV files were found in:

```
{raw_dir}
```

## Why Manual Download Is Required

Google Trends requires browser-based human verification and does not offer
an open machine-accessible API for historical data. Automated scraping violates
Google's Terms of Service.

## How to Download

### Step-by-Step

1. Open each URL below in **Chrome or Firefox** (logged into your Google account
   for best resolution — though a session without login also works).
2. Adjust the date range selector to **1 Jan 2022 – 31 Dec 2024**.
3. Set the region to **India** (top bar, default is "Worldwide").
4. Click the **⬇ Download** icon (top-right corner of the trend chart).
5. The browser will download a file called `multiTimeline.csv`.
6. **Rename** it to the target filename shown below.
7. Place the renamed file in `{raw_dir}`.
8. Re-run this script.

### Files Required

| Target filename | Keywords | URL |
|---|---|---|
| `trends_shopping.csv` | online shopping, offline shopping, mall, ecommerce | [Open in Trends](https://trends.google.com/trends/explore?date=2022-01-01%202024-12-31&geo=IN&q=online%20shopping,offline%20shopping,mall,ecommerce) |
| `trends_food_gifting.csv` | food delivery, gift, sweets, restaurant | [Open in Trends](https://trends.google.com/trends/explore?date=2022-01-01%202024-12-31&geo=IN&q=food%20delivery,gift,sweets,restaurant) |
| `trends_travel.csv` | flight booking, train ticket, hotel booking, travel | [Open in Trends](https://trends.google.com/trends/explore?date=2022-01-01%202024-12-31&geo=IN&q=flight%20booking,train%20ticket,hotel%20booking,travel) |
| `trends_festival_interest.csv` | Diwali, Ganesh Chaturthi, Dasara, Ugadi | [Open in Trends](https://trends.google.com/trends/explore?date=2022-01-01%202024-12-31&geo=IN&q=Diwali,Ganesh%20Chaturthi,Dasara,Ugadi) |

### ⚠ Important: Normalisation Scope

Keywords downloaded **together in one request** share the same 0–100 scale
and CAN be compared. Keywords downloaded in **separate requests/files** use
different normalisation bases and **CANNOT be directly combined into a
single demand index**. This script enforces this rule and will warn you if
you attempt cross-file combination.

## After Downloading

```bash
python scripts/04_process_google_trends.py
```

Output will appear in `data/staging/google_trends_standardized.csv`.
"""
    report_path.write_text(content, encoding="utf-8")
    log.info(f"Missing-files report written to {report_path}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    log.info("=" * 60)
    log.info("Google Trends Processing — start")
    log.info(f"Scanning: {RAW_DIR}")

    csv_files = sorted(RAW_DIR.glob("*.csv"))

    # ------------------------------------------------------------------
    # Case A: No files found
    # ------------------------------------------------------------------
    if not csv_files:
        log.warning("No .csv files found in data/raw/google_trends/")
        print(MANUAL_DOWNLOAD_INSTRUCTIONS.format(raw_dir=RAW_DIR))
        write_missing_report(RAW_DIR, REPORTS_DIR)
        log.info("Exiting with partial-failure status (exit code 2)")
        return 2  # Partial failure — data missing, nothing fabricated

    log.info(f"Found {len(csv_files)} CSV file(s): {[f.name for f in csv_files]}")

    # ------------------------------------------------------------------
    # Case B: Process each file
    # ------------------------------------------------------------------
    all_frames: list[pd.DataFrame] = []
    all_metadata: list[dict] = []
    failed_files: list[str] = []

    for filepath in csv_files:
        try:
            df, meta = parse_trends_csv(filepath)

            # Persist per-file metadata
            meta_path = RAW_DIR / f"metadata_{filepath.stem}.json"
            meta_path.write_text(json.dumps(meta, indent=2, default=str), encoding="utf-8")
            log.info(f"  Metadata saved: {meta_path.name}")

            all_frames.append(df)
            all_metadata.append(meta)

        except Exception as exc:
            log.error(f"  FAILED to parse {filepath.name}: {exc}", exc_info=True)
            failed_files.append(filepath.name)

    # ------------------------------------------------------------------
    # Cross-file validations
    # ------------------------------------------------------------------
    global_warnings: list[str] = []

    if len(all_metadata) > 1:
        geo_warnings = check_geo_consistency(all_metadata)
        global_warnings.extend(geo_warnings)

        # Normalisation scope warning (always emit when >1 file)
        norm_msg = (
            "NORMALISATION WARNING: Data from multiple Google Trends files "
            "CANNOT be combined into a single demand index. Each file has its "
            "own 0–100 scale. Use demand_category and source_file to keep them "
            "separate in downstream analysis."
        )
        global_warnings.append(norm_msg)
        log.warning(norm_msg)

    # ------------------------------------------------------------------
    # Combine and save
    # ------------------------------------------------------------------
    if not all_frames:
        log.error("All files failed to parse. No output written.")
        return 1

    combined = pd.concat(all_frames, ignore_index=True)

    # Cross-file duplicate check (same week_start + keyword across files is OK;
    # same within a demand_category is suspicious)
    dup_within = combined.duplicated(subset=["week_start", "keyword", "demand_category"])
    n_dup_within = dup_within.sum()
    if n_dup_within:
        log.warning(
            f"Cross-file: {n_dup_within} duplicate week_start+keyword+demand_category rows "
            f"— keeping first occurrence"
        )
        combined = combined[~dup_within].copy()

    out_path = STAGING_DIR / "google_trends_standardized.csv"
    combined.to_csv(out_path, index=False, encoding="utf-8")
    log.info(f"Saved standardised data: {out_path}  ({len(combined):,} rows)")

    # ------------------------------------------------------------------
    # Summary report
    # ------------------------------------------------------------------
    print("\n" + "=" * 60)
    print("GOOGLE TRENDS PROCESSING — SUMMARY")
    print("=" * 60)
    print(f"Files found      : {len(csv_files)}")
    print(f"Files succeeded  : {len(all_frames)}")
    print(f"Files failed     : {len(failed_files)}")
    if failed_files:
        print(f"  Failed files   : {failed_files}")
    print(f"Total rows       : {len(combined):,}")
    print(f"Output           : {out_path}")
    print(f"Log              : {LOG_PATH}")

    if global_warnings:
        print("\nWARNINGS:")
        for w in global_warnings:
            print(f"  ⚠  {w}")

    for meta in all_metadata:
        print(
            f"\n  [{meta['source_file']}]  "
            f"keywords={meta['keywords']}  "
            f"geo={meta['geo']}  "
            f"rows={meta['row_count']}  "
            f"<1_values={meta['had_lt1_values']}"
        )

    print("=" * 60 + "\n")

    if failed_files:
        return 1  # Partial success
    return 0


if __name__ == "__main__":
    sys.exit(main())
