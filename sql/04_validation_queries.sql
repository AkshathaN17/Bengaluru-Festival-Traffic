-- =============================================================================
-- 04_validation_queries.sql
-- Bengaluru Festival Demand Project
-- Validation and data-quality checks to run after loading
-- =============================================================================

USE bengaluru_festival_demand;


-- ---------------------------------------------------------------------------
-- 1. ROW COUNTS — All tables
--    Quick sanity check that every table received records.
-- ---------------------------------------------------------------------------
SELECT 'source_registry'       AS table_name, COUNT(*) AS row_count FROM source_registry
UNION ALL
SELECT 'locations',                           COUNT(*)              FROM locations
UNION ALL
SELECT 'date_dimension',                      COUNT(*)              FROM date_dimension
UNION ALL
SELECT 'festival_calendar',                   COUNT(*)              FROM festival_calendar
UNION ALL
SELECT 'long_weekend_calendar',               COUNT(*)              FROM long_weekend_calendar
UNION ALL
SELECT 'demand_weekly',                       COUNT(*)              FROM demand_weekly
UNION ALL
SELECT 'text_articles',                       COUNT(*)              FROM text_articles
UNION ALL
SELECT 'weather_hourly',                      COUNT(*)              FROM weather_hourly
ORDER BY table_name;


-- ---------------------------------------------------------------------------
-- 2. DATE RANGES — Per relevant table
--    Confirms the date coverage matches the expected 2022-01-01 to 2024-12-31
--    collection window (weather, demand) and event dates (calendar tables).
-- ---------------------------------------------------------------------------
SELECT
    'date_dimension'       AS table_name,
    MIN(date_key)          AS earliest_date,
    MAX(date_key)          AS latest_date,
    DATEDIFF(MAX(date_key), MIN(date_key)) + 1 AS span_days
FROM date_dimension

UNION ALL

SELECT
    'demand_weekly',
    MIN(week_start),
    MAX(week_end),
    DATEDIFF(MAX(week_end), MIN(week_start)) + 1
FROM demand_weekly

UNION ALL

SELECT
    'festival_calendar',
    MIN(event_date),
    MAX(event_date),
    DATEDIFF(MAX(event_date), MIN(event_date)) + 1
FROM festival_calendar

UNION ALL

SELECT
    'long_weekend_calendar',
    MIN(period_start),
    MAX(period_end),
    DATEDIFF(MAX(period_end), MIN(period_start)) + 1
FROM long_weekend_calendar

UNION ALL

SELECT
    'text_articles',
    DATE(MIN(published_at)),
    DATE(MAX(published_at)),
    DATEDIFF(DATE(MAX(published_at)), DATE(MIN(published_at))) + 1
FROM text_articles

UNION ALL

SELECT
    'weather_hourly',
    DATE(MIN(timestamp_ist)),
    DATE(MAX(timestamp_ist)),
    DATEDIFF(DATE(MAX(timestamp_ist)), DATE(MIN(timestamp_ist))) + 1
FROM weather_hourly;


-- ---------------------------------------------------------------------------
-- 3. DUPLICATE CHECK — location_id + timestamp_ist in weather_hourly
--    The UNIQUE KEY uk_weather should prevent duplicates -- this query surfaces
--    any that slipped through (should return 0 rows on a clean load).
-- ---------------------------------------------------------------------------
SELECT
    location_id,
    timestamp_ist,
    COUNT(*) AS duplicate_count
FROM weather_hourly
GROUP BY location_id, timestamp_ist
HAVING COUNT(*) > 1
ORDER BY duplicate_count DESC
LIMIT 20;


-- ---------------------------------------------------------------------------
-- 4. MISSING TITLES / URLS — text_articles
--    Articles with NULL or empty title or URL are likely malformed records.
-- ---------------------------------------------------------------------------
SELECT
    COUNT(*) AS total_articles,
    SUM(CASE WHEN title IS NULL OR TRIM(title) = ''   THEN 1 ELSE 0 END) AS missing_titles,
    SUM(CASE WHEN url   IS NULL OR TRIM(url)   = ''   THEN 1 ELSE 0 END) AS missing_urls,
    SUM(CASE WHEN domain IS NULL OR TRIM(domain) = '' THEN 1 ELSE 0 END) AS missing_domains,
    ROUND(
        100.0 * SUM(CASE WHEN title IS NULL OR TRIM(title) = '' THEN 1 ELSE 0 END) / COUNT(*),
        2
    ) AS pct_missing_title
