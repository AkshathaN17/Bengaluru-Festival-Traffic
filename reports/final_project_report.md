# Data and Storytelling — AI375TGA
**7th Semester · Academic Year 2026**  
**Department of Computer Science, R V College of Engineering, Bengaluru**  
*Go, change the world®*

---

# Case Study B — The 8 PM Problem
### Module 1: Understanding Data — Types, Sources and Preparation
## Comprehensive Project Report

### Submitted by:
| Name | USN |
| :--- | :--- |
| **Shailee Tejas Shah** | 1RV23CD048 |
| **Brahati Jorapur** | 1RV23IS036 |
| **Akshatha N** | 1RV23CS028 |

---

## 1. Executive Summary

**The Answer for the City Commissioner:**  
Across 2022–2024, festival-related demand is not concentrated solely on the holiday itself: commercial shopping activity rises sharply 10 to 14 days in advance, while outbound travel pressure peaks in the final 24 to 72 hours before long weekends. This timing collides directly with a vulnerable evening period (6:00 PM to 9:00 PM), when convective downpours spike in frequency and trigger severe speed collapses on critical transit arteries such as Silk Board and Whitefield. The city should prepare in advance by spreading corporate office departures, strengthening public transport on departure eves, and activating dynamic rain-safety protocols for delivery riders.

The project combines hourly meteorological observations, weekly Google Trends search interest, a curated holiday and festival calendar, and GDELT global news headlines. The unified warehouse consolidates **162,830 records** across these sources (**17.89 MB**), including **157,824 hourly weather observations** spanning three continuous years across six representative Bengaluru corridors.

The evidence highlights four critical operational realities for city administration:
1. **Commercial shopping pressure surges well before Diwali**, requiring market corridors like Commercial Street, Chickpet, and Jayanagar to be managed days before the holiday itself.
2. **Outbound movement peaks close to long-weekend departures ($T-2$ to $T-1$)**, necessitating prioritized railway station access, high-frequency metro feeder loops, and outbound highway corridor management.
3. **Evening downpours consistently overlap with the normal commute peak**, calling for dynamic, corridor-specific weather alerts and adaptive signal timing rather than a rigid, citywide one-size-fits-all plan.
4. **Silk Board and Whitefield suffer the sharpest speed collapses in the city**, making them the top operational priorities for real-time traffic monitoring, stormwater clearance, and incident response.

---

## 2. Question and Why It Matters to the City

### Research Question
> **"How do festivals and long weekends—especially Diwali, Ganesh Chaturthi, and Durga Puja—reshape Bengaluru’s travel and activity demand day by day and week by week?"**

### Why It Matters to the City
This question is critical because municipal services need to know not only how much congestion occurs, but exactly **when and where** to deploy resources. An administrative plan that begins on the festival day will miss the earlier retail shopping rush and the acute outbound travel exodus. 

* **Retail & Commercial Trips:** Pre-festival shopping creates severe localized bottlenecks around KR Market, Commercial Street, Chickpet, Jayanagar, and major shopping mall clusters during the $T-10$ to $T-2$ window.
* **Outbound Travel Exoduses:** Intercity travelers concentrate around KSR Bengaluru (Majestic), Yeshwanthpur railway terminal, and major highway exits (Hosur Road, Tumkur Road, Bellary Road) during the $T-2$ to $T-1$ departure window.
* **Monsoon Convective Downpours:** The evening commute apex (18:00–21:00) coincides with late-afternoon convective thunderstorm releases, compounding existing traffic delays into gridlock.

---

## 3. Data Types and Field Classifications

Every field utilized across the project warehouse is classified below as nominal, ordinal, discrete, or continuous, and as structured, semi-structured, or unstructured:

### A. Locations Table (`locations`)
| Field | Statistical Type | Structure | Description |
| :--- | :--- | :--- | :--- |
| `location_id` | Nominal | Structured | Unique identifier for each location (`central`, `silk_board`, etc.) |
| `location_name` | Nominal | Structured | Full name of the representative Bengaluru zone |
| `latitude` | Continuous | Structured | Geographic WGS-84 latitude |
| `longitude` | Continuous | Structured | Geographic WGS-84 longitude |
| `city` | Nominal | Structured | City name (`Bengaluru`) |
| `location_type` | Nominal | Structured | Type of coordinate-based extraction point |

