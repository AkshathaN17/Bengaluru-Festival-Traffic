-- =============================================================================
-- 02_create_tables.sql
-- Bengaluru Festival Demand Project
-- Creates all 8 tables in dependency order (parent tables first)
-- =============================================================================

USE bengaluru_festival_demand;

-- ---------------------------------------------------------------------------
-- 1. source_registry
--    Tracks every raw data file collected: origin, timing, size, record count,
--    license info, and collection status.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS source_registry (
    source_id              INT            NOT NULL AUTO_INCREMENT,
    source_name            VARCHAR(200)   NOT NULL COMMENT 'Human-readable source name',
    source_url             TEXT                    COMMENT 'API endpoint or download URL',
    collection_timestamp   DATETIME                COMMENT 'When collection was initiated (IST)',
    extraction_start       DATE                    COMMENT 'Start of extracted date range',
    extraction_end         DATE                    COMMENT 'End of extracted date range',
    geo_scope              VARCHAR(200)            COMMENT 'Geographic scope of the data',
    request_params         JSON                    COMMENT 'API request parameters or filters used',
    filename               VARCHAR(500)            COMMENT 'Relative path to raw/staging file',
    file_size_bytes        BIGINT                  COMMENT 'File size in bytes at collection time',
    record_count           INT                     COMMENT 'Number of records in the file',
    license_info           TEXT                    COMMENT 'License or terms-of-use text',
    limitations            TEXT                    COMMENT 'Known data limitations or caveats',
    collection_status      VARCHAR(100)            COMMENT 'SUCCESS / PARTIAL / FAILED',
    created_at             TIMESTAMP      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (source_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Registry of every raw data collection event';


-- ---------------------------------------------------------------------------
-- 2. locations
--    Six representative Bengaluru coordinate points used for weather extraction.
--    NOTE: These are coordinate-based extraction points, NOT official weather
--    stations. Data reflects model output for these coordinates.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS locations (
    location_id    VARCHAR(50)     NOT NULL COMMENT 'Short identifier e.g. central, whitefield',
    location_name  VARCHAR(200)    NOT NULL COMMENT 'Human-readable area name',
    latitude       DECIMAL(9,6)    NOT NULL COMMENT 'WGS-84 latitude',
    longitude      DECIMAL(9,6)    NOT NULL COMMENT 'WGS-84 longitude',
    city           VARCHAR(100)    NOT NULL DEFAULT 'Bengaluru',
    state          VARCHAR(100)    NOT NULL DEFAULT 'Karnataka',
    country        VARCHAR(100)    NOT NULL DEFAULT 'India',
    location_type  VARCHAR(100)    NOT NULL
                       DEFAULT 'coordinate-based extraction point'
                       COMMENT 'coordinate-based extraction point, not official weather station',
    created_at     TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (location_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Representative coordinate points used for Open-Meteo API queries';


-- ---------------------------------------------------------------------------
-- 3. date_dimension
--    Calendar dimension covering 2022-01-01 to 2024-12-31.
--    Pre-computed fields support efficient time-based aggregations.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS date_dimension (
    date_key       DATE         NOT NULL COMMENT 'The calendar date (PK)',
    year           INT          NOT NULL,
    month          INT          NOT NULL COMMENT '1-12',
    day            INT          NOT NULL COMMENT '1-31',
    day_of_week    TINYINT      NOT NULL COMMENT '0=Monday … 6=Sunday (ISO)',
    week_number    INT          NOT NULL COMMENT 'ISO week number',
    week_start     DATE         NOT NULL COMMENT 'Monday of the ISO week',
    week_end       DATE         NOT NULL COMMENT 'Sunday of the ISO week',
    is_weekend     TINYINT(1)   NOT NULL DEFAULT 0 COMMENT '1 if Saturday or Sunday',
    quarter        TINYINT      NOT NULL COMMENT '1-4',
    month_name     VARCHAR(20)  NOT NULL COMMENT 'January … December',
    day_name       VARCHAR(20)  NOT NULL COMMENT 'Monday … Sunday',
    created_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (date_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Pre-computed calendar dimension for 2022-2024';


-- ---------------------------------------------------------------------------
-- 4. festival_calendar
--    Manually verified Karnataka/national festival and holiday dates.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS festival_calendar (
    event_id               VARCHAR(50)    NOT NULL COMMENT 'Unique event identifier',
    event_name             VARCHAR(200)   NOT NULL COMMENT 'Official or common festival name',
    event_date             DATE           NOT NULL COMMENT 'Primary observance date',
    event_type             VARCHAR(50)             COMMENT 'e.g. religious, national, regional',
    festival_category      VARCHAR(100)            COMMENT 'e.g. Hindu, Muslim, Christian, Secular',
    state                  VARCHAR(100)            COMMENT 'State where primarily observed',
    official_holiday_flag  TINYINT(1)     NOT NULL DEFAULT 0
                               COMMENT '1 = Gazetted/official public holiday',
    start_date             DATE                    COMMENT 'First day for multi-day events',
    end_date               DATE                    COMMENT 'Last day for multi-day events',
    duration_days          INT                     COMMENT 'Calendar span in days',
    source_url             TEXT                    COMMENT 'Reference URL for verification',
    verification_status    VARCHAR(50)             COMMENT 'verified / unverified / approximate',
    notes                  TEXT                    COMMENT 'Free-text caveats or additional info',
    created_at             TIMESTAMP      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (event_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Verified festival and public holiday calendar 2022-2024';


-- ---------------------------------------------------------------------------
-- 5. long_weekend_calendar
--    Long-weekend periods derived from festival_calendar.
--    Bridge leave dates are NOT official holidays, they represent common
--    leave-taking patterns when a weekday falls between a holiday and a weekend.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS long_weekend_calendar (
    lw_id                     INT          NOT NULL AUTO_INCREMENT,
    period_start              DATE         NOT NULL COMMENT 'First day of the long weekend period',
    period_end                DATE         NOT NULL COMMENT 'Last day of the long weekend period',
    duration_days             INT          NOT NULL COMMENT 'Total calendar days in the period',
    includes_official_holiday TINYINT(1)   NOT NULL DEFAULT 0
                                  COMMENT '1 if at least one gazetted holiday falls within',
    official_holiday_dates    JSON                  COMMENT 'Array of official holiday dates within period',
    is_bridge_leave           TINYINT(1)   NOT NULL DEFAULT 0
                                  COMMENT 'NOT an official holiday — common leave-taking day',
    bridge_leave_dates        JSON                  COMMENT 'Array of likely bridge-leave dates',
    festival_overlap          TEXT                  COMMENT 'Festival names that overlap this period',
    notes                     TEXT                  COMMENT 'Human-readable explanation',
    created_at                TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (lw_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Computed long-weekend periods -- bridge leave is NOT an official holiday';


-- ---------------------------------------------------------------------------
-- 6. demand_weekly
--    Google Trends weekly search-interest data for demand-proxy keywords.
--    interest_value is a 0-100 normalized index — NOT transaction volume.
--    Scores across different keywords/timeframes are independently normalized
--    and are NOT directly comparable to each other.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS demand_weekly (
    demand_id       INT              NOT NULL AUTO_INCREMENT,
    week_start      DATE             NOT NULL COMMENT 'First day (Sunday) of the ISO reporting week',
    week_end        DATE             NOT NULL COMMENT 'Last day (Saturday) of the ISO reporting week',
    keyword         VARCHAR(200)     NOT NULL COMMENT 'Google Trends search term',
    demand_category VARCHAR(100)             COMMENT 'e.g. travel, food, shopping',
    geo             VARCHAR(100)     NOT NULL COMMENT 'Google Trends geo code e.g. IN-KA',
    interest_value  DECIMAL(5,2)     NOT NULL COMMENT '0-100 normalized search interest (not volume)',
    source          VARCHAR(100)     NOT NULL DEFAULT 'google_trends',
    source_file     VARCHAR(255)     NOT NULL COMMENT 'Original CSV filename from data/raw/',
    collected_at    DATETIME                  COMMENT 'When this CSV was downloaded',
    created_at      TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (demand_id),
    UNIQUE KEY uk_demand (week_start, keyword, geo, source_file)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Google Trends weekly normalized interest (0-100) -- NOT transaction volume';


-- ---------------------------------------------------------------------------
-- 7. text_articles
--    Article metadata from GDELT DOC API v2.
--    Contains titles and URLs only — no full article text.
--    GDELT rolling window limits historical depth (~3 months from collection).
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS text_articles (
    article_id      VARCHAR(50)     NOT NULL COMMENT 'UUID v4 generated at collection time',
    title           TEXT                     COMMENT 'Article headline from GDELT',
    url             TEXT                     COMMENT 'Full article URL',
    domain          VARCHAR(255)             COMMENT 'Registrable domain of the publisher',
    published_at    DATETIME                 COMMENT 'Article publication datetime (UTC)',
    observed_at     DATETIME                 COMMENT 'When GDELT indexed the article',
    query_keyword   VARCHAR(200)             COMMENT 'Search query used to retrieve this article',
    festival_name   VARCHAR(100)             COMMENT 'Festival associated with query',
    topic           VARCHAR(100)             COMMENT 'Thematic topic e.g. traffic, shopping',
    language        VARCHAR(50)              COMMENT 'Article language code',
    collected_at    DATETIME                 COMMENT 'Script collection timestamp (IST)',
    relevance_flag  TINYINT(1)      NOT NULL DEFAULT 1
                        COMMENT '1=relevant, 0=filtered out during cleaning',
    source          VARCHAR(100)    NOT NULL DEFAULT 'gdelt_doc_api_v2',
    created_at      TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (article_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='GDELT article metadata only -- full text NOT available via this API';


-- ---------------------------------------------------------------------------
-- 8. weather_hourly
--    Hourly weather observations from Open-Meteo Historical API.
--    Data is model-derived for coordinate points — NOT from official stations.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS weather_hourly (
    weather_id             BIGINT          NOT NULL AUTO_INCREMENT,
    location_id            VARCHAR(50)     NOT NULL COMMENT 'FK → locations.location_id',
    timestamp_ist          DATETIME        NOT NULL COMMENT 'Observation datetime in IST (Asia/Kolkata)',
    temperature_2m         DECIMAL(5,2)             COMMENT '°C at 2 m above ground',
    relative_humidity_2m   DECIMAL(5,2)             COMMENT '% relative humidity at 2 m',
    precipitation          DECIMAL(8,3)             COMMENT 'Total precipitation mm in the hour',
    rain                   DECIMAL(8,3)             COMMENT 'Rain component of precipitation mm',
    wind_speed_10m         DECIMAL(7,3)             COMMENT 'Wind speed km/h at 10 m',
    weather_code           SMALLINT                 COMMENT 'WMO weather interpretation code',
    data_quality_flag      TINYINT(1)      NOT NULL DEFAULT 0
                               COMMENT '0=OK, 1=suspect (gap-filled or anomalous)',
    source                 VARCHAR(100)    NOT NULL DEFAULT 'open_meteo_historical',
    collected_at           DATETIME                 COMMENT 'Script collection timestamp (IST)',
    created_at             TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (weather_id),
    UNIQUE KEY uk_weather (location_id, timestamp_ist),
    CONSTRAINT fk_weather_location
        FOREIGN KEY (location_id) REFERENCES locations(location_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Open-Meteo hourly weather for 6 Bengaluru coordinates -- model data, not official stations';
