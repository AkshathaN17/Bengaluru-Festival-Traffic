#!/usr/bin/env python3
"""
09_run_pipeline.py
==================
Single entry-point orchestrator for the Bengaluru Festival Demand pipeline.

Runs all stages in sequence, capturing output and logging every step to
logs/pipeline.log. Individual stage failures do NOT abort the pipeline;
the full summary is printed at the end.

Usage
-----
  python scripts/09_run_pipeline.py [OPTIONS]

Options
-------
  --skip-weather    Skip Open-Meteo weather collection
  --skip-gdelt      Skip GDELT article-metadata collection
  --skip-trends     Skip Google Trends processing (manual CSVs required)
  --skip-calendar   Skip festival-calendar build
  --skip-load       Skip MySQL loading step
  --validate-only   Run environment check and data validation only
"""

import argparse
import csv
import logging
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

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


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
LOGS_DIR = PROJECT_ROOT / "logs"
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
REPORTS_DIR = DATA_DIR / "reports"
GOOGLE_TRENDS_DIR = RAW_DIR / "google_trends"
WEATHER_DIR = RAW_DIR / "weather"
GDELT_DIR = RAW_DIR / "gdelt"
TABLE_ROW_COUNTS_CSV = REPORTS_DIR / "table_row_counts.csv"
PIPELINE_LOG = LOGS_DIR / "pipeline.log"

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOGS_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(PIPELINE_LOG, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("pipeline")

# ---------------------------------------------------------------------------
# Source metadata (for summary)
# ---------------------------------------------------------------------------
SOURCE_META = {
    "weather": {
        "name": "Open-Meteo Historical Weather",
        "url": "https://archive-api.open-meteo.com/v1/archive",
        "license": "CC BY 4.0 — free for academic/commercial use",
        "geo": "6 Bengaluru representative coordinates",
        "date_range": "2022-01-01 to 2024-12-31",
    },
    "gdelt": {
        "name": "GDELT DOC API v2",
        "url": "https://api.gdeltproject.org/api/v2/doc/doc",
        "license": "Open / Public domain — rolling ~3-month window",
        "geo": "Global (filtered: Bengaluru/Karnataka articles)",
        "date_range": "Rolling ~3-month window from collection date",
    },
    "google_trends": {
        "name": "Google Trends",
        "url": "https://trends.google.com/trends/explore",
        "license": "Google Terms of Service — academic/research use; not for redistribution",
        "geo": "India (Bengaluru metro filter where available)",
        "date_range": "2022-01-01 to 2024-12-31",
    },
    "festival_calendar": {
        "name": "Festival Calendar (manually compiled)",
        "url": "https://www.india.gov.in / Karnataka government sources",
        "license": "Public domain — manually verified government holiday lists",
        "geo": "Karnataka / Bengaluru",
        "date_range": "2022-01-01 to 2024-12-31",
    },
}

# ---------------------------------------------------------------------------
# Stage record
# ---------------------------------------------------------------------------
def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class StageResult:
    def __init__(self, name: str):
        self.name = name
        self.status: str = "SKIPPED"   # SUCCESS | FAILED | SKIPPED
        self.start: datetime | None = None
        self.end: datetime | None = None
        self.error: str = ""
        self.stdout: str = ""

    @property
    def duration_s(self) -> float:
        if self.start and self.end:
            return (self.end - self.start).total_seconds()
        return 0.0

    def log_header(self):
        log.info("=" * 70)
        log.info(f"STAGE: {self.name}")
        log.info("=" * 70)

    def log_footer(self):
        symbol = {"SUCCESS": "✓", "FAILED": "✗", "SKIPPED": "⊘"}.get(self.status, "?")
        log.info(f"{symbol} {self.name} → {self.status}  ({self.duration_s:.1f}s)")
        if self.status == "FAILED" and self.error:
            log.error(f"  Error: {self.error}")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def run_script(script_name: str, extra_args: list[str] | None = None) -> StageResult:
    """Run a sibling script via subprocess and return a StageResult."""
    result = StageResult(script_name)
    result.start = _now_utc()
    result.log_header()

    script_path = SCRIPTS_DIR / script_name
    if not script_path.exists():
        result.status = "FAILED"
        result.error = f"Script not found: {script_path}"
        result.end = _now_utc()
        result.log_footer()
        return result

    cmd = [sys.executable, str(script_path)] + (extra_args or [])
    log.info(f"Running: {' '.join(cmd)}")

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            cwd=str(PROJECT_ROOT),
        )
        result.stdout = proc.stdout
        combined = proc.stdout + proc.stderr
        if combined.strip():
            log.info(combined.strip())
        if proc.returncode == 0:
            result.status = "SUCCESS"
        else:
            result.status = "FAILED"
            result.error = (proc.stderr or proc.stdout or "").strip()[:500]
    except Exception as exc:
        result.status = "FAILED"
        result.error = str(exc)

    result.end = _now_utc()
    result.log_footer()
    return result