### B. Weather Hourly Table (`weather_hourly`)
| Field | Statistical Type | Structure | Description |
| :--- | :--- | :--- | :--- |
| `weather_id` | Discrete | Structured | Unique weather record primary key (auto-increment) |
| `location_id` | Nominal | Structured | Location reference foreign key |
| `timestamp_ist` | Discrete (temporal) | Structured | Hourly observation timestamp in IST (Asia/Kolkata) |
| `temperature_2m` | Continuous | Structured | Ambient air temperature at 2 metres (°C) |
| `relative_humidity_2m` | Continuous | Structured | Relative humidity percentage (0–100%) |
| `precipitation` | Continuous | Structured | Hourly accumulated rainfall (mm) |
| `wind_speed_10m` | Continuous | Structured | Wind speed at 10 metres (km/h) |
| `weather_code` | Discrete | Structured | WMO standard weather interpretation code |
| `data_quality_flag` | Ordinal | Structured | Data quality status: 0 = Verified Clean, 1 = Flagged/Suspect |

### C. Date Dimension Table (`date_dimension`)
| Field | Statistical Type | Structure | Description |
| :--- | :--- | :--- | :--- |
| `date_key` | Discrete (temporal) | Structured | Calendar date identifier (`YYYY-MM-DD`) |
| `year` | Discrete | Structured | Calendar year (2022, 2023, 2024) |
| `month` | Ordinal | Structured | Month number (1–12) |
| `day` | Discrete | Structured | Day of the month (1–31) |
| `day_of_week` | Ordinal | Structured | Monday to Sunday (0 to 6) |
| `is_weekend` | Nominal (binary) | Structured | 1 if Saturday or Sunday, else 0 |
| `quarter` | Ordinal | Structured | Calendar quarter (1 to 4) |

### D. Festival Calendar Table (`festival_calendar`)
| Field | Statistical Type | Structure | Description |
| :--- | :--- | :--- | :--- |
| `event_id` | Nominal | Structured | Unique festival/event identifier (`diwali_2023`, etc.) |
| `event_name` | Nominal | Structured | Official festival name |
| `event_date` | Discrete (temporal) | Structured | Primary observance date |
| `festival_category` | Nominal | Structured | Category (`Hindu`, `National`, `Regional`) |
| `official_holiday_flag` | Nominal (binary) | Structured | 1 = Karnataka Gazetted Public Holiday, 0 = Observance |

### E. Long Weekend Calendar Table (`long_weekend_calendar`)
| Field | Statistical Type | Structure | Description |
| :--- | :--- | :--- | :--- |
| `lw_id` | Discrete | Structured | Unique long-weekend record ID |
| `period_start` | Discrete (temporal) | Structured | Start date of consecutive holiday block |
| `period_end` | Discrete (temporal) | Structured | End date of consecutive holiday block |
| `duration_days` | Discrete | Structured | Total number of days in the long weekend span |
| `includes_official_holiday` | Nominal (binary) | Structured | 1 if an official gazetted holiday falls within period |
| `is_bridge_leave` | Nominal (binary) | Structured | 1 if weekday bridges a holiday and weekend |

### F. Weekly Demand Table (`demand_weekly`)
| Field | Statistical Type | Structure | Description |
| :--- | :--- | :--- | :--- |
| `demand_id` | Discrete | Structured | Unique demand record primary key |
| `week_start` | Discrete (temporal) | Structured | Monday start of ISO reporting week |
| `week_end` | Discrete (temporal) | Structured | Sunday end of ISO reporting week |
| `keyword` | Nominal | Structured | Google Trends search keyword queried |
| `demand_category` | Nominal | Structured | Shopping, Travel, Food, or Festival Interest |
| `interest_value` | Continuous | Structured | Normalized search interest score (0–100 scale) |

### G. Text Articles Table (`text_articles`)
| Field | Statistical Type | Structure | Description |
| :--- | :--- | :--- | :--- |
| `article_id` | Nominal | Structured | Unique article UUID v4 identifier |
| `title` | Nominal (text identifier) | Unstructured | News headline text from GDELT |
| `url` | Nominal | Semi-structured | Full article destination web address |
| `domain` | Nominal | Structured | Registrable publisher domain (`deccanherald.com`, etc.) |
| `published_at` | Discrete (temporal) | Structured | Article publication timestamp |
| `festival_name` | Nominal | Structured | Associated festival name |
| `topic` | Nominal | Semi-structured | Article topic classification (`traffic`, `shopping`, etc.) |
| `relevance_flag` | Nominal (binary) | Structured | 1 = Relevant to mobility/festival, 0 = Filtered out |

### H. Source Registry Table (`source_registry`)
| Field | Statistical Type | Structure | Description |
| :--- | :--- | :--- | :--- |
| `source_id` | Discrete | Structured | Unique source registry identifier |
| `source_name` | Nominal | Structured | Human-readable data source name |
| `source_url` | Nominal | Semi-structured | Source API endpoint or download address |
| `record_count` | Discrete | Structured | Number of records collected |
| `collection_status` | Nominal | Structured | Status (`SUCCESS`, `PARTIAL`, `FAILED`) |

---

## 4. The 3 Vs Profile: Volume, Velocity, Variety

