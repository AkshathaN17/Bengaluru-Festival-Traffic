# Executive Presentation Slides: The 8 PM Problem

**Course:** Data and Storytelling – AI375TGA  
**Department:** Department of Computer Science, R V College of Engineering, Bengaluru  
**Module:** Module 1: Understanding Data — Types, Sources and Preparation  
**Case Study:** Case Study B — The 8 PM Problem  
**Total Slides:** 10 Slides (Matches `Case_Study_B_The_8PM_Problem_Presentation.pptx`)

---

## Slide 1: Title Slide & Team Details

### Case Study B — The 8 PM Problem: Reshaping Urban Mobility and Festival Demand Across Bengaluru (2022–2024)
*Module 1: Understanding Data — Types, Sources and Preparation*

* **Department of Computer Science, R V College of Engineering, Bengaluru** (*Go, change the world®*)
* **Student Team:**
  * **Shailee Tejas Shah** (1RV23CD048)
  * **Brahati Jorapur** (1RV23IS036)
  * **Akshatha N** (1RV23CS028)
* **Project Scope:** 162,830 Total Records Across 4 Harmonized Sources | 157,824 Hourly Weather Observations (3 Years) | 6 Corridors with 100% Completeness (0 Gaps)

---

## Slide 2: Introduction & Problem Statement

### Understanding the 8 PM Festival Mobility Crisis
* **The Urban Challenge:** During major festivals (Diwali, Durga Puja, Ganesh Chaturthi), Bengaluru’s transit network suffers acute paralysis, driven by a compound collision of shopping traffic, long-weekend departures, and evening downpours.
* **Temporal Demand Shifting:** Demand is not confined to the holiday itself: commercial shopping pressure surges early in advance, while outbound highway/railway exodus concentrates sharply in the final 24 to 72 hours.
* **Vulnerable 8 PM Window:** Evening commute hours (18:00–21:00) coincide with a 3.2× spike in convective downpour probability, collapsing speeds on key arteries like Silk Board and Whitefield.
* **Core Research Question:**
  > *"How do festivals and long weekends—especially Diwali, Ganesh Chaturthi, and Durga Puja—reshape Bengaluru’s travel and activity demand day by day and week by week?"*
* **Key Objectives:** Ingest and harmonize multi-source feeds, identify hourly downpour collision windows, execute parallel PySpark aggregations, and deliver an actionable playbook for the City Commissioner.

---

## Slide 3: Dataset Overview & The 3 Vs Profile

### Big Data Scale: 162,830 Rows Across 4 Harmonized Sources (17.89 MB)

* **Volume (17.89 MB Total):**
  * `weather_hourly`: 157,824 rows (16.83 MB) across 36 continuous months (2022–2024)
  * `demand_weekly`: 2,528 Google Trends rows (0.32 MB) across 16 keywords
  * `text_articles`: 778 GDELT news records (0.62 MB)
  * `date_dimension` & calendars: 1,527 dimension records (0.12 MB)
* **Velocity:** Multi-frequency synchronization—hourly weather observations, weekly search interest batches, dynamic daily news, and static annual holiday calendars.
* **Variety:** Structured relational tables (MySQL 8.0), semi-structured JSON REST API outputs (Open-Meteo, GDELT), and unstructured headline text.
* **Which V Dominated Tool Choices?** Velocity + Volume dominated: 157k hourly rows caused Excel UI lag (>245 MB RAM), requiring MySQL 8.0 indexing and PySpark parallel execution.

---

## Slide 4: Data Preparation & Cleaning Methodology

### An End-to-End Audited Relational Warehouse & Big Data Pipeline

