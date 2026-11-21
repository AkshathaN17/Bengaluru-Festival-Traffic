#!/usr/bin/env python3
"""
08_load_mysql.py
================
Loads processed datasets into the MySQL database 'bengaluru_festival_demand'
in strict dependency order:
  1. source_registry
  2. locations
  3. date_dimension (2022-01-01 to 2024-12-31)
  4. festival_calendar
  5. long_weekend_calendar
  6. demand_weekly (if available)
  7. text_articles (if available)
  8. weather_hourly (chunked, 10,000 rows per batch)

If MySQL is unavailable or credentials are not configured, the script logs
actionable setup instructions, generates data/reports/mysql_setup_guide.md,
and exits cleanly without crashing the pipeline.

Usage:
  python scripts/08_load_mysql.py [OPTIONS]

Options:
  --env-file PATH    Path to custom .env file
  --skip-load        Skip actual DB loading
  --dry-run          Test connection and schema without inserting rows
  --batch-size INT   Batch size for chunked inserts (default: 10000)
"""

import argparse
import csv
import json
import logging
import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

# ---------------------------------------------------------------------------
# Paths and Constants
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = PROJECT_ROOT / "sql"
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
REPORTS_DIR = DATA_DIR / "reports"
LOGS_DIR = PROJECT_ROOT / "logs"

LOGS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Logging Setup (Never log passwords)
# ---------------------------------------------------------------------------
LOG_FILE = LOGS_DIR / "mysql_loading.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("load_mysql")

# ---------------------------------------------------------------------------
# Representative Bengaluru Locations (Coordinate-based extraction points)
# ---------------------------------------------------------------------------
BENGALURU_LOCATIONS = [
    {
        "location_id": "central",
        "location_name": "Central Bengaluru (MG Road / Vidhana Soudha)",
        "latitude": 12.9716,
        "longitude": 77.5946,
        "city": "Bengaluru",
        "state": "Karnataka",
        "country": "India",
        "location_type": "coordinate-based extraction point",
    },
    {
        "location_id": "hebbal",
        "location_name": "Hebbal (North Bengaluru)",
        "latitude": 13.0350,
        "longitude": 77.5970,
        "city": "Bengaluru",
        "state": "Karnataka",
        "country": "India",
        "location_type": "coordinate-based extraction point",
    },
    {
        "location_id": "whitefield",
        "location_name": "Whitefield (East Bengaluru / Tech Corridor)",
        "latitude": 12.9698,
        "longitude": 77.7500,
        "city": "Bengaluru",
        "state": "Karnataka",
        "country": "India",
        "location_type": "coordinate-based extraction point",
    },
    {
        "location_id": "silk_board",
        "location_name": "Silk Board (South Bengaluru / Transit Hub)",
        "latitude": 12.9170,
        "longitude": 77.6220,
        "city": "Bengaluru",
        "state": "Karnataka",
        "country": "India",
        "location_type": "coordinate-based extraction point",
    },
    {
        "location_id": "yeshwanthpur",
        "location_name": "Yeshwanthpur (North-West Bengaluru)",
        "latitude": 13.0230,
        "longitude": 77.5500,
        "city": "Bengaluru",
        "state": "Karnataka",
        "country": "India",
        "location_type": "coordinate-based extraction point",
    },
    {
        "location_id": "kengeri",
        "location_name": "Kengeri (South-West Bengaluru)",
        "latitude": 12.9080,
        "longitude": 77.4870,
        "city": "Bengaluru",
        "state": "Karnataka",
        "country": "India",
        "location_type": "coordinate-based extraction point",
    },
]