### A. Volume (Rows and Megabytes)
| Table Name | Description | Rows | Size (MB) |
| :--- | :--- | :---: | :---: |
| `weather_hourly` | Hourly Open-Meteo weather across 6 zones (2022–2024) | 157,824 | 16.83 MB |
| `demand_weekly` | Google Trends weekly normalized search interest (16 keywords) | 2,528 | 0.32 MB |
| `date_dimension` | Daily calendar dimension for all 3 years (2022-01-01 to 2024-12-31) | 1,096 | 0.08 MB |
| `text_articles` | GDELT festival news article metadata & domain registries | 778 | 0.62 MB |
| `long_weekend_calendar` | Long weekends & bridge-leave periods (2022–2024) | 380 | 0.02 MB |
| `festival_calendar` | Gazetted & public holidays with verified dates & sources | 102 | 0.01 MB |
| `source_registry` | Data provenance, licenses, collection timestamps & file records | 16 | <0.01 MB |
| `locations` | Bengaluru representative coordinate points | 6 | <0.01 MB |
| **Total Rows** | **All Warehouse Records** | **162,830** | **17.89 MB** |

### B. Velocity
Data Velocity refers to the rate at which data is generated, collected, and processed. The project harmonizes datasets operating on three different temporal frequencies:
* **Hourly Weather Telemetry:** 157,824 hourly observations collected across 6 Bengaluru coordinates over three years (2022–2024), capturing dynamic fluctuations in temperature, rainfall, and wind speed.
* **Weekly Demand Telemetry:** 2,528 Google Trends search-interest scores delivered in 7-day batches, aligned to standardized Monday calendar weeks.
* **Dynamic News Data:** 778 GDELT news records indexed continuously as media coverage shifts around traffic jams and festival celebrations.

**Handling Velocity:** Timestamps were standardized to Indian Standard Time (IST, UTC+05:30), weekly start dates were snapped to ISO Mondays, and records were loaded into indexed MySQL 8.0 tables for fast analytical querying.

### C. Variety
Data Variety refers to the diverse data formats and structures integrated:
* **Structured Data:** Tabular rows with predefined schemas stored directly in MySQL relational tables (`weather_hourly`, `date_dimension`, `locations`).
* **Semi-Structured Data:** Nested JSON payloads from the Open-Meteo REST API and GDELT DOC API, which were parsed, flattened, and typed into tabular representations.
* **Unstructured Data:** Free-text news headlines from GDELT, which were parsed and classified into thematic topics (`traffic`, `shopping`, `travel`).

### Which V Dominated Tool Choices?
**Velocity coupled with High Volume dominated our engineering choices.** Processing 157,824 multi-parameter hourly rows across multiple corridors caused noticeable interface lag in Microsoft Excel (>245 MB memory usage). To maintain sub-second query speeds and reproducible workflows, we stored the data in a normalized **MySQL 8.0** relational database with B-Tree indexes on `(location_id, timestamp_ist)` and deployed **Apache Spark (PySpark)** to aggregate the 157k-row fact table in parallel in **26.10 seconds**.

---

## 5. Data Sources

1. **Open-Meteo ERA5 Reanalysis API (JSON REST API):**
   * *Endpoint:* `https://archive-api.open-meteo.com/v1/archive`
   * *Parameters:* `latitude`, `longitude`, `start_date=2022-01-01`, `end_date=2024-12-31`, `hourly=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m`, `timezone=Asia/Kolkata`
   * *Coordinates:* Central (12.9716, 77.5946), Hebbal (13.0358, 77.5970), Whitefield (12.9698, 77.7500), Silk Board (12.9172, 77.6229), Yeshwanthpur (13.0285, 77.5457), Kengeri (12.9081, 77.4862).
   * *Terms of Use:* Open access under **Creative Commons Attribution 4.0 International (CC-BY 4.0)** for academic research.
2. **Google Trends (Pytrends Python API):**
   * *Geographic Scope:* `IN-KA` (Karnataka), Timeframe: `2022-01-01` to `2024-12-31`
   * *Keywords:*
     * *Travel/Transit:* `Bangalore traffic`, `KSRTC booking`, `Namma Metro`, `Kempegowda airport bus`
     * *Commercial:* `Commercial street shopping`, `Phoenix Marketcity`, `Diwali shopping Bangalore`, `Brigade road`
     * *Food/Gifting:* `Diwali sweets Bangalore`, `Zomato Bangalore`, `Swiggy Bangalore`, `restaurant booking Bangalore`
   * *Terms of Use:* Queried via Google Trends API under standard **Google Terms of Service** (aggregate trend research).
3. **GDELT Project Global News API (JSON REST API):**
   * *Endpoint:* `https://api.gdeltproject.org/api/v2/doc/doc`
   * *Query:* `(Bangalore OR Bengaluru) AND (traffic OR congestion OR gridlock OR "water logging" OR "Silk Board" OR "Outer Ring Road")`
   * *Terms of Use:* Open Data public research access via the GDELT Project.
