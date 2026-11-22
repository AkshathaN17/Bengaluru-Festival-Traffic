# Bengaluru Festival Demand — Data Engineering Project

> **Academic project** · Data collected for research purposes only · See [License](#license) section

---

## Table of Contents

1. [Project Description](#project-description)
2. [Research Question](#research-question)
3. [Data Engineering Scope](#data-engineering-scope)
4. [Data Sources (A–D)](#data-sources-a-d)
5. [Geographic Coverage](#geographic-coverage)
6. [Time Coverage](#time-coverage)
7. [Known Limitations](#known-limitations)
8. [Directory Structure](#directory-structure)
9. [Installation](#installation)
10. [MySQL Setup](#mysql-setup)
11. [Configuration](#configuration)
12. [Running Individual Scripts](#running-individual-scripts)
13. [Running the Full Pipeline](#running-the-full-pipeline)
14. [Pipeline Flags](#pipeline-flags)
15. [Google Trends Manual Download](#google-trends-manual-download)
16. [Database Schema](#database-schema)
17. [Data Dictionary](#data-dictionary)
18. [Reproducibility Notes](#reproducibility-notes)
19. [License](#license)

---

## Project Description

This project builds a **multi-source, MySQL-backed data warehouse** tracking
indicators of consumer demand, mobility, and media interest in Bengaluru
(Karnataka, India) across a three-year window (2022–2024).

Four complementary data sources are collected, cleaned, validated, and loaded
into a normalised relational schema so that researchers can study how
Bengaluru's public festivals and long-weekend calendar correlates with
observable signals — weather conditions, online search interest, and news
article volume — without access to proprietary transaction or mobility data.

---

## Research Question

> **How do major public festivals and long-weekend periods in Bengaluru (2022–2024)
> correlate with observable demand signals — specifically weather conditions,
> Google Search interest, and volume of festival-related news articles?**

The project **collects and structures data** to enable this analysis; it does
**not** answer the question. Statistical modelling is left to downstream research.

---

## Data Engineering Scope

### What this project DOES

| Task | Detail |
|------|--------|
| **Collect** raw data from 4 sources | Open-Meteo API, GDELT DOC API, Google Trends (manual), government calendar |
| **Stage** raw data | Flattened JSON → CSV in `data/staging/` |
| **Clean** | Deduplication, type coercion, null handling, unit standardisation |
| **Validate** | Row counts, date-range checks, schema conformance, duplicate detection |
| **Load** | Insert into MySQL 8 relational schema (8 tables) |
| **Document** | Data dictionary, metadata JSONs per source, pipeline log |

### What this project does NOT do

- Statistical modelling or causal analysis
- Predictive or machine-learning tasks
- Real-time / streaming data ingestion
- Scraping of proprietary datasets (Swiggy, Zomato, Ola, etc.)
- Payment or transaction data collection
- Full article text retrieval (GDELT provides metadata only)

---

## Data Sources (A–D)

### Source A — Open-Meteo Historical Weather API

| Field | Detail |
|-------|--------|
| **URL** | <https://archive-api.open-meteo.com/v1/archive> |
| **License** | [Creative Commons CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) — free for academic and commercial use |
| **Access** | Free, no API key required |
| **Variables collected** | `temperature_2m`, `relative_humidity_2m`, `precipitation`, `rain`, `wind_speed_10m`, `weather_code` |
| **Granularity** | Hourly |
| **Coverage** | 6 Bengaluru coordinates, 2022-01-01 to 2024-12-31 |
| **Limitation** | Coordinate-based interpolation from ERA5 reanalysis; **not** official IMD weather-station data |

### Source B — GDELT DOC API v2

| Field | Detail |
|-------|--------|
| **URL** | <https://api.gdeltproject.org/api/v2/doc/doc> |
| **License** | Open / Public domain — no redistribution restrictions |
| **Access** | Free, no API key; rate-limited (2 s between requests) |
| **Data collected** | Article metadata: title, URL, domain, publication date, tone, language, country |
| **Limitation** | **Rolling ~3-month window** — historical articles older than ~90 days are typically unavailable. Full article text is **not** provided; only metadata. Articles reflect a snapshot of what was indexed near the collection date (≈ 2026-08-01 to 2026-11-21). |

### Source C — Google Trends

| Field | Detail |
|-------|--------|
| **URL** | <https://trends.google.com/trends/explore> |
| **License** | [Google Terms of Service](https://policies.google.com/terms) — research/academic use; **do not redistribute** raw CSV exports |
| **Access** | Manual browser download (no public bulk API) |
| **Data collected** | Weekly relative search-interest scores (0–100) per keyword |
| **Limitation** | Scores represent **search interest relative to the peak in the selected period**, not absolute query volumes or transaction counts. Each keyword series is **independently normalised** — a score of 60 for "Diwali shopping" cannot be directly compared to a score of 60 for "Bengaluru traffic". |

### Source D — Festival Calendar (manually compiled)

| Field | Detail |
|-------|--------|
| **URL** | <https://www.india.gov.in>, Karnataka government notifications |
| **License** | Public domain — government gazette / official holiday lists |
| **Access** | Manual compilation and verification |
| **Data collected** | Festival name, date, type (national/state/regional/long-weekend), is_public_holiday flag |
| **Limitation** | Manually verified; human error possible. Dates sourced from official calendars but interpreted locally. |

---

## Geographic Coverage

Six representative coordinates within the Bengaluru urban area are used for
weather data collection. These are **not** official meteorological stations;
they are reference points chosen to capture spatial variation across the city.

| Location ID | Description | Latitude | Longitude |
|-------------|-------------|----------|-----------|
| `central` | City centre (MG Road area) | 12.9716 | 77.5946 |
| `hebbal` | North Bengaluru (Hebbal) | 13.0350 | 77.5970 |
| `whitefield` | East Bengaluru (Whitefield IT hub) | 12.9698 | 77.7500 |
| `silk_board` | South-East (Silk Board junction) | 12.9170 | 77.6220 |
| `yeshwanthpur` | North-West (Yeshwanthpur industrial) | 13.0230 | 77.5500 |
| `kengeri` | West Bengaluru (Kengeri) | 12.9080 | 77.4870 |

Weather values are collected independently per coordinate. No spatial
interpolation or averaging is performed in this project.

---

## Time Coverage

| Source | Start | End | Granularity |
|--------|-------|-----|-------------|
| Weather | 2022-01-01 | 2024-12-31 | Hourly |
| Google Trends | 2022-01-01 | 2024-12-31 | Weekly |
| GDELT | Rolling ~3-month window | — | Article-level (daily) |
| Festival Calendar | 2022-01-01 | 2024-12-31 | Daily |

> [!NOTE]
> GDELT's rolling window means historical festival seasons (2022–2024) are
> generally **not** available via the API. The GDELT data reflects a contemporaneous
> snapshot of Bengaluru-related festival news from near the collection date.

---

## Known Limitations

### Google Trends

- **Search interest, not transactions.** Scores measure relative popularity of
  search queries, not purchases, footfall, or transport usage.
- **Independent normalisation.** Each downloaded CSV is normalised to its own
  peak (100). Do not compare numeric scores across different keyword files.
- **Manual download required.** Google does not offer a public bulk-download API
  for historical Trends data. See [Google Trends Manual Download](#google-trends-manual-download).
- **Geographic resolution.** "India" or "Bengaluru metro" filters available, but
  exact sub-city data is limited.

### GDELT

- **Rolling ~3-month window.** The free DOC API returns articles within roughly
  the last 90 days relative to the collection date. This project was collected
  in late 2026; festivals from 2022–2024 are **not** retrievable.
- **Metadata only.** Full article body text is not available via the API.
- **English-language bias.** GDELT indexes predominantly English-language sources;
  Kannada or other regional-language coverage is minimal.

### Open-Meteo

- **Reanalysis data, not station data.** Values are derived from ERA5 atmospheric
  reanalysis interpolated to the specified coordinate. They may differ from
  on-the-ground station readings.
- **No IMD validation.** This project does not cross-check with India
  Meteorological Department records.

### Festival Calendar

- **Manual compilation.** Dates were sourced from government holiday lists and
  manually verified, but errors are possible.
- **Local vs. national scope.** Some festivals are Karnataka-specific; national
  holidays observed differently across regions may need local verification.

### MySQL Requirement

- MySQL 8.x is required. The schema uses `JSON` columns and window functions
  not available in MySQL 5.x.
- If MySQL is unavailable, SQL scripts can be run manually (see [MySQL Setup](#mysql-setup)).

---

## Directory Structure

```
bengaluru_festival_demand/
├── .env.example                  # Template — copy to .env and fill credentials
├── requirements.txt              # Python dependencies
├── README.md                     # This file
│
├── data/
│   ├── raw/
│   │   ├── weather/              # Raw JSON responses from Open-Meteo API
│   │   │   └── metadata_*.json   # Per-location collection metadata
│   │   ├── gdelt/                # Raw JSON per GDELT query + collection log
│   │   ├── google_trends/        # ← MANUAL DOWNLOAD: place CSVs here
│   │   └── festival_calendar/    # Raw festival/holiday source files
│   ├── staging/                  # Flattened, lightly transformed CSVs
│   │   ├── weather_flat_*.csv
│   │   ├── gdelt_articles_flat.csv
│   │   └── google_trends_flat.csv
│   ├── processed/                # Cleaned, validated CSVs ready for loading
│   │   ├── weather_cleaned.csv
│   │   ├── gdelt_articles_cleaned.csv
│   │   ├── google_trends_cleaned.csv
│   │   └── festival_calendar_cleaned.csv
│   └── reports/                  # Validation reports and row-count summaries
│       ├── table_row_counts.csv
│       ├── validation_report.json
│       └── data_quality_summary.csv
│
├── logs/
│   ├── pipeline.log              # Full pipeline run log
│   ├── weather_collection.log
│   ├── gdelt_collection.log
│   └── data_cleaning.log
│
├── scripts/
│   ├── 01_check_environment.py   # Pre-flight checks
│   ├── 02_collect_weather.py     # Open-Meteo collection
│   ├── 03_collect_gdelt.py       # GDELT article metadata
│   ├── 04_process_google_trends.py  # Parse manual Trends CSVs
│   ├── 05_build_festival_calendar.py
│   ├── 06_clean_all_data.py
│   ├── 07_validate_data.py
│   ├── 08_load_mysql.py
│   └── 09_run_pipeline.py        # ← Full pipeline entry point
│
└── sql/
    ├── 01_create_database.sql
    ├── 02_create_tables.sql
    ├── 03_indexes.sql
    ├── 04_validation_queries.sql
    └── 05_data_dictionary.sql
```

---

## Installation

### Prerequisites

- **Python 3.8 or later** (`python --version`)
- **pip** (bundled with Python 3.8+)
- **MySQL 8.x** (optional — see [MySQL Setup](#mysql-setup))
- **Git** (to clone the repository)

### Steps

```bash
# 1. Clone or unzip the project
cd "e:/Desktop/8PM Problem"

# 2. (Recommended) Create a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 3. Install Python dependencies
pip install -r requirements.txt
```

#### `requirements.txt` packages

| Package | Purpose |
|---------|---------|
| `pandas` | DataFrame manipulation and CSV I/O |
| `requests` | HTTP client for Open-Meteo and GDELT APIs |
| `tenacity` | Retry logic with exponential backoff |
| `sqlalchemy` | Database ORM / connection layer |
| `pymysql` | MySQL driver for SQLAlchemy |
| `python-dotenv` | Load `.env` credentials at runtime |
| `tqdm` | Progress bars for long-running loops |
| `pytz` | Timezone handling (Asia/Kolkata) |
| `numpy` | Numerical operations |

---

## MySQL Setup

> [!IMPORTANT]
> MySQL 8.x is required. The schema uses `JSON` columns not available in MySQL 5.x.

### Option A — Automated (via `08_load_mysql.py`)

1. Install MySQL 8: <https://dev.mysql.com/downloads/mysql/>
2. Start the MySQL service.
3. Create a database user with appropriate privileges:

```sql
CREATE USER 'bfd_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON bengaluru_festival_demand.* TO 'bfd_user'@'localhost';
FLUSH PRIVILEGES;
```

4. Fill in `.env` (see [Configuration](#configuration)).
5. The script creates the database and all tables automatically.

### Option B — Manual SQL execution

If MySQL is unavailable or the automated step fails, run the scripts manually:

```bash
# Create the database
mysql -u root -p < sql/01_create_database.sql

# Create all tables
mysql -u root -p bengaluru_festival_demand < sql/02_create_tables.sql

# Create indexes
mysql -u root -p bengaluru_festival_demand < sql/03_indexes.sql

# Load data dictionary
mysql -u root -p bengaluru_festival_demand < sql/05_data_dictionary.sql
```

> [!TIP]
> On Windows, the MySQL client binary is typically at
> `C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe`. Add it to your PATH
> or use the full path prefix.

---

## Configuration

```bash
# Copy the template
cp .env.example .env   # Windows: copy .env.example .env
```

Edit `.env` and fill in your values:

```dotenv
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=bfd_user
MYSQL_PASSWORD=your_password_here
MYSQL_DATABASE=bengaluru_festival_demand
LOG_LEVEL=INFO
DATA_DIR=data
```

> [!CAUTION]
> Never commit `.env` to version control. It is listed in `.gitignore`.

---

## Running Individual Scripts

All scripts are in the `scripts/` directory and should be run from the
**project root** (`bengaluru_festival_demand/`).

| Script | Description | Typical runtime |
|--------|-------------|-----------------|
| `01_check_environment.py` | Pre-flight: Python version, packages, MySQL connectivity, directory structure, Google Trends file check | < 5 s |
| `02_collect_weather.py` | Fetches 3 years of hourly weather from Open-Meteo for 6 coordinates; saves raw JSON + staging CSV | 2–10 min |
| `03_collect_gdelt.py` | Queries GDELT DOC API for Bengaluru festival articles; respects cache | 3–8 min |
| `04_process_google_trends.py` | Parses manually downloaded Google Trends CSVs from `data/raw/google_trends/` | < 1 min |
| `05_build_festival_calendar.py` | Builds the festival and long-weekend calendar for 2022–2024 | < 1 min |
| `06_clean_all_data.py` | Deduplicates, coerces types, handles nulls across all staging CSVs | 1–3 min |
| `07_validate_data.py` | Runs schema, range, duplicate, and row-count checks; writes reports | < 1 min |
| `08_load_mysql.py` | Creates DB/tables and loads all processed CSVs into MySQL | 2–15 min |
| `09_run_pipeline.py` | **Full pipeline orchestrator** — runs 01–08 in sequence | Sum of above |

```bash
# Example: run a single script
python scripts/01_check_environment.py
python scripts/02_collect_weather.py --location central
python scripts/02_collect_weather.py --year-start 2022 --year-end 2024
python scripts/08_load_mysql.py --skip-load   # dry-run / SQL-only mode
```

---

## Running the Full Pipeline

```bash
# From the project root:
python scripts/09_run_pipeline.py
```

This runs all stages in order and prints a full summary at the end. Failed
stages are reported but do **not** abort subsequent stages (e.g. a GDELT
failure does not prevent calendar or MySQL loading steps from running).

---

## Pipeline Flags

| Flag | Effect |
|------|--------|
| `--skip-weather` | Skip Open-Meteo weather collection (use existing cache if present) |
| `--skip-gdelt` | Skip GDELT collection (use existing cache if present) |
| `--skip-trends` | Skip Google Trends processing (useful when CSVs not yet downloaded) |
| `--skip-calendar` | Skip festival-calendar build |
| `--skip-load` | Skip MySQL loading; still runs cleaning and validation |
| `--validate-only` | Run environment check and `07_validate_data.py` only — no collection or loading |

```bash
# Example: skip API calls, reload from existing cleaned data
python scripts/09_run_pipeline.py --skip-weather --skip-gdelt --skip-trends

# Example: validate without touching MySQL
python scripts/09_run_pipeline.py --validate-only

# Example: everything except MySQL
python scripts/09_run_pipeline.py --skip-load
```

---

## Google Trends Manual Download

> [!IMPORTANT]
> Google Trends data **must be downloaded manually** in a browser.
> There is no authorised bulk-download API.

### Step-by-step

1. Go to **<https://trends.google.com/trends/explore>**
2. Set the **location** to `India` (or `Bengaluru` metro if available for your keyword).
3. Set the **time range** to `2022-01-01 – 2024-12-31` (use "Custom time range").
4. Enter a **search term**, e.g. `Diwali Bengaluru`, `Ganesh Chaturthi Bangalore`, etc.
5. Click the **⬇ Download** button (top-right of the Interest over time chart).
6. Save the resulting CSV into `data/raw/google_trends/`.
7. Repeat for each keyword of interest.

### Suggested keywords

```
Diwali Bengaluru          Bangalore Diwali
Ganesh Chaturthi Bangalore  Dasara Bengaluru
Ugadi Bengaluru           Sankranti Bengaluru
Durga Puja Bengaluru      long weekend Bengaluru
Bengaluru traffic         Karnataka festival
```

### After downloading

Run:
```bash
python scripts/04_process_google_trends.py
```
or use the full pipeline (it auto-detects the CSVs).

---

## Database Schema

The MySQL database `bengaluru_festival_demand` contains **8 tables**:

| Table | Description | Primary Key |
|-------|-------------|-------------|
| `source_registry` | Catalogue of all data sources with metadata and license info | `source_id` |
| `locations` | 6 Bengaluru representative coordinates | `location_id` |
| `date_dimension` | Calendar table 2022-01-01 to 2024-12-31; day-of-week, month, quarter, is_weekend | `date_id` / `full_date` |
| `festival_calendar` | Festival and public holiday dates with type and long-weekend flags | `festival_id` |
| `long_weekend_calendar` | Long-weekend periods derived from festival_calendar | `lw_id` |
| `demand_weekly` | Weekly Google Trends search-interest scores per keyword | `demand_id` |
| `text_articles` | GDELT article metadata (title, URL, date, tone, domain) | `article_id` |
| `weather_hourly` | Hourly weather readings per location (temp, humidity, precipitation, wind) | `weather_id` |

### Key relationships

```
date_dimension  ←─ festival_calendar   (full_date FK)
date_dimension  ←─ long_weekend_calendar
date_dimension  ←─ demand_weekly       (week_start_date FK)
date_dimension  ←─ text_articles       (article_date FK)
locations       ←─ weather_hourly      (location_id FK)
source_registry ←─ weather_hourly      (source_id FK)
source_registry ←─ text_articles       (source_id FK)
source_registry ←─ demand_weekly       (source_id FK)
```

---

## Data Dictionary

Full column-level documentation is available in two locations:

1. **SQL** — `sql/05_data_dictionary.sql` — creates and populates a
   `data_dictionary` table with: `table_name`, `column_name`, `data_type`,
   `is_pk`, `is_fk`, `is_nullable`, `description`, `source_system`.

2. **Reports** — `data/reports/` — machine-readable CSV summaries generated
   by `07_validate_data.py` after each pipeline run:
   - `table_row_counts.csv`
   - `validation_report.json`
   - `data_quality_summary.csv`

---

## Analytical Visualizations & Case Study Findings

The analytical findings for Case Study B ("The 8 PM Problem") are distilled into 5 publication-grade figures saved to `reports/figures/` via `scripts/10_generate_visualizations.py`:

| Figure | Title & Operational Traffic Focus | Output Path |
|:---|:---|:---|
| **Chart 1** | **The 8 PM Problem: Peak Commute Traffic Collides Directly with Evening Convective Downpours**<br/>Dual-panel aligning the diurnal commuter congestion curve (82%–96% peak delay, speed dropping to 11.5 km/h) directly above the 157,824-hour precipitation probability heatmap. | `reports/figures/01_hour_weekday_rain_heatmap.png` |
| **Chart 2** | **Annual Arterial Traffic Stress Timeline: Diwali Drives Festive Peaks, While Christmas & Summer Vacations Fuel Major Secular Surges**<br/>Tracks weekly search mobility components alongside an empirical Composite Arterial Traffic Stress Index across 2022–2024, highlighting Diwali peaks, Christmas shopping/nightlife surges, and May summer outbound peaks. | `reports/figures/02_festival_demand_timeline.png` |
| **Chart 3** | **Day-by-Day Traffic Reshaping: Diwali Demands a 14-Day Staging Window, While Durga & Ganesh Compress Traffic Shocks into 72h**<br/>Normalized arterial traffic congestion index (0–100) from Day T-7 to T+3, mapping Phase 1 (Retail Gridlock), Phase 2 (Highway Exodus Jam), and Phase 3 (Festival Day Free-Flow with -60% drop). | `reports/figures/03_festival_day_by_day_trajectories.png` |
| **Chart 4** | **Spatial Corridor Vulnerability: Peak Commute Congestion & Downpour Exposure Across Bengaluru's 6 Key Arteries**<br/>2-panel comparison pairing peak rush congestion level (%) and rain speed collapse (<8 km/h at Silk Board/Whitefield) against downpour probability and volume (mm). | `reports/figures/04_spatial_corridor_vulnerability.png` |
| **Chart 5** | **Public Information Landscape: Media Narrative Focuses Heavily on Traffic Disruptions, Highway Exoduses, and Festive Advisories**<br/>2-panel audit of verified GDELT news articles: Panel A (Slate Navy) breaks down traffic incident types; Panel B (Forest Emerald) displays traffic crisis reports by festival window. | `reports/figures/05_gdelt_media_dynamics.png` |

---

## Reproducibility Notes

| Concern | Detail |
|---------|--------|
| **Weather data** | Open-Meteo historical API is stable; re-running should produce identical results for the same coordinates and date range. |
| **GDELT data** | **Not reproducible** after ~90 days. The rolling window means articles collected in November 2026 cannot be re-fetched in February 2027. The raw JSON cache in `data/raw/gdelt/` should be preserved. |
| **Google Trends** | Scores may shift slightly over time as Google re-normalises historical data. Download dates are recorded in `data/raw/google_trends/`. |
| **Festival calendar** | Fully deterministic; version-controlled in `scripts/05_build_festival_calendar.py`. |
| **Python environment** | Pin to `requirements.txt`. Run `pip freeze > requirements.lock` for exact version pinning. |
| **MySQL** | Schema is deterministic. `INSERT IGNORE` / `ON DUPLICATE KEY UPDATE` patterns make re-runs safe. |
| **Logs** | Full pipeline logs are written to `logs/pipeline.log` with UTC timestamps. |

> [!TIP]
> To fully reproduce this project from scratch, preserve the `data/raw/`
> directory (especially `data/raw/gdelt/`) as an archive — these raw files
> are the closest thing to a reproducible snapshot for time-sensitive sources.

---

## License

**Academic use only.**

This project was created for educational and research purposes. The code is
provided under the MIT License. Data collected from external sources is subject
to the terms of each source:

- **Open-Meteo**: CC BY 4.0 — attribution required
- **GDELT**: Public domain
- **Google Trends**: Google Terms of Service — do not redistribute CSV exports
- **Festival Calendar**: Public domain (government sources)

Attribution for Open-Meteo:
> Zippenfenig, P., et al. (2023). Open-Meteo.com Weather API [Computer software].
> Zenodo. <https://doi.org/10.5281/zenodo.7970649>. CC BY 4.0.

---

*Last updated: November 2026 · Project: Bengaluru Festival Demand · Academic use only*