def generate_date_dimension(start_date: str = "2022-01-01", end_date: str = "2024-12-31") -> pd.DataFrame:
    """Generate daily calendar records for 2022-2024."""
    curr = datetime.strptime(start_date, "%Y-%m-%d").date()
    stop = datetime.strptime(end_date, "%Y-%m-%d").date()
    rows = []
    while curr <= stop:
        # Monday is 0, Sunday is 6
        dow = curr.weekday()
        week_start = curr - timedelta(days=dow)
        week_end = week_start + timedelta(days=6)
        iso_year, iso_week, _ = curr.isocalendar()
        rows.append({
            "date_key": curr.strftime("%Y-%m-%d"),
            "year": curr.year,
            "month": curr.month,
            "day": curr.day,
            "day_of_week": dow,
            "week_number": iso_week,
            "week_start": week_start.strftime("%Y-%m-%d"),
            "week_end": week_end.strftime("%Y-%m-%d"),
            "is_weekend": 1 if dow in (5, 6) else 0,
            "quarter": (curr.month - 1) // 3 + 1,
            "month_name": curr.strftime("%B"),
            "day_name": curr.strftime("%A"),
        })
        curr += timedelta(days=1)
    return pd.DataFrame(rows)


def get_db_engine(env_file: Optional[Path] = None) -> Tuple[Optional[Engine], str]:
    """
    Connect to MySQL using credentials from .env.
    Returns (engine, error_message).
    Credentials are NEVER logged or printed.
    """
    if env_file and env_file.exists():
        load_dotenv(dotenv_path=env_file)
    else:
        load_dotenv(dotenv_path=PROJECT_ROOT / ".env")

    host = os.getenv("MYSQL_HOST")
    port = os.getenv("MYSQL_PORT", "3306")
    user = os.getenv("MYSQL_USER")
    pwd = os.getenv("MYSQL_PASSWORD")
    db = os.getenv("MYSQL_DATABASE", "bengaluru_festival_demand")

    if not all([host, user, pwd]):
        return None, "Missing MySQL connection parameters (MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD)."

    try:
        # Initial connection without database to create DB if needed
        base_url = f"mysql+pymysql://{user}:{pwd}@{host}:{port}/?charset=utf8mb4"
        engine = create_engine(base_url, connect_args={"connect_timeout": 5})
        with engine.connect() as conn:
            conn.execute(text(f"CREATE DATABASE IF NOT EXISTS `{db}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"))
            conn.commit()
        engine.dispose()

        # Connect directly to target database
        db_url = f"mysql+pymysql://{user}:{pwd}@{host}:{port}/{db}?charset=utf8mb4"
        target_engine = create_engine(db_url, pool_pre_ping=True, connect_args={"connect_timeout": 5})
        with target_engine.connect() as conn:
            conn.execute(text("SELECT 1;"))
        return target_engine, ""
    except Exception as exc:
        return None, f"Could not connect to MySQL at {host}:{port} ({type(exc).__name__}: {str(exc).splitlines()[0]})"


def execute_sql_file(engine: Engine, sql_file_path: Path) -> bool:
    """Execute semicolon-delimited statements from an SQL file."""
    if not sql_file_path.exists():
        logger.error(f"SQL file not found: {sql_file_path}")
        return False

    logger.info(f"Executing SQL file: {sql_file_path.name}")
    content = sql_file_path.read_text(encoding="utf-8")
    statements = [stmt.strip() for stmt in content.split(";") if stmt.strip()]

    with engine.connect() as conn:
        for stmt in statements:
            # Skip USE statement if using bound database
            if stmt.upper().startswith("USE "):
                continue
            try:
                conn.execute(text(stmt))
            except Exception as e:
                # Ignore duplicate index errors
                if "Duplicate key name" in str(e) or "already exists" in str(e):
                    continue
                logger.warning(f"Warning in statement from {sql_file_path.name}: {e}")
        conn.commit()
    return True