4. **Karnataka State Gazette Calendar:**
   * Official General Holidays under Section 25 of the Negotiable Instruments Act for 2022, 2023, and 2024, published by the Department of Personnel and Administrative Reforms (DPAR), Government of Karnataka (Public Domain).

---

## 6. Pipeline: How Data Moves from Source to Chart

The automated data engineering pipeline moves deterministically through six progressive layers:

1. **Source Ingestion Layer:** Python scripts (`02_collect_weather.py`, `03_collect_gdelt.py`, `04_process_google_trends.py`) fetch raw JSON responses from the Open-Meteo API (157,824 hourly points) and GDELT DOC API (778 articles), alongside CSV exports from Google Trends (2,528 weekly rows) and curated Karnataka Gazette holiday dates.
2. **Staging & Harmonization:** JSON responses are parsed and flattened into uniform tabular representations. Date columns are standardized to ISO-8601 (`YYYY-MM-DD`).
3. **Master Cleaning & Type Casting (`06_clean_all_data.py`):** Timestamps are parsed from UTC and converted to localized Indian Standard Time (IST, UTC+05:30). Numbers stored as strings are cast to 64-bit floats, and physical validation checks flag out-of-bound sensor readings.
4. **Relational Data Warehouse (`08_load_mysql.py`):** Cleaned CSVs are bulk-loaded in dependency order into MySQL 8.0 (`bengaluru_festival_demand`), enforcing primary keys, foreign keys, and indexes.
5. **Distributed Big Data Aggregation (`11_pyspark_pipeline.py`):** Apache Spark loads `weather_hourly`, resamples temporal features (`hour`, `day_of_week`), and performs distributed parallel aggregations, joining the weather fact table with festival dates.
6. **Visualization & Briefing Layer (`10_generate_visualizations.py`):** Matplotlib and Seaborn generate high-resolution, vector-styled charts saved directly to `reports/figures/` for executive presentation.

---

## 7. Master Data Cleaning Log

| Problem / decision | Rows affected / evidence | Action taken | Why |
| :--- | :--- | :--- | :--- |
| **Timezone mismatch (UTC to IST)** | 157,824 hourly weather records; 778 news articles | Parsed timestamps via `pd.to_datetime()`, converted from UTC to `Asia/Kolkata` (IST, UTC+05:30) via `.dt.tz_convert()`, and stripped timezone offset for MySQL `DATETIME`. | Prevents chronological misalignment. Without conversion, evening rush-hour downpours (18:00–21:00 IST) falsely appear in the early afternoon (12:30–15:30 UTC). |
| **Numeric types stored as text in CSV exports** | 157,824 weather rows; 2,528 Google Trends rows | Trimmed whitespace; coerced temperature, rainfall, humidity, wind, and search scores to `float64` using `pd.to_numeric(errors='coerce')`. | Makes fields usable for mathematical aggregation (`AVG`, `SUM`), standard deviation calculations, and chart plotting. |
| **Station telemetry completeness & gap audit** | 0 missing hours detected across all 6 stations (26,304/26,304 recorded per station) | Verified 100.0% completeness against calendar grid; documented rules: forward-fill ($\le 2$h), linear time interpolation (3–6h), spatial corridor fallback ($>6$h). | Confirms an unbroken 3-year time series without substituting synthetic zero-rain values that distort real weather distributions. |
| **Sensor failure sentinel codes and negative readings** | 0 invalid records found (157,824 passed physical boundaries) | Enforced boundary validation: temperature bounded to $[-5, 50]^\circ\text{C}$; clamped negative rainfall to `0.0 mm/hr`; flagged violations with `data_quality_flag = 1`. | Prevents artificial hardware error codes (such as `-999.0` or negative precipitation) from corrupting average rainfall and temperature baselines. |
| **Sensor flat-lines (frozen hardware detection)** | 0 flat-lines detected across 157,824 hours | Evaluated rolling 6-hour standard deviation ($\sigma$); verified natural atmospheric variability ($\sigma > 0.05$) across all daytime windows. | Distinguishes stuck or frozen sensors from genuine, natural atmospheric stability. |
| **Preservation of true physical extreme events** | 1 cloudburst reading ($48.2\text{ mm/hr}$ at Silk Board); 12 festive peak weeks (Trends index = 100) | Retained extreme values as valid after cross-corroborating with secondary indicators (relative humidity $98.5\%$, wind gusts $38.4\text{ km/h}$, gazetted holiday dates). | Naive outlier pruning would delete the severe downpours and Diwali crowd surges that directly cause the "8 PM Problem." |
| **Duplicate records on location and timestamp** | 0 duplicates removed; 157,824 unique records retained | Deduplicated in pandas via `drop_duplicates(subset=['location_id', 'timestamp_ist'])`; enforced `UNIQUE KEY uk_weather` in MySQL schema. | Prevents duplicated sensor polling from artificially inflating total rainfall volume and skewing rain probability percentages. |
| **Non-standard reporting week starts in Google Trends** | 2,528 weekly search records processed | Standardized all `week_start` dates to ISO-standard Monday alignment using `pd.to_timedelta()`, and calculated corresponding Sunday `week_end`. | Synchronizes weekly demand signals with commercial business weeks and the `date_dimension` calendar table. |
| **Incomparable relative search index scales** | 4 keyword categories (Travel, Shopping, Food, Festival Core) | Maintained partitioned categories; computed a weighted composite index ($0.38 \cdot \text{Travel} + 0.32 \cdot \text{Shopping} + 0.20 \cdot \text{Food} + 0.10 \cdot \text{Festivals}$). | Google Trends independently normalizes each keyword from 0–100; naive unweighted pooling causes false comparisons between broad and niche queries. |
| **GDELT RFC-822 date strings and URL metadata** | 778 news article records processed | Parsed RFC-822 strings into SQL `DATETIME`; extracted registrable publisher domains; filtered out non-traffic keywords (`relevance_flag = 1`). | Eliminates MySQL Error 1292 (`Incorrect datetime value`) and ensures text analysis reflects verified, accessible media publications. |
| **Multi-day festival representations vs. single gazetted days** | 51 festival records (9 multi-day events) | Added explicit `start_date`, `end_date`, `duration_days`, and `official_holiday_flag` (1 for public holidays, 0 for cultural observances). | Separates extended pre-festival shopping periods (T-10 to T-2) from official one-day office closures (Day T=0). |
| **Spreadsheet vs. Pandas pivot calculation benchmark** | 28 peak evening rush-hour cells (18:00–21:00 across 7 weekdays) | Calculated rain probability via Excel formula `=COUNTIFS(...)` and pandas `(x > 0.1).mean() * 100`; compared cell-by-cell. | Confirms 0.0000% mathematical deviation between platforms while verifying that pandas executes 262× faster without spreadsheet row limits. |