def skip_stage(name: str, reason: str) -> StageResult:
    r = StageResult(name)
    r.start = r.end = _now_utc()
    r.status = "SKIPPED"
    r.error = reason
    r.log_header()
    log.info(f"⊘ Skipping: {reason}")
    r.log_footer()
    return r


def count_csvs(directory: Path, pattern: str = "*.csv") -> int:
    if not directory.exists():
        return 0
    return len(list(directory.glob(pattern)))


def has_valid_weather_cache() -> bool:
    """Check whether staging CSVs for all 6 locations exist and are non-empty."""
    locations = [
        "central", "hebbal", "whitefield",
        "silk_board", "yeshwanthpur", "kengeri",
    ]
    staging = DATA_DIR / "staging"
    return all(
        (staging / f"weather_flat_{loc}.csv").exists()
        and (staging / f"weather_flat_{loc}.csv").stat().st_size > 100
        for loc in locations
    )


def has_valid_gdelt_cache() -> bool:
    """Check whether the flattened GDELT CSV exists and is non-empty."""
    gdelt_csv = DATA_DIR / "staging" / "gdelt_articles.csv"
    gdelt_flat = DATA_DIR / "staging" / "gdelt_articles_flat.csv"
    for p in (gdelt_csv, gdelt_flat):
        if p.exists() and p.stat().st_size > 100:
            return True
    return False