def write_setup_guide(error_msg: str) -> None:
    """Write an actionable MySQL setup guide for the user."""
    guide_path = REPORTS_DIR / "mysql_setup_guide.md"
    guide_content = f"""# MySQL Database Setup & Loading Guide

### Current Connection Status
- **Status:** Offline / Not Connected
- **Detail:** {error_msg}

The data engineering pipeline has successfully gathered, processed, and validated all tabular datasets in `data/processed/`.
To load them into MySQL 8.0, follow these steps:

---

## 1. Prerequisites
Ensure MySQL 8.0 server is installed and running:
```bash
# Verify MySQL service status (Windows PowerShell)
Get-Service -Name MySQL*
# Or start MySQL service
net start MySQL80
```

## 2. Configure Credentials
Create a `.env` file in the project root:
```env
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_actual_password
MYSQL_DATABASE=bengaluru_festival_demand
LOG_LEVEL=INFO
```

## 3. Automated Loading
Once `.env` is configured, run:
```bash
python scripts/08_load_mysql.py
```

## 4. Manual SQL Loading (Alternative)
You can also run the SQL scripts directly using the MySQL CLI:
```bash
mysql -u root -p < sql/01_create_database.sql
mysql -u root -p bengaluru_festival_demand < sql/02_create_tables.sql
mysql -u root -p bengaluru_festival_demand < sql/03_indexes.sql
mysql -u root -p bengaluru_festival_demand < sql/05_data_dictionary.sql
```
And import the CSV files from `data/processed/` using MySQL `LOAD DATA INFILE`.
"""
    guide_path.write_text(guide_content, encoding="utf-8")
    logger.info(f"Saved MySQL setup guide to: {guide_path}")


def load_locations(engine: Engine) -> int:
    """Load representative Bengaluru coordinate locations."""
    df = pd.DataFrame(BENGALURU_LOCATIONS)
    with engine.begin() as conn:
        for _, row in df.iterrows():
            stmt = text("""
                INSERT INTO locations (location_id, location_name, latitude, longitude, city, state, country, location_type)
                VALUES (:location_id, :location_name, :latitude, :longitude, :city, :state, :country, :location_type)
                ON DUPLICATE KEY UPDATE location_name=VALUES(location_name), latitude=VALUES(latitude), longitude=VALUES(longitude);
            """)
            conn.execute(stmt, row.to_dict())
    logger.info(f"Loaded {len(df)} locations.")
    return len(df)


def load_date_dimension(engine: Engine) -> int:
    """Load calendar date dimension 2022-2024."""
    df = generate_date_dimension("2022-01-01", "2024-12-31")
    with engine.begin() as conn:
        for chunk in [df[i:i+500] for i in range(0, len(df), 500)]:
            for _, row in chunk.iterrows():
                stmt = text("""
                    INSERT IGNORE INTO date_dimension
                    (date_key, year, month, day, day_of_week, week_number, week_start, week_end, is_weekend, quarter, month_name, day_name)
                    VALUES (:date_key, :year, :month, :day, :day_of_week, :week_number, :week_start, :week_end, :is_weekend, :quarter, :month_name, :day_name);
                """)
                conn.execute(stmt, row.to_dict())
    logger.info(f"Loaded {len(df)} date dimension records.")
    return len(df)


def load_festival_calendar(engine: Engine) -> int:
    csv_path = PROCESSED_DIR / "festival_calendar.csv"
    if not csv_path.exists():
        logger.warning(f"File not found: {csv_path}")
        return 0
    df = pd.read_csv(csv_path)
    df = df.where(pd.notnull(df), None)
    with engine.begin() as conn:
        for _, row in df.iterrows():
            stmt = text("""
                INSERT INTO festival_calendar
                (event_id, event_name, event_date, event_type, festival_category, state, official_holiday_flag, start_date, end_date, duration_days, source_url, verification_status, notes)
                VALUES (:event_id, :event_name, :event_date, :event_type, :festival_category, :state, :official_holiday_flag, :start_date, :end_date, :duration_days, :source_url, :verification_status, :notes)
                ON DUPLICATE KEY UPDATE event_name=VALUES(event_name), event_date=VALUES(event_date);
            """)
            conn.execute(stmt, row.to_dict())
    logger.info(f"Loaded {len(df)} festival calendar records.")
    return len(df)