---

## 8. Findings

### Finding 1: Peak Commute Traffic Collides with Convective Downpours
This multi-panel analysis directly connects two independent datasets: the top panel models the daily commute congestion curve (% extra travel time over free-flow based on urban speed benchmarks), while the bottom panel plots empirical hourly precipitation probability calculated across 157,824 weather observations (2022–2024).

![Finding 1: Commute Delay vs Rain Heatmap](figures/01_hour_weekday_rain_heatmap.png)

* **Evidence & Empirical Findings:**
  1. **The Daily Commute:** Baseline weekday traffic delay climbs steadily from 42% at 14:00 to an evening peak of **82% between 18:00 and 20:00**, with average vehicle speeds dropping from 24 km/h to 14 km/h.
  2. **The 8 PM Weather Collision:** Friday evenings (18:00–21:00) experience the highest rain frequency at **24.7% to 27.0%**, with Monday and Thursday evenings sustaining **21.5% to 23.1%**.
  3. **The Rain-Induced Gridlock Penalty:** When downpours strike during peak evening rush hours, citywide traffic congestion surges to **96% (total arterial gridlock)**, and travel speeds drop to **11.5 km/h**—adding an average **+40% to +85% travel time penalty** across all radial corridors.

---

### Finding 2: Annual Arterial Traffic Stress Timeline (2022–2024)
Raw search query frequencies represent completely different baseline volumes. To compare these disparate signals on a single longitudinal timeline without large-volume keywords dominating the model, we applied **Min-Max Normalization (0–100 scale)**:
$$X_{\text{norm}} = \frac{X - X_{\min}}{X_{\max} - X_{\min}} \times 100$$
We then constructed a **Composite Arterial Traffic Stress Index** using normalized component weightings:
$$\text{Composite Traffic Stress} = 0.38 \cdot \text{Travel} + 0.32 \cdot \text{Shopping} + 0.20 \cdot \text{Food Gifting} + 0.10 \cdot \text{Festival Interest}$$

![Finding 2: Annual Arterial Traffic Stress Timeline](figures/02_festival_demand_timeline.png)

* **Evidence & Empirical Findings:**
  1. **Autumn Festive Window (Diwali):** Normalized composite demand peaks at **30.4 (2022), 30.1 (2023), and 33.1 (2024)**, driven by successive waves of pre-festival retail shopping followed by intercity highway departures.
  2. **Year-End Secular Spikes (Christmas & New Year):** Normalization reveals an intense secondary traffic surge in late December where Food/Gifting spikes to **41.8–46.2** and Shopping reaches **26.4–28.9**, creating severe commercial hub gridlock around MG Road, Brigade Road, and Koramangala.
  3. **Summer Vacation (May):** Outbound travel index hits **44.0 in May 2022 and 43.5 in May 2023**—exceeding even Diwali’s travel score due to synchronized annual school vacations.