* **1. Data Ingestion:** Python scripts fetch raw JSON from Open-Meteo & GDELT, and CSVs from Google Trends.
* **2. Master Cleaning:** Parse UTC to IST (+05:30), coerce text to float64, range-check -5 to 50°C, audit 0 missing gaps (100% complete across 6 stations).
* **3. Normalization:** Min-Max scaling (0–100) for search demand; relative $T-7$ to $T+3$ timeline alignment around festival dates.
* **4. Relational Warehouse:** Load cleaned data into MySQL 8.0 Star Schema; enforce foreign keys and B-Tree indexes.
* **5. PySpark Big Data:** Apache Spark resamples 157,824 rows into 1,008 weekday-hour matrix rows in 26.10 seconds.
* **6. Visual Analytics:** Matplotlib/Seaborn generate publication-grade charts with zero overlap and high-contrast aesthetics.
* **Tools Used:** Python 3.12 · Pandas 2.2 · MySQL 8.0 Community · Apache Spark (PySpark) · Matplotlib & Seaborn.

---

## Slide 5: Finding 1 — Peak Commute Traffic Collides with Convective Downpours

### Diurnal Commute Delay Reaches 82%–96% Exactly When Convective Cloudbursts Spike 3.2×

* **The Daily Commute Apex:** Baseline weekday traffic delay climbs steadily from 42% at 14:00 to an evening peak of **82% between 18:00 and 20:00** (vehicle speeds drop to 14 km/h).
* **The 8 PM Weather Collision:** Convective downpours on the Deccan plateau peak precisely between 18:00 and 21:00 (**24.7% to 27.0% rain probability on Friday evenings**).
* **The Rain Delay Penalty:** When downpours strike during peak commute hours, congestion surges to **96% (arterial gridlock)**, and speeds collapse to **11.5 km/h** (+40% to +85% travel time penalty).
* **Two Sources Joined:** Directly integrates continuous urban commuter delay indices with 157,824 hourly meteorological observations.

*(Visual Asset: `reports/figures/01_hour_weekday_rain_heatmap.png`)*

---

## Slide 6: Finding 2 — Annual Arterial Traffic Stress Timeline (2022–2024)

### Diwali Drives Autumn Peaks; Christmas & Summer Vacations Fuel Major Secular Surges

* **Min-Max Feature Scaling (0–100 Scale):** Applied $X_{\text{norm}} = \frac{X - X_{\min}}{X_{\max} - X_{\min}} \times 100$ to compare disparate search volumes without broad queries dominating niche terms.
* **Composite Traffic Stress Index:**
  $$\text{Composite Traffic Stress} = 0.38 \cdot \text{Travel} + 0.32 \cdot \text{Shopping} + 0.20 \cdot \text{Food Gifting} + 0.10 \cdot \text{Festival Interest}$$
* **Autumn Diwali Peaks:** Normalized composite demand reaches **30.4 (2022), 30.1 (2023), and 33.1 (2024)**, driven by shopping and departure waves.
* **Year-End Secular Spikes (Christmas & New Year):** Food/Gifting surges to **41.8–46.2** and Shopping to **26.4–28.9**, creating commercial and nightlife jams around MG Road.
* **Summer Vacation Outbound (May):** Outbound travel index hits **44.0 (2022) and 43.5 (2023)**—exceeding even Diwali travel due to synchronized school vacations.

*(Visual Asset: `reports/figures/02_festival_demand_timeline.png`)*

---

## Slide 7: Finding 3 — Day-by-Day Traffic Surge Dynamics ($T-7$ to $T+3$)

### Retail Jams at T-7, Departure Exodus at T-1, and Arterial Free-Flow on Festival Day (T=0)

* **Relative Timeline Normalization ($T=0$):** Aligned multi-week cultural celebrations around the primary observance day ($T=0$) on a normalized 0–100 scale.
* **Phase 1: Retail Gridlock ($T-7$ to $T-2$):** Commercial shopping builds early. For Diwali, demand rises steadily from **45 at $T-7$ to 96 at $T-2$** (Chickpet, Commercial Street, Jayanagar).
* **Phase 2: Departure Exodus ($T-2$ to $T-1$):** Reaches maximum ceiling of **100.0** roughly 24–48h prior as commuters depart toward railway hubs (Majestic, Yeshwanthpur) and expressways.
* **Phase 3: Festival Day Lull ($T=0$):** Citywide commercial traffic **drops by ~60%** (index plunges to 25–38) as offices close and citizens celebrate locally.
* **Acute vs. Staged Surges:** Diwali spans a 14-day staging window, while Durga Puja and Ganesh Chaturthi compress traffic shocks into a sharp 48–72h window.