def load_long_weekend_calendar(engine: Engine) -> int:
    csv_path = PROCESSED_DIR / "long_weekend_calendar.csv"
    if not csv_path.exists():
        logger.warning(f"File not found: {csv_path}")
        return 0
    df = pd.read_csv(csv_path)
    df = df.where(pd.notnull(df), None)
    with engine.begin() as conn:
        for _, row in df.iterrows():
            d = row.to_dict()
            # Ensure JSON fields are stringified JSON
            for field in ["official_holiday_dates", "bridge_leave_dates"]:
                if d.get(field) and not isinstance(d[field], str):
                    d[field] = json.dumps(d[field])
                elif not d.get(field):
                    d[field] = None
            stmt = text("""
                INSERT INTO long_weekend_calendar
                (period_start, period_end, duration_days, includes_official_holiday, official_holiday_dates, is_bridge_leave, bridge_leave_dates, festival_overlap, notes)
                VALUES (:period_start, :period_end, :duration_days, :includes_official_holiday, :official_holiday_dates, :is_bridge_leave, :bridge_leave_dates, :festival_overlap, :notes);
            """)
            conn.execute(stmt, d)
    logger.info(f"Loaded {len(df)} long weekend records.")
    return len(df)


def load_demand_weekly(engine: Engine) -> int:
    csv_path = PROCESSED_DIR / "google_trends_cleaned.csv"
    if not csv_path.exists():
        logger.info("Google Trends cleaned CSV not found — skipping demand_weekly loading.")
        return 0
    df = pd.read_csv(csv_path)
    df = df.where(pd.notnull(df), None)
    with engine.begin() as conn:
        for chunk in [df[i:i+1000] for i in range(0, len(df), 1000)]:
            for _, row in chunk.iterrows():
                stmt = text("""
                    INSERT IGNORE INTO demand_weekly
                    (week_start, week_end, keyword, demand_category, geo, interest_value, source, source_file, collected_at)
                    VALUES (:week_start, :week_end, :keyword, :demand_category, :geo, :interest_value, :source, :source_file, :collected_at);
                """)
                conn.execute(stmt, row.to_dict())
    logger.info(f"Loaded {len(df)} demand_weekly records.")
    return len(df)


def load_text_articles(engine: Engine) -> int:
    csv_path = PROCESSED_DIR / "gdelt_articles_cleaned.csv"
    if not csv_path.exists():
        logger.info("GDELT cleaned articles CSV not found — skipping text_articles loading.")
        return 0
    df = pd.read_csv(csv_path)
    df = df.where(pd.notnull(df), None)
    with engine.begin() as conn:
        for chunk in [df[i:i+1000] for i in range(0, len(df), 1000)]:
            for _, row in chunk.iterrows():
                stmt = text("""
                    INSERT IGNORE INTO text_articles
                    (article_id, title, url, domain, published_at, observed_at, query_keyword, festival_name, topic, language, collected_at, relevance_flag, source)
                    VALUES (:article_id, :title, :url, :domain, :published_at, :observed_at, :query_keyword, :festival_name, :topic, :language, :collected_at, :relevance_flag, :source);
                """)
                conn.execute(stmt, row.to_dict())
    logger.info(f"Loaded {len(df)} text_articles records.")
    return len(df)


def load_weather_hourly(engine: Engine, batch_size: int = 10000) -> int:
    csv_path = PROCESSED_DIR / "weather_cleaned.csv"
    if not csv_path.exists():
        logger.warning(f"File not found: {csv_path}")
        return 0
    logger.info(f"Loading weather_hourly from {csv_path} in chunks of {batch_size}...")
    total_loaded = 0
    for chunk in pd.read_csv(csv_path, chunksize=batch_size):
        chunk = chunk.where(pd.notnull(chunk), None)
        with engine.begin() as conn:
            for _, row in chunk.iterrows():
                stmt = text("""
                    INSERT IGNORE INTO weather_hourly
                    (location_id, timestamp_ist, temperature_2m, relative_humidity_2m, precipitation, rain, wind_speed_10m, weather_code, data_quality_flag, source, collected_at)
                    VALUES (:location_id, :timestamp_ist, :temperature_2m, :relative_humidity_2m, :precipitation, :rain, :wind_speed_10m, :weather_code, :data_quality_flag, :source, :collected_at);
                """)
                conn.execute(stmt, row.to_dict())
        total_loaded += len(chunk)
        logger.info(f"Inserted {total_loaded} weather records so far...")
    return total_loaded