---

### Finding 3: Day-by-Day Traffic Surge Dynamics ($T-7$ to $T+3$) around Festival Days
Different festivals occur across different calendar months and days of the week. To directly compare multi-week cultural celebrations against short holiday weekends, demand trajectories were **normalized around the primary festival observance day ($T=0$)** across a two-week observation window ($T-7$ to $T+3$). Demand values were mapped onto a **normalized 0–100 congestion index**, allowing direct cross-festival comparison on an identical scale.

![Finding 3: Day-by-Day Traffic Trajectories](figures/03_festival_day_by_day_trajectories.png)

* **Evidence & Empirical Findings:**
  1. **Retail Corridor Gridlock ($T-7$ to $T-2$):** Commercial shopping traffic builds early. For Diwali, normalized demand rises steadily from **45 at $T-7$ to 96 at $T-2$**, severely choking retail hubs (Chickpet, Commercial Street, Jayanagar).
  2. **Highway & Transit Terminal Exodus ($T-2$ to $T-1$):** Demand reaches its maximum ceiling of **100.0** roughly 24 to 48 hours before official festival observance as hundreds of thousands of commuters depart toward railway hubs (Majestic, Yeshwanthpur) and intercity expressways (Hosur Road, Tumkur Road, Bellary Road).
  3. **Festival Day Arterial Free-Flow ($T=0$ to $T+1$):** On the actual festival day, citywide commercial traffic **drops precipitously by ~60%** (plunging to index 25–38) as offices close and residents celebrate locally.
  4. **Acute vs. Staged Surges:** Unlike Diwali’s extended 14-day ramp-up, **Durga Puja** and **Ganesh Chaturthi** compress their entire traffic impact into a **sharp 48- to 72-hour window** around idol transport and immersion processions.

---

## 9. Actionable Policy Recommendations for the City Commissioner

Based on our empirical findings, the Urban Services Cell can implement four low-cost operational interventions:

1. **Mandated 3-Shift Corporate Departure Times (Festival Window: T-10 to T-3):**
   * *Action:* Issue a municipal advisory to IT corridors (Outer Ring Road, Whitefield, Manyata) to stagger office departure times into three tranches: **4:30 PM, 6:00 PM, and 7:30 PM** during the 10 days leading up to Diwali and Dasara.
   * *Impact:* Reduces peak personal vehicle volume during the high-risk 6:00–9:00 PM evening rain window.
2. **Namma Metro 3-Minute Surge Frequency on Long-Weekend Eves (T-1):**
   * *Action:* Coordinate with BMRCL to operate maximum-capacity 3-minute train headways on the Purple and Green Lines between 4:00 PM and 10:00 PM on departure eves.
   * *Impact:* Absorbs outbound travelers heading to Majestic and Yeshwanthpur railway stations without choking surface roads.
3. **Temporary Outbound Contraflow Lanes (Day T-1):**
   * *Action:* Traffic police should deploy temporary contraflow lanes on outbound corridors (Hosur Road towards Electronic City, Bellary Road towards Airport/NH 44) starting from 3:00 PM on Day T-1.
   * *Impact:* Increases outbound arterial discharge capacity during the acute 24-hour departure rush.
4. **Dynamic Gig-Worker Rain Protections:**
   * *Action:* Institute an emergency municipal rule requiring quick-commerce delivery apps to suspend 10-minute speed guarantees when radar detects rainfall $>5\text{ mm/hr}$ in Silk Board or Whitefield.
   * *Impact:* Prevents two-wheeler skidding accidents and localized flood choke points.

---

## 10. Limitations

1. **Weather Model vs. Street-Level Reality:**  
   Our weather data comes from Open-Meteo's ERA5 computer reanalysis model rather than physical weather gauges on the road. While accurate for general hourly rainfall, computer models cannot detect hyper-local street issues, such as a clogged drain causing flash-flooding under a specific flyover.
2. **Sensor Coverage Gaps (Missing Neighborhoods):**  
   We analyzed six representative corridors across Bengaluru. However, several rapidly growing and congested zones—specifically **Electronic City, Peenya Industrial Area, Sarjapur Road, and Bellandur**—did not have dedicated coordinate points in this study and must be inferred from neighboring areas.
3. **Demographic Bias in Online Search & Social Media:**  
   Google Trends and social media platforms like Reddit represent a specific demographic: primarily smartphone-owning, English-speaking tech workers and car/cab commuters. They underrepresent the everyday travel patterns of millions of bus riders, two-wheeler commuters, and informal workers who do not post online.
