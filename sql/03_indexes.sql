-- =============================================================================
-- 03_indexes.sql
-- Bengaluru Festival Demand Project
-- Secondary indexes for query performance
-- =============================================================================

USE bengaluru_festival_demand;

-- weather_hourly indexes
CREATE INDEX IF NOT EXISTS idx_weather_timestamp
    ON weather_hourly(timestamp_ist);

CREATE INDEX IF NOT EXISTS idx_weather_location_time
    ON weather_hourly(location_id, timestamp_ist);

-- demand_weekly indexes
CREATE INDEX IF NOT EXISTS idx_demand_week
    ON demand_weekly(week_start);

CREATE INDEX IF NOT EXISTS idx_demand_keyword
    ON demand_weekly(keyword);

-- text_articles indexes
CREATE INDEX IF NOT EXISTS idx_articles_published
    ON text_articles(published_at);

CREATE INDEX IF NOT EXISTS idx_articles_festival
    ON text_articles(festival_name);

-- festival_calendar indexes
CREATE INDEX IF NOT EXISTS idx_calendar_date
    ON festival_calendar(event_date);

-- long_weekend_calendar indexes
CREATE INDEX IF NOT EXISTS idx_longweekend_start
    ON long_weekend_calendar(period_start);