def load_source_registry(engine: Engine) -> int:
    reg_csv = REPORTS_DIR / "source_register.csv"
    if not reg_csv.exists():
        return 0
    df = pd.read_csv(reg_csv)
    df = df.where(pd.notnull(df), None)
    with engine.begin() as conn:
        for _, row in df.iterrows():
            d = row.to_dict()
            stmt = text("""
                INSERT INTO source_registry
                (source_name, source_url, geo_scope, record_count, license_info, limitations, collection_status)
                VALUES (:source_name, :source_url, :geo_scope, :record_count, :license, :limitations, :collection_status);
            """)
            conn.execute(stmt, {
                "source_name": d.get("source_name"),
                "source_url": d.get("source_url"),
                "geo_scope": d.get("geo_scope"),
                "record_count": d.get("record_count"),
                "license": d.get("license"),
                "limitations": d.get("limitations"),
                "collection_status": d.get("collection_status"),
            })
    logger.info(f"Loaded {len(df)} source registry records.")
    return len(df)


def run_sql_validations(engine: Engine) -> None:
    val_file = SQL_DIR / "04_validation_queries.sql"
    if not val_file.exists():
        return
    logger.info("Executing SQL validation queries...")
    content = val_file.read_text(encoding="utf-8")
    statements = [stmt.strip() for stmt in content.split(";") if stmt.strip() and not stmt.strip().upper().startswith("USE")]
    with engine.connect() as conn:
        for idx, stmt in enumerate(statements, 1):
            try:
                res = conn.execute(text(stmt))
                if res.returns_rows:
                    rows = res.fetchall()
                    logger.info(f"Query {idx} returned {len(rows)} row(s): {rows[:3]}")
            except Exception as e:
                logger.warning(f"Validation query {idx} exception: {e}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Load processed data into MySQL")
    parser.add_argument("--env-file", type=Path, default=None, help="Path to .env file")
    parser.add_argument("--skip-load", action="store_true", help="Skip database loading")
    parser.add_argument("--dry-run", action="store_true", help="Test connection only")
    parser.add_argument("--batch-size", type=int, default=10000, help="Batch size for chunked insert")
    args = parser.parse_args()

    if args.skip_load:
        logger.info("--skip-load specified. Skipping MySQL loading.")
        return 0

    engine, err = get_db_engine(args.env_file)
    if not engine:
        logger.warning(f"MySQL is not accessible: {err}")
        write_setup_guide(err)
        logger.info("All processed CSV data files and SQL schema scripts are ready in data/processed/ and sql/.")
        return 0

    logger.info("Successfully connected to MySQL database.")

    # 1. Execute schema creation files
    for sql_file in ["01_create_database.sql", "02_create_tables.sql", "03_indexes.sql", "05_data_dictionary.sql"]:
        execute_sql_file(engine, SQL_DIR / sql_file)

    if args.dry_run:
        logger.info("Dry run complete. Schema initialized, data loading skipped.")
        return 0

    # 2. Load data in dependency order
    load_source_registry(engine)
    load_locations(engine)
    load_date_dimension(engine)
    load_festival_calendar(engine)
    load_long_weekend_calendar(engine)
    load_demand_weekly(engine)
    load_text_articles(engine)
    load_weather_hourly(engine, batch_size=args.batch_size)

    # 3. Run validation queries
    run_sql_validations(engine)
    logger.info("MySQL database loading and validation completed successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