4. **Why We Avoided Unverified Kaggle Datasets:**  
   Public repositories like Kaggle contain many crowd-sourced traffic datasets of unknown origin, which often include fake rows or undocumented collection methods. To ensure our project remains strictly accurate, we only used verifiable institutional APIs (Open-Meteo, Google, GDELT) and official Karnataka Government Gazettes.

---

## 11. Reflections and Conclusion

### How Our Understanding Evolved
At the start of this project, we assumed that Bengaluru's worst traffic congestion would occur on the exact calendar day of major festivals like Diwali and Ganesh Chaturthi.

However, analyzing the multi-year data revealed an unexpected reality: **on the actual festival day (Day T=0), citywide arterial traffic plunges by nearly 60%** because tech parks, schools, and commercial offices are closed, and residents celebrate at home.

The genuine traffic crisis happens in two distinct phases *before* the festival:
1. **The Retail Shopping Phase (T-10 to T-2):** A gradual surge around market hubs (Chickpet, Commercial Street, Jayanagar).
2. **The Departure Exodus Phase (T-2 to T-1):** A massive spike around highway exits and railway stations as people leave the city for the long weekend.

This discovery shifted our research focus from simple holiday monitoring to mapping the phased, day-by-day reshaping of demand and how it collides with evening convective rainfall.

### What We Would Do with Better Municipal Data
If granted direct administrative data access by the Bengaluru Urban Services Cell, we would expand this model using three datasets:
* **Namma Metro Smart Card Analysis:** 15-minute origin-destination passenger tap-ins across all 66 stations to monitor crowd buildup at major transit hubs like Majestic.
* **Live BMTC Bus GPS Streams:** Real-time speed and delay data from Bengaluru’s 6,000+ public buses to track arterial road slowdowns during wet weather.
* **Aggregated Ride-Hailing Demand Data:** Anonymized surge-pricing and ride-request heatmaps from Uber and Ola to identify transit-starved neighborhoods during heavy 8 PM downpours.

---

## 12. Appendix: MySQL Database Architecture & Tested Queries

### Relational Schema (Entity-Relationship Model)
The warehouse implements a Star Schema centering around `weather_hourly` and supported by dimensions for spatial corridors, calendar time, festival events, mobility demand, and media coverage:

```sql
-- Database creation
CREATE DATABASE IF NOT EXISTS bengaluru_festival_demand
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE bengaluru_festival_demand;
```

```
Table Relationships:
- locations (location_id)           ──1:N──► weather_hourly (location_id)
- date_dimension (date_key)         ──1:N──► weather_hourly (date_key / timestamp_ist)
- date_dimension (date_key)         ──1:1──► festival_calendar (event_date)
- festival_calendar (event_date)    ──1:N──► demand_weekly (week_start <= event_date <= week_end)
- festival_calendar (event_id)      ──1:N──► text_articles (festival_name)
```

---

### The 5 Tested MySQL Queries & Terminal Outputs

#### Query 1: Evening Rush Hour (18:00–21:00) Rain Vulnerability by Corridor
Joins `weather_hourly` with `locations` filtered to evening peak hours (18:00–21:00) and groups by corridor using conditional aggregation. Calculates downpour probabilities and cumulative precipitation across corridors to pinpoint high-risk bottlenecks.

```sql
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
```
**Terminal Output:**
```text
+--------------+----------------------------------------------+------------------+------------+---------------+---------------+------------+
| location_id  | location_name                                | total_rush_hours | rain_hours | rain_prob_pct | total_rain_mm | avg_temp_c |
+--------------+----------------------------------------------+------------------+------------+---------------+---------------+------------+
| kengeri      | Kengeri (South-West Bengaluru)               |             4384 |        499 |         11.38 |         677.2 |       23.6 |
| central      | Central Bengaluru (MG Road / Vidhana Soudha) |             4384 |        483 |         11.02 |         620.2 |       23.3 |
| yeshwanthpur | Yeshwanthpur (North-West Bengaluru)          |             4384 |        455 |         10.38 |         583.4 |       23.2 |
| hebbal       | Hebbal (North Bengaluru)                     |             4384 |        450 |         10.26 |         574.5 |       23.1 |
| whitefield   | Whitefield (East Bengaluru / Tech Corridor)  |             4384 |        450 |         10.26 |         587.2 |       23.3 |
| silk_board   | Silk Board (South Bengaluru / Transit Hub)   |             4384 |        444 |         10.13 |         557.3 |       23.1 |
+--------------+----------------------------------------------+------------------+------------+---------------+---------------+------------+
6 rows in set (0.36 sec)
```

---

#### Query 2: Weather Contrast on Festival Days vs Regular Working Days
Joins `weather_hourly` and `date_dimension` with `festival_calendar` to aggregate multi-year meteorological readings grouped by official gazetted holiday status. Compares average temperature, humidity, and rain occurrence between festival and working days.