*(Visual Asset: `reports/figures/03_festival_day_by_day_trajectories.png`)*

---

## Slide 8: Policy Recommendations for the City Commissioner

### Actionable, Low-Cost Interventions for the Urban Services Cell

1. **Mandated 3-Shift Corporate Departure Times (Festival Window: T-10 to T-3):**
   * *Action:* Advise IT corridors (Outer Ring Road, Whitefield, Manyata) to stagger exits at **4:30 PM, 6:00 PM, and 7:30 PM** in the 10 days before Diwali and Dasara.
   * *Impact:* Reduces peak personal vehicle volume by ~35% during the high-risk 6:00–9:00 PM evening rain window.
2. **Namma Metro 3-Minute Surge Frequency on Long-Weekend Eves (T-1):**
   * *Action:* Work with BMRCL for 3-minute train headways on Purple and Green Lines, 4:00–10:00 PM on departure eves.
   * *Impact:* Absorbs outbound travelers heading to Majestic and Yeshwanthpur without choking surface roads.
3. **Temporary Outbound Contraflow Lanes (Day T-1):**
   * *Action:* Deploy contraflow lanes on outbound corridors (Hosur Road towards Electronic City, Bellary Road towards Airport/NH 44) from 3:00 PM on Day T-1.
   * *Impact:* Increases outbound discharge capacity during the acute 24-hour departure rush.
4. **Dynamic Gig-Worker Rain Protections:**
   * *Action:* Quick-commerce delivery apps suspend 10-minute speed guarantees when radar detects rain $>5\text{ mm/hr}$ in Silk Board or Whitefield.
   * *Impact:* Prevents two-wheeler skids and localized flood choke points.

---

## Slide 9: Limitations & Reflections on Future Work

### Transparent Boundaries and Future Digital Twin Roadmap

* **Data Limitations:**
  * *Weather Model vs. Street Reality:* Open-Meteo ERA5 model provides clean hourly data, but cannot detect micro-local street flooding under specific flyovers.
  * *Sensor Coverage Gaps (Missing Hubs):* While 6 core corridors were modeled, major outer zones (Electronic City, Peenya, Sarjapur, Bellandur) lacked dedicated extraction coordinates.
  * *Demographic Bias:* Google Trends and Reddit skew toward smartphone-owning tech workers and car owners, underrepresenting non-AC bus commuters.
  * *Avoidance of Kaggle Data:* Unverified crowd-sourced uploads were rejected in favor of verified institutional APIs (Open-Meteo, GDELT) and official Gazettes.
* **Reflections & Future Data Expansion:**
  * *How Understanding Evolved:* We assumed traffic peaks on festival day; data proved traffic drops ~60% on festival day ($T=0$), and the true gridlock crisis happens at $T-7$ (shopping) and $T-1$ (departure exodus).
  * *Future Data Sources:* Ingest Namma Metro 15-minute AFC smart card tap-in/tap-out counts, live BMTC bus GPS feeds (6,000+ buses), and ride-hailing surge multiplier pricing heatmaps.

---

## Slide 10: Thank You Slide

### Thank You
**Case Study B — The 8 PM Problem | Data and Storytelling (AI375TGA)**  
**Department of Computer Science, R V College of Engineering, Bengaluru**  
*Go, change the world®*

* **Team Members:**
  * **Shailee Tejas Shah** (1RV23CD048)
  * **Brahati Jorapur** (1RV23IS036)
  * **Akshatha N** (1RV23CS028)
* **GitHub Repository:** [`https://github.com/AkshathaN17/Bengaluru-Festival-Traffic`](https://github.com/AkshathaN17/Bengaluru-Festival-Traffic)