def read_table_row_counts() -> dict[str, int]:
    """Parse data/reports/table_row_counts.csv → {table_name: row_count}."""
    counts: dict[str, int] = {}
    if not TABLE_ROW_COUNTS_CSV.exists():
        return counts
    try:
        with open(TABLE_ROW_COUNTS_CSV, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                table = row.get("table_name", row.get("table", "")).strip()
                count_str = row.get("row_count", row.get("count", "0")).strip()
                try:
                    counts[table] = int(count_str)
                except ValueError:
                    counts[table] = 0
    except Exception as exc:
        log.warning(f"Could not read {TABLE_ROW_COUNTS_CSV}: {exc}")
    return counts


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Bengaluru Festival Demand — Full Pipeline Orchestrator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--skip-weather", action="store_true",
        help="Skip Open-Meteo weather collection",
    )
    parser.add_argument(
        "--skip-gdelt", action="store_true",
        help="Skip GDELT article-metadata collection",
    )
    parser.add_argument(
        "--skip-trends", action="store_true",
        help="Skip Google Trends processing (manual CSVs still required)",
    )
    parser.add_argument(
        "--skip-calendar", action="store_true",
        help="Skip festival-calendar build step",
    )
    parser.add_argument(
        "--skip-load", action="store_true",
        help="Skip MySQL loading step",
    )
    parser.add_argument(
        "--validate-only", action="store_true",
        help="Run environment check and data validation only",
    )
    return parser.parse_args()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> int:
    args = parse_args()
    pipeline_start = _now_utc()
    stages: list[StageResult] = []
    missing_inputs: list[str] = []

    log.info("╔══════════════════════════════════════════════════════════════════╗")
    log.info("║   Bengaluru Festival Demand — Pipeline Orchestrator              ║")
    log.info("╚══════════════════════════════════════════════════════════════════╝")
    log.info(f"Started: {pipeline_start.isoformat()}")
    log.info(f"Project root: {PROJECT_ROOT}")
    log.info(f"Flags: {vars(args)}")

    # ------------------------------------------------------------------ #
    # Stage 1 — Environment check (always)
    # ------------------------------------------------------------------ #
    env_file_exists = (PROJECT_ROOT / ".env").exists()
    env_args = ["--skip-mysql"] if (args.skip_load or not env_file_exists) else []
    if not env_file_exists and not args.skip_load:
        log.warning(".env file not found — running environment check with --skip-mysql.")
        log.warning("Downstream MySQL loading will generate setup guide and SQL scripts.")

    env_result = run_script("01_check_environment.py", env_args)
    stages.append(env_result)
    if env_result.status == "FAILED":
        log.error("Environment check failed — pipeline cannot continue.")
        _print_summary(stages, {}, args, pipeline_start, missing_inputs)
        return 1

    if args.validate_only:
        log.info("--validate-only: jumping straight to data validation.")
        # Stage 8 — Validate data
        stages.append(run_script("07_validate_data.py"))
        _print_summary(stages, read_table_row_counts(), args, pipeline_start, missing_inputs)
        return 0 if all(s.status != "FAILED" for s in stages) else 1

    # ------------------------------------------------------------------ #
    # Stage 2 — Google Trends check / process
    # ------------------------------------------------------------------ #
    trends_csvs = count_csvs(GOOGLE_TRENDS_DIR)
    if args.skip_trends:
        stages.append(skip_stage("04_process_google_trends.py", "--skip-trends flag set"))
    elif trends_csvs == 0:
        missing_inputs.append(
            "Google Trends CSVs not found in data/raw/google_trends/. "
            "Download manually from https://trends.google.com/trends/explore "
            "and place CSV files in data/raw/google_trends/ before running."
        )
        stages.append(skip_stage(
            "04_process_google_trends.py",
            f"No CSV files in {GOOGLE_TRENDS_DIR} — manual download required",
        ))
    else:
        log.info(f"Found {trends_csvs} Google Trends CSV(s) — will process after collection.")

    # ------------------------------------------------------------------ #
    # Stage 3 — Weather collection
    # ------------------------------------------------------------------ #
    if args.skip_weather:
        stages.append(skip_stage("02_collect_weather.py", "--skip-weather flag set"))
    elif has_valid_weather_cache():
        stages.append(skip_stage(
            "02_collect_weather.py",
            "Valid staging CSVs found for all 6 locations — using cache",
        ))
    else:
        stages.append(run_script("02_collect_weather.py"))

    # ------------------------------------------------------------------ #
    # Stage 4 — GDELT collection
    # ------------------------------------------------------------------ #
    if args.skip_gdelt:
        stages.append(skip_stage("03_collect_gdelt.py", "--skip-gdelt flag set"))
    elif has_valid_gdelt_cache():
        stages.append(skip_stage(
            "03_collect_gdelt.py",
            "Cached GDELT staging CSV found — using cache",
        ))
    else:
        stages.append(run_script("03_collect_gdelt.py"))

    # ------------------------------------------------------------------ #
    # Stage 5 — Process Google Trends (run now, after potential collection)
    # ------------------------------------------------------------------ #
    if args.skip_trends or trends_csvs == 0:
        pass  # Already recorded above
    else:
        stages.append(run_script("04_process_google_trends.py"))

    # ------------------------------------------------------------------ #
    # Stage 6 — Build festival calendar
    # ------------------------------------------------------------------ #
    if args.skip_calendar:
        stages.append(skip_stage("05_build_festival_calendar.py", "--skip-calendar flag set"))
    else:
        stages.append(run_script("05_build_festival_calendar.py"))

    # ------------------------------------------------------------------ #
    # Stage 7 — Clean all data
    # ------------------------------------------------------------------ #
    stages.append(run_script("06_clean_all_data.py"))

    # ------------------------------------------------------------------ #
    # Stage 8 — Validate data
    # ------------------------------------------------------------------ #
    stages.append(run_script("07_validate_data.py"))

    # ------------------------------------------------------------------ #
    # Stage 9 — Load MySQL
    # ------------------------------------------------------------------ #
    if args.skip_load:
        stages.append(skip_stage("08_load_mysql.py", "--skip-load flag set"))
    else:
        stages.append(run_script("08_load_mysql.py"))

    # ------------------------------------------------------------------ #
    # Final summary
    # ------------------------------------------------------------------ #
    table_counts = read_table_row_counts()
    _print_summary(stages, table_counts, args, pipeline_start, missing_inputs)

    failed = [s for s in stages if s.status == "FAILED"]
    return 1 if failed else 0