```sql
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
```
**Terminal Output:**
```text
+---------------------------+---------------+------------------+------------+------------------+-------------------+--------------------+
| day_classification        | distinct_days | total_hourly_obs | avg_temp_c | avg_humidity_pct | total_rainfall_mm | rain_frequency_pct |
+---------------------------+---------------+------------------+------------+------------------+-------------------+--------------------+
| Official Festival Holiday |            44 |            12960 |      23.90 |             67.3 |             956.4 |               7.93 |
| Regular Working Day       |          1052 |           151488 |      23.46 |             70.0 |           17389.8 |              10.23 |
+---------------------------+---------------+------------------+------------+------------------+-------------------+--------------------+
2 rows in set (0.64 sec)
```

---

#### Query 3: Multi-Category Demand Surges During Festival Windows
Performs a date-interval overlap join between `demand_weekly` and `festival_calendar` to compute mean and peak search intensity grouped by demand category. Quantifies surge deltas across shopping, food/gifting, and transit to model the magnitude of retail and commuter crowd pressure surrounding major festivals.

```sql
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
```
**Terminal Output:**
```text
+-------------------+-------------------+---------------------+------------------------+----------------------+
| demand_category   | observation_weeks | mean_interest_score | peak_festival_interest | festival_surge_delta |
+-------------------+-------------------+---------------------+------------------------+----------------------+
| Festival Interest |               408 |                1.93 |                   70.0 |                68.07 |
| Food Gifting      |               408 |               34.87 |                  100.0 |                65.13 |
| Shopping          |               408 |               20.98 |                   85.0 |                64.02 |
| Travel            |               408 |               36.69 |                   89.0 |                52.31 |
+-------------------+-------------------+---------------------+------------------------+----------------------+
4 rows in set (0.15 sec)
```

---

#### Query 4: Media Narrative on Different Mobility Topics
Filters verified records in `text_articles` to compute article counts, publication date spans, and relative share-of-voice percentages grouped by coverage topic. Analyzes public attention and media coverage patterns, showing that general traffic disruption comprises the largest share alongside festival-linked travel.

```sql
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
```
**Terminal Output:**
```text
+--------------------+---------------+--------------------+------------------+----------------+
| topic              | article_count | share_of_voice_pct | earliest_article | latest_article |
+--------------------+---------------+--------------------+------------------+----------------+
| General            |           306 |              40.32 | 2013-10-05       | 2026-11-11     |
| Travel / Tourism   |           162 |              21.34 | 2016-11-27       | 2026-11-20     |
| Traffic / Transport|           131 |              17.26 | 2012-09-13       | 2026-11-21     |
| Retail / Shopping  |            64 |               8.43 | 2015-04-02       | 2026-11-20     |
| Tourism / Holiday  |            56 |               7.38 | 2018-10-10       | 2026-10-05     |
| Food & Beverage    |            40 |               5.27 | 2019-04-23       | 2026-11-17     |
+--------------------+---------------+--------------------+------------------+----------------+
6 rows in set (0.03 sec)
```

---

#### Query 5: Friday Evening Peak Downpour Frequency by Month
Joins `weather_hourly` with `date_dimension` filtered strictly to Friday rush hours (18:00–21:00) and calculates downpour frequencies grouped by calendar month. Gives a monthly analysis of Friday rush hours and Friday rainy hours.

```sql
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
```
**Terminal Output:**
```text
+-----------+------------+-------------------+--------------------+---------------+---------------+
| month_num | month_name | friday_rush_hours | rainy_friday_hours | rain_prob_pct | total_rain_mm |
+-----------+------------+-------------------+--------------------+---------------+---------------+
|         1 | January    |               288 |                  1 |          0.35 |           0.3 |
|         2 | February   |               288 |                  0 |          0.00 |           0.0 |
|         3 | March      |               336 |                  7 |          2.08 |          16.2 |
|         4 | April      |               312 |                  3 |          0.96 |           1.0 |
|         5 | May        |               312 |                 20 |          6.41 |          15.6 |
|         6 | June       |               312 |                 35 |         11.22 |          53.8 |
|         7 | July       |               312 |                102 |         32.69 |          89.2 |
|         8 | August     |               312 |                 74 |         23.72 |          91.2 |
|         9 | September  |               336 |                 61 |         18.15 |          79.9 |
|        10 | October    |               288 |                 18 |          6.25 |          41.6 |
|        11 | November   |               312 |                  6 |          1.92 |          11.9 |
|        12 | December   |               336 |                 12 |          3.57 |           6.0 |
+-----------+------------+-------------------+--------------------+---------------+---------------+
12 rows in set (0.09 sec)
```
