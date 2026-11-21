# Bengaluru Festival Demand — Data Quality Report

_Generated: 2026-11-21 05:50 UTC_

## Executive Summary

**Overall status:** ⚠️ WARNING

| Total checks | PASS | FAIL | WARNING |
|---|---|---|---|
| 31 | 30 | 0 | 1 |

## Table Row Counts

| Table | Row Count | Available |
|---|---|---|
| weather | 157,824 | Yes |
| google_trends | 0 | No |
| gdelt | 778 | Yes |
| festival_calendar | 51 | Yes |

## Weather

| Check | Status | Detail |
|---|---|---|
| Weather file loaded | ✅ PASS | 157,824 rows |
| Weather hourly coverage [central] | ✅ PASS | expected=26,304 actual=26,304 gap=0.0% |
| Weather hourly coverage [hebbal] | ✅ PASS | expected=26,304 actual=26,304 gap=0.0% |
| Weather hourly coverage [whitefield] | ✅ PASS | expected=26,304 actual=26,304 gap=0.0% |
| Weather hourly coverage [silk_board] | ✅ PASS | expected=26,304 actual=26,304 gap=0.0% |
| Weather hourly coverage [yeshwanthpur] | ✅ PASS | expected=26,304 actual=26,304 gap=0.0% |
| Weather hourly coverage [kengeri] | ✅ PASS | expected=26,304 actual=26,304 gap=0.0% |
| Weather invalid values [central] | ✅ PASS | 0 flagged (0.0%) |
| Weather invalid values [hebbal] | ✅ PASS | 0 flagged (0.0%) |
| Weather invalid values [whitefield] | ✅ PASS | 0 flagged (0.0%) |
| Weather invalid values [silk_board] | ✅ PASS | 0 flagged (0.0%) |
| Weather invalid values [yeshwanthpur] | ✅ PASS | 0 flagged (0.0%) |
| Weather invalid values [kengeri] | ✅ PASS | 0 flagged (0.0%) |
| weather duplicate PKs | ✅ PASS | No duplicates on ['location_id', 'timestamp_ist'] |
| weather date range | ✅ PASS | actual 2022-01-01 00:00:00+00:00 → 2024-12-31 23:00:00+00:00 | expected 2022-01-01 → 2024-12-31 |

## Google Trends

| Check | Status | Detail |
|---|---|---|
| Google Trends file | ⚠️ WARNING | google_trends_cleaned.csv not found |

## GDELT Articles

| Check | Status | Detail |
|---|---|---|
| GDELT file loaded | ✅ PASS | 778 rows |
| GDELT article count | ✅ PASS | 778 articles |
| GDELT missing titles | ✅ PASS | 0 articles missing title |
| GDELT missing URLs | ✅ PASS | 0 articles missing URL |
| GDELT duplicate URLs | ✅ PASS | 0 duplicate URLs |
| GDELT query coverage | ✅ PASS | 16/16 query files present |
| gdelt duplicate PKs | ✅ PASS | No duplicates on ['url'] |
| gdelt date range | ✅ PASS | actual 2009-10-17 07:00:00+00:00 → 2026-11-21 04:48:29+00:00 | expected 2022-01-01 → 2026-11-21 |

## Festival Calendar

| Check | Status | Detail |
|---|---|---|
| Festival calendar loaded | ✅ PASS | 51 events |
| Festival calendar validation_status | ✅ PASS | 0 events with FAIL status |
| Festival calendar source URLs | ✅ PASS | 0 events missing source URL |
| Festival calendar multi-day events | ✅ PASS | 9 multi-day events |
| festival_calendar duplicate PKs | ✅ PASS | No duplicates on ['event_id'] |

## Referential Integrity

| Check | Status | Detail |
|---|---|---|
| Weather location_ids valid | ✅ PASS | All location_ids valid |
| GDELT domain extracted from URL | ✅ PASS | 0 rows with URL but no domain |

## Missingness Summary (Top 20 by null %)

| Table | Column | Null Count | Null % |
|---|---|---|---|
| weather | location_id | 0 | 0.0% |
| weather | year | 0 | 0.0% |
| weather | latitude | 0 | 0.0% |
| weather | longitude | 0 | 0.0% |
| weather | elevation_m | 0 | 0.0% |
| weather | timestamp_raw | 0 | 0.0% |
| weather | temperature_2m | 0 | 0.0% |
| weather | relative_humidity_2m | 0 | 0.0% |
| weather | precipitation | 0 | 0.0% |
| weather | rain | 0 | 0.0% |
| weather | wind_speed_10m | 0 | 0.0% |
| weather | weather_code | 0 | 0.0% |
| weather | timestamp_ist | 0 | 0.0% |
| weather | data_quality_flag | 0 | 0.0% |
| gdelt | article_id | 0 | 0.0% |
| gdelt | title | 0 | 0.0% |
| gdelt | url | 0 | 0.0% |
| gdelt | domain | 0 | 0.0% |
| gdelt | published_at | 0 | 0.0% |
| gdelt | observed_at | 0 | 0.0% |

## Cleaning / Collection Log

| Source | In | Out | Flagged | Duplicated | Issues |
|---|---|---|---|---|---|
| weather | 157,824 | 157,824 | 0 | 0 | 0 |
| google_trends | 0 | 0 | 0 | 0 | 1 |
| gdelt | 778 | 778 | 0 | 0 | 0 |
| festival_calendar | 51 | 51 | 0 | 0 | 0 |

## Recommendations

1. **1 WARNING checks** — investigate before modelling; may indicate data gaps or collection issues.
2. Re-run `02_collect_weather.py` for any location with >5% gap in hourly coverage.
3. Verify Google Trends data is scoped to India/Karnataka only.
4. GDELT data covers only the recent ~3-month API window; supplement with NewsAPI or Common Crawl for historical coverage.
5. Festival calendar should be reviewed annually for date accuracy.
6. Re-run `06_clean_all_data.py` after any raw data refresh before modelling.

---
_End of report_