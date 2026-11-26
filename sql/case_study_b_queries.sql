-- =============================================================================
-- CASE STUDY B: "THE 8 PM PROBLEM" - MYSQL 8.0 QUERIES & ANALYTICAL WORKBENCH
-- Database: bengaluru_festival_demand
-- Author: Bengaluru Festival Traffic & Mobility Analytics Team
-- Compatible with: MySQL Server 8.0+ and MySQL Workbench 8.0
-- =============================================================================

USE bengaluru_festival_demand;

-- =============================================================================
-- QUERY 1: Evening Rush-Hour (18:00–21:00) Rain Probability & Impact by Corridor
-- Focus: The 8 PM Problem — Spatial vulnerability across key traffic choke points
-- Techniques: INNER JOIN, Conditional Aggregation (CASE WHEN), GROUP BY, ORDER BY
-- =============================================================================
SELECT 
    l.location_id,
    l.location_name,
    COUNT(*) AS total_rush_hours,
    SUM(CASE WHEN w.precipitation > 0.1 THEN 1 ELSE 0 END) AS rain_hours,
    ROUND(100.0 * SUM(CASE WHEN w.precipitation > 0.1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS rain_prob_pct,
    ROUND(SUM(w.precipitation), 1) AS total_rain_mm,
    ROUND(AVG(w.temperature_2m), 1) AS avg_temp_c
FROM locations l
INNER JOIN weather_hourly w ON l.location_id = w.location_id
WHERE HOUR(w.timestamp_ist) BETWEEN 18 AND 21
GROUP BY l.location_id, l.location_name
ORDER BY rain_prob_pct DESC;


-- =============================================================================
-- QUERY 2: Macro Weather Contrast on Official Festival Days vs Regular Days
-- Focus: Impact of festive holidays on environmental and mobility baselines
-- Techniques: INNER JOIN, LEFT JOIN, Aggregation, GROUP BY, Multi-table correlation
-- =============================================================================
SELECT 
    CASE 
        WHEN f.official_holiday_flag = 1 THEN 'Official Festival Holiday' 
        ELSE 'Regular Working Day' 
    END AS day_classification,
    COUNT(DISTINCT d.date_key) AS distinct_days,
    COUNT(*) AS total_hourly_obs,
    ROUND(AVG(w.temperature_2m), 2) AS avg_temp_c,
    ROUND(AVG(w.relative_humidity_2m), 1) AS avg_humidity_pct,
    ROUND(SUM(w.precipitation), 1) AS total_rainfall_mm,
    ROUND(100.0 * SUM(CASE WHEN w.precipitation > 0.1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS rain_frequency_pct
FROM weather_hourly w
INNER JOIN date_dimension d ON DATE(w.timestamp_ist) = d.date_key
LEFT JOIN festival_calendar f ON d.date_key = f.event_date AND f.official_holiday_flag = 1
GROUP BY day_classification;


-- =============================================================================
-- QUERY 3: Multi-Category Search Demand Surges During Festival Weeks
-- Focus: Mobility, Shopping, and Food proxy surges (0-100 normalized index)
-- Techniques: INNER JOIN, Date Interval Overlap, GROUP BY, ORDER BY
-- =============================================================================
SELECT 
    d.demand_category,
    COUNT(*) AS observation_weeks,
    ROUND(AVG(d.interest_value), 2) AS mean_interest_score,
    ROUND(MAX(d.interest_value), 1) AS peak_festival_interest,
    ROUND(MAX(d.interest_value) - AVG(d.interest_value), 2) AS festival_surge_delta
FROM demand_weekly d
INNER JOIN festival_calendar f 
    ON d.week_start <= f.event_date 
   AND d.week_end >= f.event_date
GROUP BY d.demand_category
ORDER BY festival_surge_delta DESC;


-- =============================================================================
-- QUERY 4: GDELT Media Narrative Breakdown on Mobility & Gridlock
-- Focus: Media attention and public sentiment around Bengaluru traffic events
-- Techniques: Subquery Share Calculation, Conditional Filtering, GROUP BY
-- =============================================================================
SELECT 
    topic,
    COUNT(*) AS article_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM text_articles WHERE relevance_flag = 1), 2) AS share_of_voice_pct,
    MIN(DATE(published_at)) AS earliest_article,
    MAX(DATE(published_at)) AS latest_article
FROM text_articles
WHERE relevance_flag = 1
GROUP BY topic
ORDER BY article_count DESC;


-- =============================================================================
-- QUERY 5: Friday Evening Peak Downpour Frequency by Month
-- Focus: The Friday 8 PM Gridlock Multiplier across the calendar year
-- Techniques: INNER JOIN, Multiple Filter Conditions, GROUP BY, ORDER BY
-- =============================================================================
SELECT 
    d.month AS month_num,
    d.month_name,
    COUNT(*) AS friday_rush_hours,
    SUM(CASE WHEN w.precipitation > 0.1 THEN 1 ELSE 0 END) AS rainy_friday_hours,
    ROUND(100.0 * SUM(CASE WHEN w.precipitation > 0.1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS rain_prob_pct,
    ROUND(SUM(w.precipitation), 1) AS total_rain_mm
FROM weather_hourly w
INNER JOIN date_dimension d ON DATE(w.timestamp_ist) = d.date_key
WHERE d.day_name = 'Friday' 
  AND HOUR(w.timestamp_ist) BETWEEN 18 AND 21
GROUP BY d.month, d.month_name
ORDER BY d.month;


-- =============================================================================
-- QUERY 6 (BONUS): 3-Way JOIN - Corridor Peak Hour Vulnerability: Weekend vs Weekday
-- Focus: Differentiating commuter corridors vs recreational weekend bottlenecks
-- Techniques: 3-Table INNER JOIN (weather + locations + date_dimension), GROUP BY
-- =============================================================================
SELECT 
    l.location_name,
    CASE WHEN d.is_weekend = 1 THEN 'Weekend (Sat-Sun)' ELSE 'Weekday (Mon-Fri)' END AS day_type,
    COUNT(*) AS total_peak_hours,
    ROUND(AVG(w.temperature_2m), 2) AS avg_temp_c,
    ROUND(100.0 * SUM(CASE WHEN w.precipitation > 0.1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS rain_risk_pct,
    ROUND(AVG(w.precipitation), 3) AS avg_hourly_rain_mm
FROM weather_hourly w
INNER JOIN locations l ON w.location_id = l.location_id
INNER JOIN date_dimension d ON DATE(w.timestamp_ist) = d.date_key
WHERE HOUR(w.timestamp_ist) BETWEEN 18 AND 21
GROUP BY l.location_name, day_type
ORDER BY l.location_name, day_type DESC;
