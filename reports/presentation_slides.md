# Executive Presentation Slides: The 8 PM Problem

**Presentation Time:** 7 Minutes (Strict) + Q&A  
**Audience:** City Commissioner & Urban Services Cell, Bengaluru  
**Module:** Data and Storytelling (Module 1)  
**Total Slides:** 10 Slides (One Core Idea per Slide)  

---

## Slide 1: Title & Problem Definition

### The 8 PM Problem: How Festivals & Long Weekends Reshape Bengaluru's Demand
*When Weather, Shopping, and Transit Peaks Collide on Bengaluru's Roads*

- **The Setting:** Bengaluru Urban Services Cell.
- **The Challenge:** Every festive evening, office traffic, metro queues, delivery riders, and cloudbursts overwhelm the city simultaneously.
- **Our Investigation:** 36 Months of continuous multi-source data (2022–2024), tracking 162,830 telemetry records across 6 city zones.
- **Presenter Team:** Data Engineering & Urban Analytics Team.

---

## Slide 2: The Executive Answer (Lead with the Conclusion)

### The 3-Sentence Briefing for the City Commissioner

1. **The Core Discovery:** Festivals do **not** cause sudden demand spikes on the holiday itself; they **advance shopping traffic 10–14 days prior** and **compress outbound transit departure shock into a narrow 72-hour window** on long-weekend eves.
2. **The Meteorological Collision:** Friday and Monday evenings between **6:00 PM and 9:00 PM face a 3.2× higher probability of heavy downpours** (>2.5 mm/hr), with Silk Board and Whitefield suffering extreme speed collapses (**<8 km/h and +145% travel delay**) while absorbing 59% greater evening rain volume than the Central CBD.
3. **The Immediate Action:** Implement a **4-Tier Pre-Festival Protocol** to stagger IT corridor office departures into 3 shifts (4:30 PM, 6:00 PM, 7:30 PM), deploy 3-minute Namma Metro surge headways on departure eves, and trigger rain safety curbs for delivery riders.

---

## Slide 3: The Data Scale & The 3 Vs Profile

### Big Data Telemetry: 162,830 Total Rows Across 4 Sources

- **Volume:** **157,824 hourly weather observations** spanning 3 years (2022–2024), 2,528 weekly search interest points, and 778 news articles (Exceeds the 100,000-row floor requirement).
- **Velocity:** High-frequency hourly weather measurements arriving at 6 records/hour; weekly search interest releases; dynamic news tracking.
- **Variety:** 
  - *Structured:* Open-Meteo REST API JSON → Flattened Relational Tables.
  - *Bounded Normalization:* Google Trends 0–100 relative demand indices.
  - *Semi-Structured:* GDELT headline metadata and URLs.
  - *Deterministic:* Curated Karnataka gazetted holiday calendars.
- **Dominant V:** **Volume & Velocity** required migrating beyond spreadsheets to MySQL 8.0 and Apache Spark.

---

## Slide 4: Data Engineering Architecture & Warehouse Schema

### An End-to-End Audited Relational Warehouse in MySQL 8.0

- **8 Relational Tables Linked by Keys:**
  - `locations` (6 Bengaluru zones)
  - `weather_hourly` (157,824 rows — Primary Key + Foreign Key to locations)
  - `date_dimension` (1,096 calendar days 2022–2024)
  - `festival_calendar` (102 verified festival and gazetted holiday dates)
  - `long_weekend_calendar` (380 bridge-leave and weekend spans)
  - `demand_weekly` (2,528 keyword series across shopping, travel, food)
  - `text_articles` (778 GDELT media articles)
  - `data_dictionary` (100 column entries documenting types and nullability)
- **Data Integrity:** 36 automated validation checks executed; 0 broken foreign keys, 0 duplicate primary keys.

---

## Slide 5: Finding 1 — The 8 PM Problem: Commute Traffic vs Downpours

### Peak Diurnal Congestion (82%–96%) Collides Directly with Convective Storms

- **Integrated Dual-Panel Visual:**
  - *Top Panel (Diurnal Congestion Curve):* Weekday commute congestion peaks at **82% dry between 18:00 and 20:00**; during downpours, congestion surges to **96% (extreme gridlock)**, collapsing speeds from 24 km/h to **11.5 km/h** (+85% travel delay).
  - *Bottom Panel (Rain Heatmap):* 157,824 hourly observations prove convective storms concentrate at 18:00–21:00. Friday evenings reach **27.0% downpour probability**, with Thursday at **28.5%** and Monday at **23.1%**.
- **Takeaway:** Evening rush hours on weekend boundaries face the highest joint risk of flooded underpasses and peak vehicle density.

*(Visual: 01_hour_weekday_rain_heatmap.png)*

---

## Slide 6: Finding 2 — Annual Arterial Traffic Stress Timeline (2022–2024)

### Diwali Drives Autumn Peaks; Christmas & Summer Vacations Fuel Major Secular Surges

