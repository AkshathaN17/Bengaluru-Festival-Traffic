# Google Trends Files Missing

**Generated:** 2026-11-21T05:41:59.201649+00:00

## Status

No Google Trends CSV files were found in:

```
E:\Desktop\8PM Problem\bengaluru_festival_demand\data\raw\google_trends
```

## Why Manual Download Is Required

Google Trends requires browser-based human verification and does not offer
an open machine-accessible API for historical data. Automated scraping violates
Google's Terms of Service.

## How to Download

### Step-by-Step

1. Open each URL below in **Chrome or Firefox** (logged into your Google account
   for best resolution — though a session without login also works).
2. Adjust the date range selector to **1 Jan 2022 – 31 Dec 2024**.
3. Set the region to **India** (top bar, default is "Worldwide").
4. Click the **⬇ Download** icon (top-right corner of the trend chart).
5. The browser will download a file called `multiTimeline.csv`.
6. **Rename** it to the target filename shown below.
7. Place the renamed file in `E:\Desktop\8PM Problem\bengaluru_festival_demand\data\raw\google_trends`.
8. Re-run this script.

### Files Required

| Target filename | Keywords | URL |
|---|---|---|
| `trends_shopping.csv` | online shopping, offline shopping, mall, ecommerce | [Open in Trends](https://trends.google.com/trends/explore?date=2022-01-01%202024-12-31&geo=IN&q=online%20shopping,offline%20shopping,mall,ecommerce) |
| `trends_food_gifting.csv` | food delivery, gift, sweets, restaurant | [Open in Trends](https://trends.google.com/trends/explore?date=2022-01-01%202024-12-31&geo=IN&q=food%20delivery,gift,sweets,restaurant) |
| `trends_travel.csv` | flight booking, train ticket, hotel booking, travel | [Open in Trends](https://trends.google.com/trends/explore?date=2022-01-01%202024-12-31&geo=IN&q=flight%20booking,train%20ticket,hotel%20booking,travel) |
| `trends_festival_interest.csv` | Diwali, Ganesh Chaturthi, Dasara, Ugadi | [Open in Trends](https://trends.google.com/trends/explore?date=2022-01-01%202024-12-31&geo=IN&q=Diwali,Ganesh%20Chaturthi,Dasara,Ugadi) |

### ⚠ Important: Normalisation Scope

Keywords downloaded **together in one request** share the same 0–100 scale
and CAN be compared. Keywords downloaded in **separate requests/files** use
different normalisation bases and **CANNOT be directly combined into a
single demand index**. This script enforces this rule and will warn you if
you attempt cross-file combination.

## After Downloading

```bash
python scripts/04_process_google_trends.py
```

Output will appear in `data/staging/google_trends_standardized.csv`.
