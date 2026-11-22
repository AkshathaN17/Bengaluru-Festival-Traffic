-- =============================================================================
-- 05_data_dictionary.sql
-- Bengaluru Festival Demand Project
-- Creates a data_dictionary table and populates it with column-level metadata
-- for all 8 project tables.
-- =============================================================================

USE bengaluru_festival_demand;

-- ---------------------------------------------------------------------------
-- Create data_dictionary table
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS data_dictionary (
    dict_id       INT           NOT NULL AUTO_INCREMENT,
    table_name    VARCHAR(100)  NOT NULL,
    column_name   VARCHAR(100)  NOT NULL,
    data_type     VARCHAR(100)  NOT NULL,
    is_pk         TINYINT(1)    NOT NULL DEFAULT 0 COMMENT '1 = Primary Key',
    is_fk         TINYINT(1)    NOT NULL DEFAULT 0 COMMENT '1 = Foreign Key',
    is_nullable   TINYINT(1)    NOT NULL DEFAULT 1 COMMENT '1 = NULL allowed',
    description   TEXT,
    source_system VARCHAR(200)  COMMENT 'Origin system or collection script',
    created_at    TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (dict_id),
    UNIQUE KEY uk_dict (table_name, column_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Column-level data dictionary for all project tables';

-- ---------------------------------------------------------------------------
-- source_registry
-- ---------------------------------------------------------------------------
INSERT IGNORE INTO data_dictionary
    (table_name, column_name, data_type, is_pk, is_fk, is_nullable, description, source_system)
VALUES
('source_registry','source_id',           'INT AUTO_INCREMENT',  1,0,0,'Surrogate primary key','scripts/08_load_mysql.py'),
('source_registry','source_name',         'VARCHAR(200)',         0,0,0,'Human-readable name for the data source','scripts/08_load_mysql.py'),
('source_registry','source_url',          'TEXT',                 0,0,1,'API endpoint or download URL for the source','scripts/08_load_mysql.py'),
('source_registry','collection_timestamp','DATETIME',             0,0,1,'IST timestamp when collection script was initiated','scripts/08_load_mysql.py'),
('source_registry','extraction_start',    'DATE',                 0,0,1,'Earliest date of extracted data records','scripts/08_load_mysql.py'),
('source_registry','extraction_end',      'DATE',                 0,0,1,'Latest date of extracted data records','scripts/08_load_mysql.py'),
('source_registry','geo_scope',           'VARCHAR(200)',         0,0,1,'Geographic scope description e.g. Bengaluru, Karnataka','scripts/08_load_mysql.py'),
('source_registry','request_params',      'JSON',                 0,0,1,'API query parameters or filters serialized as JSON','scripts/08_load_mysql.py'),
('source_registry','filename',            'VARCHAR(500)',         0,0,1,'Relative path to the raw or staging file on disk','scripts/08_load_mysql.py'),
('source_registry','file_size_bytes',     'BIGINT',               0,0,1,'File size in bytes at the time of collection','scripts/08_load_mysql.py'),
('source_registry','record_count',        'INT',                  0,0,1,'Number of data records in the file','scripts/08_load_mysql.py'),
('source_registry','license_info',        'TEXT',                 0,0,1,'License or terms-of-use text for this source','scripts/08_load_mysql.py'),
('source_registry','limitations',         'TEXT',                 0,0,1,'Known limitations or caveats of the data source','scripts/08_load_mysql.py'),
('source_registry','collection_status',   'VARCHAR(100)',         0,0,1,'SUCCESS / PARTIAL / FAILED','scripts/08_load_mysql.py'),
('source_registry','created_at',          'TIMESTAMP',            0,0,0,'Row creation timestamp','scripts/08_load_mysql.py');

-- ---------------------------------------------------------------------------
-- locations
-- ---------------------------------------------------------------------------
INSERT IGNORE INTO data_dictionary
    (table_name, column_name, data_type, is_pk, is_fk, is_nullable, description, source_system)
VALUES
('locations','location_id',   'VARCHAR(50)',   1,0,0,'Short snake_case identifier e.g. central, whitefield','scripts/08_load_mysql.py'),
('locations','location_name', 'VARCHAR(200)',  0,0,0,'Human-readable area name within Bengaluru','scripts/08_load_mysql.py'),
('locations','latitude',      'DECIMAL(9,6)',  0,0,0,'WGS-84 latitude of the extraction coordinate','scripts/08_load_mysql.py'),
('locations','longitude',     'DECIMAL(9,6)',  0,0,0,'WGS-84 longitude of the extraction coordinate','scripts/08_load_mysql.py'),
('locations','city',          'VARCHAR(100)',  0,0,0,'City name, always Bengaluru for this project','scripts/08_load_mysql.py'),
('locations','state',         'VARCHAR(100)',  0,0,0,'State name, always Karnataka for this project','scripts/08_load_mysql.py'),
('locations','country',       'VARCHAR(100)',  0,0,0,'Country name, always India for this project','scripts/08_load_mysql.py'),
('locations','location_type', 'VARCHAR(100)',  0,0,0,'Coordinate-based extraction point, NOT an official weather station','scripts/08_load_mysql.py'),
('locations','created_at',    'TIMESTAMP',     0,0,0,'Row creation timestamp','scripts/08_load_mysql.py');

-- ---------------------------------------------------------------------------
-- date_dimension
-- ---------------------------------------------------------------------------
INSERT IGNORE INTO data_dictionary
    (table_name, column_name, data_type, is_pk, is_fk, is_nullable, description, source_system)
VALUES
('date_dimension','date_key',    'DATE',        1,0,0,'The calendar date, serves as primary key','scripts/08_load_mysql.py'),
('date_dimension','year',        'INT',          0,0,0,'4-digit calendar year','scripts/08_load_mysql.py'),
('date_dimension','month',       'INT',          0,0,0,'Month number 1-12','scripts/08_load_mysql.py'),
('date_dimension','day',         'INT',          0,0,0,'Day of month 1-31','scripts/08_load_mysql.py'),
('date_dimension','day_of_week', 'TINYINT',      0,0,0,'ISO weekday 0=Monday to 6=Sunday','scripts/08_load_mysql.py'),
('date_dimension','week_number', 'INT',          0,0,0,'ISO 8601 week number within the year','scripts/08_load_mysql.py'),
('date_dimension','week_start',  'DATE',         0,0,0,'Monday of the ISO week containing this date','scripts/08_load_mysql.py'),
('date_dimension','week_end',    'DATE',         0,0,0,'Sunday of the ISO week containing this date','scripts/08_load_mysql.py'),
('date_dimension','is_weekend',  'TINYINT(1)',   0,0,0,'1 if Saturday or Sunday, else 0','scripts/08_load_mysql.py'),
('date_dimension','quarter',     'TINYINT',      0,0,0,'Calendar quarter 1-4','scripts/08_load_mysql.py'),
('date_dimension','month_name',  'VARCHAR(20)',  0,0,0,'Full English month name e.g. January','scripts/08_load_mysql.py'),
('date_dimension','day_name',    'VARCHAR(20)',  0,0,0,'Full English weekday name e.g. Monday','scripts/08_load_mysql.py'),
('date_dimension','created_at',  'TIMESTAMP',    0,0,0,'Row creation timestamp','scripts/08_load_mysql.py');

-- ---------------------------------------------------------------------------
-- festival_calendar
-- ---------------------------------------------------------------------------
INSERT IGNORE INTO data_dictionary
    (table_name, column_name, data_type, is_pk, is_fk, is_nullable, description, source_system)
VALUES
('festival_calendar','event_id',              'VARCHAR(50)',   1,0,0,'Unique event identifier e.g. diwali_2022','scripts/05_build_festival_calendar.py'),
('festival_calendar','event_name',            'VARCHAR(200)',  0,0,0,'Official or common festival/holiday name','scripts/05_build_festival_calendar.py'),
('festival_calendar','event_date',            'DATE',          0,0,0,'Primary observance date for the event','scripts/05_build_festival_calendar.py'),
('festival_calendar','event_type',            'VARCHAR(50)',   0,0,1,'High-level type: religious, national, regional, public','scripts/05_build_festival_calendar.py'),
('festival_calendar','festival_category',     'VARCHAR(100)',  0,0,1,'Cultural category: Hindu, Muslim, Christian, Secular etc.','scripts/05_build_festival_calendar.py'),
('festival_calendar','state',                 'VARCHAR(100)',  0,0,1,'Primary state of observance, NULL if nationwide','scripts/05_build_festival_calendar.py'),
('festival_calendar','official_holiday_flag', 'TINYINT(1)',    0,0,0,'1 = Gazetted/official public holiday in Karnataka','scripts/05_build_festival_calendar.py'),
('festival_calendar','start_date',            'DATE',          0,0,1,'First day of multi-day festival, NULL if single-day','scripts/05_build_festival_calendar.py'),
('festival_calendar','end_date',              'DATE',          0,0,1,'Last day of multi-day festival, NULL if single-day','scripts/05_build_festival_calendar.py'),
('festival_calendar','duration_days',         'INT',           0,0,1,'Number of calendar days the event spans','scripts/05_build_festival_calendar.py'),
('festival_calendar','source_url',            'TEXT',          0,0,1,'Reference URL used to verify the date','scripts/05_build_festival_calendar.py'),
('festival_calendar','verification_status',   'VARCHAR(50)',   0,0,1,'verified / unverified / approximate','scripts/05_build_festival_calendar.py'),
('festival_calendar','notes',                 'TEXT',          0,0,1,'Free-text caveats, alternate names, or caveats','scripts/05_build_festival_calendar.py'),
('festival_calendar','created_at',            'TIMESTAMP',     0,0,0,'Row creation timestamp','scripts/05_build_festival_calendar.py');

-- ---------------------------------------------------------------------------
-- long_weekend_calendar
-- ---------------------------------------------------------------------------
INSERT IGNORE INTO data_dictionary
    (table_name, column_name, data_type, is_pk, is_fk, is_nullable, description, source_system)
VALUES
('long_weekend_calendar','lw_id',                     'INT AUTO_INCREMENT', 1,0,0,'Surrogate primary key','scripts/05_build_festival_calendar.py'),
('long_weekend_calendar','period_start',              'DATE',          0,0,0,'First calendar day of the long-weekend period','scripts/05_build_festival_calendar.py'),
('long_weekend_calendar','period_end',                'DATE',          0,0,0,'Last calendar day of the long-weekend period','scripts/05_build_festival_calendar.py'),
('long_weekend_calendar','duration_days',             'INT',           0,0,0,'Total calendar days from period_start to period_end inclusive','scripts/05_build_festival_calendar.py'),
('long_weekend_calendar','includes_official_holiday', 'TINYINT(1)',    0,0,0,'1 if at least one gazetted holiday falls within the period','scripts/05_build_festival_calendar.py'),
('long_weekend_calendar','official_holiday_dates',    'JSON',          0,0,1,'JSON array of ISO dates that are gazetted holidays','scripts/05_build_festival_calendar.py'),
('long_weekend_calendar','is_bridge_leave',           'TINYINT(1)',    0,0,0,'1 if the period is extended by a common bridge-leave day (NOT official)','scripts/05_build_festival_calendar.py'),
('long_weekend_calendar','bridge_leave_dates',        'JSON',          0,0,1,'JSON array of ISO dates representing bridge-leave days (unofficial)','scripts/05_build_festival_calendar.py'),
('long_weekend_calendar','festival_overlap',          'TEXT',          0,0,1,'Comma-separated festival names whose dates fall within this period','scripts/05_build_festival_calendar.py'),
('long_weekend_calendar','notes',                     'TEXT',          0,0,1,'Human-readable explanation of why this qualifies as a long weekend','scripts/05_build_festival_calendar.py'),
('long_weekend_calendar','created_at',                'TIMESTAMP',     0,0,0,'Row creation timestamp','scripts/05_build_festival_calendar.py');

-- ---------------------------------------------------------------------------
-- demand_weekly
-- ---------------------------------------------------------------------------
INSERT IGNORE INTO data_dictionary
    (table_name, column_name, data_type, is_pk, is_fk, is_nullable, description, source_system)
VALUES
('demand_weekly','demand_id',       'INT AUTO_INCREMENT', 1,0,0,'Surrogate primary key','scripts/04_process_google_trends.py'),
('demand_weekly','week_start',      'DATE',               0,0,0,'First day (Sunday per Google Trends) of the reporting week','scripts/04_process_google_trends.py'),
('demand_weekly','week_end',        'DATE',               0,0,0,'Last day (Saturday per Google Trends) of the reporting week','scripts/04_process_google_trends.py'),
('demand_weekly','keyword',         'VARCHAR(200)',        0,0,0,'Google Trends search term exactly as entered','scripts/04_process_google_trends.py'),
('demand_weekly','demand_category', 'VARCHAR(100)',        0,0,1,'Analyst-assigned category: travel, food, shopping, accommodation','scripts/04_process_google_trends.py'),
('demand_weekly','geo',             'VARCHAR(100)',        0,0,0,'Google Trends geo filter code e.g. IN-KA for Karnataka','scripts/04_process_google_trends.py'),
('demand_weekly','interest_value',  'DECIMAL(5,2)',        0,0,0,'Normalized search interest 0-100 -- NOT transaction volume -- not cross-keyword comparable','scripts/04_process_google_trends.py'),
('demand_weekly','source',          'VARCHAR(100)',        0,0,0,'Always google_trends for this table','scripts/04_process_google_trends.py'),
('demand_weekly','source_file',     'VARCHAR(255)',        0,0,0,'Original CSV filename from data/raw/google_trends/','scripts/04_process_google_trends.py'),
('demand_weekly','collected_at',    'DATETIME',            0,0,1,'Datetime when the Google Trends CSV was downloaded (manual)','scripts/04_process_google_trends.py'),
('demand_weekly','created_at',      'TIMESTAMP',           0,0,0,'Row creation timestamp','scripts/04_process_google_trends.py');

-- ---------------------------------------------------------------------------
-- text_articles
-- ---------------------------------------------------------------------------
INSERT IGNORE INTO data_dictionary
    (table_name, column_name, data_type, is_pk, is_fk, is_nullable, description, source_system)
VALUES
('text_articles','article_id',    'VARCHAR(50)',   1,0,0,'UUID v4 generated at collection time, stable across reruns','scripts/03_collect_gdelt.py'),
('text_articles','title',         'TEXT',           0,0,1,'Article headline as returned by GDELT DOC API','scripts/03_collect_gdelt.py'),
('text_articles','url',           'TEXT',           0,0,1,'Full URL to the article, full text NOT stored','scripts/03_collect_gdelt.py'),
('text_articles','domain',        'VARCHAR(255)',   0,0,1,'Registrable domain extracted from URL','scripts/03_collect_gdelt.py'),
('text_articles','published_at',  'DATETIME',       0,0,1,'Article publication datetime in UTC as reported by GDELT','scripts/03_collect_gdelt.py'),
('text_articles','observed_at',   'DATETIME',       0,0,1,'Datetime GDELT first indexed the article','scripts/03_collect_gdelt.py'),
('text_articles','query_keyword', 'VARCHAR(200)',   0,0,1,'Exact search query string submitted to GDELT DOC API','scripts/03_collect_gdelt.py'),
('text_articles','festival_name', 'VARCHAR(100)',   0,0,1,'Festival name parsed from query_keyword','scripts/03_collect_gdelt.py'),
('text_articles','topic',         'VARCHAR(100)',   0,0,1,'Thematic topic parsed from query: traffic, shopping, travel etc.','scripts/03_collect_gdelt.py'),
('text_articles','language',      'VARCHAR(50)',    0,0,1,'ISO 639-1 language code of the article','scripts/03_collect_gdelt.py'),
('text_articles','collected_at',  'DATETIME',       0,0,1,'IST timestamp of the collection script run','scripts/03_collect_gdelt.py'),
('text_articles','relevance_flag','TINYINT(1)',     0,0,0,'1=relevant, 0=filtered out during cleaning step','scripts/06_clean_all_data.py'),
('text_articles','source',        'VARCHAR(100)',   0,0,0,'Always gdelt_doc_api_v2 for this table','scripts/03_collect_gdelt.py'),
('text_articles','created_at',    'TIMESTAMP',      0,0,0,'Row creation timestamp','scripts/08_load_mysql.py');

-- ---------------------------------------------------------------------------
-- weather_hourly
-- ---------------------------------------------------------------------------
INSERT IGNORE INTO data_dictionary
    (table_name, column_name, data_type, is_pk, is_fk, is_nullable, description, source_system)
VALUES
('weather_hourly','weather_id',           'BIGINT AUTO_INCREMENT', 1,0,0,'Surrogate primary key','scripts/02_collect_weather.py'),
('weather_hourly','location_id',          'VARCHAR(50)',            0,1,0,'FK to locations.location_id, identifies the extraction coordinate','scripts/02_collect_weather.py'),
('weather_hourly','timestamp_ist',        'DATETIME',               0,0,0,'Observation datetime in IST (Asia/Kolkata UTC+5:30)','scripts/02_collect_weather.py'),
('weather_hourly','temperature_2m',       'DECIMAL(5,2)',           0,0,1,'Air temperature in °C at 2 m above ground level','Open-Meteo Historical API'),
('weather_hourly','relative_humidity_2m', 'DECIMAL(5,2)',           0,0,1,'Relative humidity in % at 2 m above ground level','Open-Meteo Historical API'),
('weather_hourly','precipitation',        'DECIMAL(8,3)',           0,0,1,'Total precipitation in mm accumulated over the hour','Open-Meteo Historical API'),
('weather_hourly','rain',                 'DECIMAL(8,3)',           0,0,1,'Rain component of precipitation in mm (excludes snow/ice)','Open-Meteo Historical API'),
('weather_hourly','wind_speed_10m',       'DECIMAL(7,3)',           0,0,1,'Wind speed in km/h at 10 m above ground level','Open-Meteo Historical API'),
('weather_hourly','weather_code',         'SMALLINT',               0,0,1,'WMO weather interpretation code (0=clear, 95=thunderstorm etc.)','Open-Meteo Historical API'),
('weather_hourly','data_quality_flag',    'TINYINT(1)',             0,0,0,'0=OK, 1=suspect (gap-filled or statistical anomaly detected)','scripts/06_clean_all_data.py'),
('weather_hourly','source',               'VARCHAR(100)',           0,0,0,'Always open_meteo_historical, model data not official station','scripts/02_collect_weather.py'),
('weather_hourly','collected_at',         'DATETIME',               0,0,1,'IST timestamp when collection script retrieved this record','scripts/02_collect_weather.py'),
('weather_hourly','created_at',           'TIMESTAMP',      0,0,0,'Row insertion timestamp','scripts/08_load_mysql.py');