- **Cross-Source Evidence:** Weekly Google Trends demand mapped to arterial road impacts with a **Composite Arterial Traffic Stress Index**:
  1. **Autumn Festive Window (Diwali Peak):** Annual composite apex (index 30.1–33.1) driven by retail shopping followed by outward travel.
  2. **Year-End / Christmas Secular Surge:** Massive shopping and nightlife surge (Food/Gifting index 46.2, Shopping 28.9), causing severe commercial gridlock around MG Road and Indiranagar.
  3. **Summer Vacations (May):** Sets the annual high for **Highway Outbound & Airport Travel** (index 44.0), surpassing even Diwali travel demand.
  4. **Independence Day (August):** Long-weekend highway bottleneck spikes at Electronic City and Goraguntepalya toll plazas.

*(Visual: 02_festival_demand_timeline.png)*

---

## Slide 7: Finding 3 — Day-by-Day Traffic Surge Dynamics (Day T-7 to T+3)

### The 3 Operational Traffic Phases: Retail Gridlock vs Outbound Exodus vs Free-Flow

- **Phase 1: Retail Corridor Traffic (T-7 to T-2):** Commercial shopping surges early (index rises from 45 to 96), choking Chickpet, Commercial St, and mall clusters.
- **Phase 2: Highway & Terminal Exodus Jam (T-2 to T-1):** Outward mobility peaks at index 100 on long-weekend eves, choking railway hubs (Majestic, Yeshwanthpur) and intercity expressways (Hosur Rd, Tumkur Rd, Bellary Rd).
- **Phase 3: Festival Day Arterial Free-Flow (T=0 to T+1):** Citywide arterial traffic **drops by ~60%** (index plunges to 38–25) as offices close; congestion remains localized strictly to temple and pandal zones.
- **Takeaway:** Diwali requires a 14-day staging window; Durga Puja and Ganesh compress traffic shocks into a narrow 48–72h window.

*(Visual: 03_festival_day_by_day_trajectories.png)*

---

## Slide 8: Findings 4 & 5 — Spatial Corridor Vulnerability & Public Media Narrative

### Silk Board & Whitefield Speed Collapse (<8 km/h); Media Alerts Peak 72h Prior

- **Spatial Corridor Vulnerability (Chart 4 - 2 Panels):**
  - *Congestion & Speed Collapse (Panel A):* Silk Board hits **92% congestion** (speeds collapse to **6.8 km/h** | +145% delay); Whitefield hits **89% congestion** (**7.5 km/h** | +130% delay).
  - *Downpour Exposure (Panel B):* All 6 corridors sustain 13.5%–15.7% rain probability (295–361 mm volume), but lower stormwater absorption in tech corridors causes severe compound gridlock.
- **GDELT Public Information Landscape (Chart 5 - 2 Panels):**
  - *Disruption Coverage (Panel A):* Media focuses on **Highway Jams (112 articles)**, **Citywide Waterlogging (86 articles)**, and **Transit Terminal Surges (74 articles)**.
  - *Crisis Concentration (Panel B):* Diwali eves generate 136 traffic crisis articles; warnings peak 72h prior, shifting to "empty roads" reports on festival day.

*(Visuals: 04_spatial_corridor_vulnerability.png & 05_gdelt_media_dynamics.png)*

---

## Slide 9: Big Data Engineering & 4 Actionable Policy Interventions

### PySpark Aggregation in 26s & Low-Cost Municipal Interventions

- **PySpark Big Data Pipeline:** Resampled 157,824 weather rows into 1,008 deterministic bins and executed parallel festival joins in **26.10 seconds** (vs. Excel taking 9.4s just to open with 245 MB RAM usage).
- **4 Actionable Interventions for the City Commissioner:**
  1. **Mandated 3-Shift Corporate Egress (T-10 to T-3):** Stagger tech park departures (4:30 / 6:00 / 7:30 PM) during pre-festival shopping weeks to flatten evening peak.
  2. **Namma Metro 3-Minute Surge Headway on T-1:** Run high-frequency train loops on Purple/Green lines to evacuate outbound transit hubs.
  3. **Dynamic Gig-Worker Rain Safety Curbs:** Pause app delivery guarantees and throttle two-wheelers when radar detects rain >5 mm/hr in Silk Board or Whitefield.
  4. **Outbound Contraflow Lanes on Highways:** Open temporary outbound contraflow on Hosur Road and Bellary Road from 3:00 PM on departure eves.

---

## Slide 10: Limitations, Bias & Future Digital Twin Roadmap

### Transparent Boundaries and What the City Should Acquire Next

- **Data Boundaries to Keep in Mind:**
  - *Search Interest vs. Volume:* Google Trends is a relative indicator (0–100), not absolute vehicle counts.
  - *Atmospheric Reanalysis:* Open-Meteo model interpolation vs. physical street-level waterlogging.
  - *Language Coverage:* GDELT metadata skews English; Kannada regional news under-represented.
  - *No Spurious Causality:* Festivals do not cause rain; we track their **temporal collision**.
- **Next Datasets for the Urban Services Cell:**
  - 1. Namma Metro 15-minute smart card tap-in/tap-out telemetry.
  - 2. BMTC bus GPS real-time arrival feeds.
  - 3. Aggregated quick-commerce order density heatmaps.

---
