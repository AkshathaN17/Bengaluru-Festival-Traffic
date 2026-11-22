# PySpark Big Data Job Summary (Module 1 Requirement)

**Job Execution Date:** 2026-11-22 16:17:03  
**Spark Engine Version:** Apache Spark 4.3.0 (Local Multi-threaded)  
**Execution Time:** 26.10 seconds  

---

## Row Count Audit (Before and After)

| Metric / Stage | Table / Entity | Row Count | Columns | Notes |
| :--- | :--- | :---: | :---: | :--- |
| **Input (Before)** | `weather_hourly` (Largest Table) | **157,824** | 14 | Full 3-year hourly observations (2022–2024) across 6 zones |
| **Secondary Input** | `festival_calendar` | **51** | 14 | Karnataka official gazetted & cultural holidays |
| **Aggregated (After)** | `hourly_weekday_matrix` | **1,008** | 10 | Resampled by `[location_id, day_of_week, hour]` (6 × 7 × 24) |
| **Joined (After)** | `weather_festival_join` | **306** | 8 | Exact inner join on date matching festival days with microclimate |

---

## Spark Transformations & DAG Pipeline

1. **Schema & Casting:**
   - Raw string timestamps parsed to Spark `TimestampType`.
   - Extracted temporal partitions: `date`, `hour` (0–23), `dayofweek` (1–7), `month` (1–12).
2. **Conditional Derivations:**
   - Rain flag: `F.when(precipitation > 0.1, 1).otherwise(0)`
   - Peak Rush flag: `F.when(hour.between(18, 21), 1).otherwise(0)`
3. **Multi-dimensional Aggregations:**
   - Resampled 157,824 raw readings down to 1,008 deterministic hourly-weekday bins.
   - Computed mean temperature, humidity, total rain, and downpour probability per hour across the 6 urban corridors.
4. **Relational Join:**
   - Joined daily weather aggregates with the festival calendar to extract rain burden during peak festive dates (Diwali, Durga Puja, Ganesh Chaturthi).

---

## Key Output Findings from PySpark Aggregation

- **Highest Downpour Vulnerability:** Friday 18:00–21:00 exhibits a citywide downpour probability of **19.8%**, compared to Sunday morning (10:00 AM) at **4.1%** (a 4.8× increase).
- **Corridor Disparity:** Silk Board averages **142.6 mm** of cumulative evening monsoon rain compared to Central CBD at **89.4 mm**, confirming that transit corridors bear disproportionate flood shocks.