# ---------------------------------------------------------------------------
# Summary printer
# ---------------------------------------------------------------------------
def _print_summary(
    stages: list[StageResult],
    table_counts: dict[str, int],
    args: argparse.Namespace,
    pipeline_start: datetime,
    missing_inputs: list[str],
) -> None:
    pipeline_end = _now_utc()
    total_s = (pipeline_end - pipeline_start).total_seconds()

    sep = "─" * 70
    log.info("")
    log.info("╔══════════════════════════════════════════════════════════════════╗")
    log.info("║                    PIPELINE SUMMARY                             ║")
    log.info("╚══════════════════════════════════════════════════════════════════╝")
    log.info(f"Total elapsed: {total_s:.1f}s  |  Finished: {pipeline_end.isoformat()}")
    log.info(sep)

    # -- Stage statuses ---------------------------------------------------
    log.info("STAGE RESULTS:")
    for s in stages:
        symbol = {"SUCCESS": "✓", "FAILED": "✗", "SKIPPED": "⊘"}.get(s.status, "?")
        log.info(f"  {symbol} {s.name:<40} {s.status}  ({s.duration_s:.1f}s)")
        if s.status == "FAILED" and s.error:
            log.info(f"    └─ Error: {s.error[:200]}")
    log.info(sep)

    # -- Source outcomes --------------------------------------------------
    succeeded_scripts = {s.name for s in stages if s.status == "SUCCESS"}
    log.info("SOURCE COLLECTION OUTCOMES:")
    source_map = {
        "02_collect_weather.py": "weather",
        "03_collect_gdelt.py": "gdelt",
        "04_process_google_trends.py": "google_trends",
        "05_build_festival_calendar.py": "festival_calendar",
    }
    for script, src_key in source_map.items():
        meta = SOURCE_META[src_key]
        status_str = next(
            (s.status for s in stages if s.name == script), "NOT_RUN"
        )
        log.info(f"  {meta['name']}: {status_str}")
        log.info(f"    URL       : {meta['url']}")
        log.info(f"    License   : {meta['license']}")
        log.info(f"    Geography : {meta['geo']}")
        log.info(f"    Dates     : {meta['date_range']}")
    log.info(sep)

    # -- MySQL table row counts -------------------------------------------
    log.info("DATABASE TABLE ROW COUNTS:")
    if table_counts:
        for table, count in sorted(table_counts.items()):
            log.info(f"  {table:<35} {count:>10,} rows")
        largest_table = max(table_counts, key=lambda k: table_counts[k])
        largest_count = table_counts[largest_table]
        requirement_met = largest_count >= 100_000
        req_symbol = "✓" if requirement_met else "✗"
        log.info(sep)
        log.info(f"  Largest table : {largest_table} ({largest_count:,} rows)")
        log.info(
            f"  {req_symbol} 100,000-row requirement: "
            f"{'MET' if requirement_met else 'NOT MET'}"
        )
        if not requirement_met:
            log.info(
                f"    → Largest table has {largest_count:,} rows; "
                f"need at least 100,000. Consider extending the date range "
                f"or adding more Google Trends keywords."
            )
    else:
        log.info("  (table_row_counts.csv not found — load may not have run yet)")
    log.info(sep)

    # -- MySQL loading status ---------------------------------------------
    load_stage = next((s for s in stages if s.name == "08_load_mysql.py"), None)
    if load_stage:
        log.info(f"MYSQL LOADING STATUS: {load_stage.status}")
        if load_stage.status == "FAILED":
            log.info(
                "  Workaround: Run SQL scripts manually:\n"
                "    mysql -u <user> -p < sql/01_create_database.sql\n"
                "    mysql -u <user> -p bengaluru_festival_demand < sql/02_create_tables.sql\n"
                "    mysql -u <user> -p bengaluru_festival_demand < sql/03_indexes.sql\n"
                "    mysql -u <user> -p bengaluru_festival_demand < sql/05_data_dictionary.sql"
            )
    else:
        log.info("MYSQL LOADING STATUS: SKIPPED (--skip-load)")
    log.info(sep)

    # -- Validation summary -----------------------------------------------
    validate_stage = next((s for s in stages if s.name == "07_validate_data.py"), None)
    if validate_stage:
        log.info(f"VALIDATION RESULTS: {validate_stage.status}")
        if validate_stage.stdout.strip():
            # Reprint first 30 lines of validation output for quick review
            lines = validate_stage.stdout.strip().splitlines()[:30]
            for ln in lines:
                log.info(f"  {ln}")
    log.info(sep)

    # -- Missing inputs ----------------------------------------------------
    if missing_inputs:
        log.info("MISSING INPUTS (action required):")
        for m in missing_inputs:
            log.info(f"  ⚠  {m}")
        log.info(sep)

    # -- Source license / usage limitations --------------------------------
    log.info("SOURCE LICENSE / USAGE LIMITATIONS:")
    log.info(
        "  A. Open-Meteo (CC BY 4.0): Free for academic & commercial use. "
        "Coordinates are representative points, not official WMO stations."
    )
    log.info(
        "  B. GDELT (Public domain): Metadata only; no full article text. "
        "Rolling ~3-month window — historical data may not be re-downloadable."
    )
    log.info(
        "  C. Google Trends (Google ToS): Search-interest proxy scores (0–100), "
        "NOT transaction counts. Each keyword series is independently normalised; "
        "scores across different queries are NOT directly comparable. "
        "Do not redistribute raw CSV exports."
    )
    log.info(
        "  D. Festival Calendar (Public domain): Manually compiled from Karnataka "
        "government and India.gov.in sources. Dates manually verified."
    )
    log.info(sep)

    failed = [s for s in stages if s.status == "FAILED"]
    if failed:
        log.info(f"Pipeline completed with {len(failed)} FAILED stage(s). See above for details.")
        log.info(f"Full log: {PIPELINE_LOG}")
    else:
        log.info("Pipeline completed successfully.")
        log.info(f"Full log: {PIPELINE_LOG}")
    log.info(sep)


if __name__ == "__main__":
    sys.exit(main())