FROM text_articles;


-- ---------------------------------------------------------------------------
-- 5. HOURLY COVERAGE BY LOCATION
--    For a 3-year window (2022-01-01 to 2024-12-31) the expected row count
--    per location is 3 * 365.25 * 24 ≈ 26,298 hours.
--    Shows how many hours are actually present vs. expected.
-- ---------------------------------------------------------------------------
SELECT
    l.location_id,
    l.location_name,
    COUNT(w.weather_id)                                AS actual_hours,
    26298                                              AS expected_hours_approx,
    26298 - COUNT(w.weather_id)                        AS missing_hours,
    ROUND(100.0 * COUNT(w.weather_id) / 26298, 2)     AS coverage_pct,
    DATE(MIN(w.timestamp_ist))                         AS first_obs,
    DATE(MAX(w.timestamp_ist))                         AS last_obs
FROM locations l
LEFT JOIN weather_hourly w USING (location_id)
GROUP BY l.location_id, l.location_name
ORDER BY l.location_id;


-- ---------------------------------------------------------------------------
-- 6. REFERENTIAL INTEGRITY CHECK
--    Every weather_hourly row must reference a valid location_id.
--    Returns rows whose location_id has no match in locations (orphans).
-- ---------------------------------------------------------------------------
SELECT
    w.location_id,
    COUNT(*) AS orphan_rows
FROM weather_hourly w
LEFT JOIN locations l USING (location_id)
WHERE l.location_id IS NULL
GROUP BY w.location_id;

-- Companion: locations that have zero weather rows (may indicate missing data)
SELECT
    l.location_id,
    l.location_name,
    COUNT(w.weather_id) AS weather_rows
FROM locations l
LEFT JOIN weather_hourly w USING (location_id)
GROUP BY l.location_id, l.location_name
ORDER BY weather_rows ASC;


-- ---------------------------------------------------------------------------
-- 7. DATA QUALITY FLAGS SUMMARY — weather_hourly
--    Counts of suspect records (data_quality_flag=1) per location.
--    Flag=1 indicates gap-filled or anomalous values.
-- ---------------------------------------------------------------------------
SELECT
    location_id,
    COUNT(*)                                           AS total_rows,
    SUM(data_quality_flag)                             AS suspect_rows,
    ROUND(100.0 * SUM(data_quality_flag) / COUNT(*), 2) AS suspect_pct,
    SUM(CASE WHEN temperature_2m   IS NULL THEN 1 ELSE 0 END) AS null_temp,
    SUM(CASE WHEN precipitation    IS NULL THEN 1 ELSE 0 END) AS null_precip,
    SUM(CASE WHEN wind_speed_10m   IS NULL THEN 1 ELSE 0 END) AS null_wind
FROM weather_hourly
GROUP BY location_id
ORDER BY suspect_pct DESC;


-- ---------------------------------------------------------------------------
-- 8. FESTIVAL CALENDAR — Date range, holiday counts, type distribution
--    Verifies the calendar covers all three target years and that at least
--    some events are flagged as official public holidays.
-- ---------------------------------------------------------------------------
SELECT
    YEAR(event_date)        AS event_year,
    COUNT(*)                AS total_events,
    SUM(official_holiday_flag)                            AS official_holidays,
    SUM(CASE WHEN event_type = 'religious' THEN 1 ELSE 0 END) AS religious,
    SUM(CASE WHEN event_type = 'national'  THEN 1 ELSE 0 END) AS national,
    SUM(CASE WHEN event_type = 'regional'  THEN 1 ELSE 0 END) AS regional,
    MIN(event_date)         AS first_event,
    MAX(event_date)         AS last_event
FROM festival_calendar
GROUP BY YEAR(event_date)
ORDER BY event_year;

-- Festival category breakdown
SELECT
    festival_category,
    COUNT(*) AS event_count,
    SUM(official_holiday_flag) AS official_count,
    MIN(event_date)            AS earliest,
    MAX(event_date)            AS latest
FROM festival_calendar
GROUP BY festival_category
ORDER BY event_count DESC;
