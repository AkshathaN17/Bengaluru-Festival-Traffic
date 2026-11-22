"""
05_build_festival_calendar.py
------------------------------
Builds a verified Karnataka / Bengaluru festival and public holiday calendar
for 2022, 2023, and 2024.

All dates are HARDCODED from verified authoritative sources and are NOT
computed algorithmically (lunisolar calendar calculation is error-prone;
hand-verified dates are safer for a 3-year window).

Outputs
-------
  data/processed/festival_calendar.csv        — primary event-level table
  data/processed/long_weekend_calendar.csv    — long-weekend & bridge analysis
  data/raw/festival_calendar/festival_events_raw.csv  — raw event seed data

Sources
-------
  https://www.india.gov.in/calendar               (national public holidays)
  https://www.drikpanchang.com                    (Hindu / religious dates)
  https://www.timeanddate.com/holidays/india/     (cross-verification)
  Karnataka Government Gazette notifications      (state-specific holidays)
"""

import sys
import csv
import logging
from pathlib import Path
from datetime import date, timedelta
from typing import Optional
import uuid

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import pandas as pd

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR    = PROJECT_ROOT / "data" / "processed"
RAW_FESTIVAL_DIR = PROJECT_ROOT / "data" / "raw" / "festival_calendar"
LOG_DIR          = PROJECT_ROOT / "logs"

for d in [PROCESSED_DIR, RAW_FESTIVAL_DIR, LOG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_PATH = LOG_DIR / "festival_calendar_build.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.FileHandler(LOG_PATH, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("festival_calendar")

# ---------------------------------------------------------------------------
# Source URLs
# ---------------------------------------------------------------------------
SOURCE_NATIONAL  = "https://www.india.gov.in/calendar"
SOURCE_RELIGIOUS = "https://www.drikpanchang.com"

# ---------------------------------------------------------------------------
# Verified event seed data
# Each entry: (event_name, event_date_str, event_type, festival_category,
#              official_holiday_flag, source_url, verification_status, notes)
# ---------------------------------------------------------------------------

VERIFIED_EVENTS = [
    # ---- Diwali ----
    ("Diwali", "2022-10-24", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Main Diwali day (Lakshmi Puja). Dates from drikpanchang.com cross-checked with India.gov.in."),
    ("Diwali", "2023-11-12", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Main Diwali day (Lakshmi Puja)."),
    ("Diwali", "2024-11-01", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Main Diwali day (Lakshmi Puja)."),

    # ---- Ganesh Chaturthi ----
    ("Ganesh Chaturthi", "2022-08-31", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Start of 10-day festival. Karnataka state holiday."),
    ("Ganesh Chaturthi", "2023-09-19", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Start of 10-day festival. Karnataka state holiday."),
    ("Ganesh Chaturthi", "2024-09-07", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Start of 10-day festival. Karnataka state holiday."),

    # ---- Navratri / Durga Puja start ----
    ("Navratri / Durga Puja (Start)", "2022-09-26", "Festival", "Hindu", False,
     SOURCE_RELIGIOUS,
     "verified",
     "Navratri start date; 9 days leading to Dasara. Not a full public holiday in Karnataka."),
    ("Navratri / Durga Puja (Start)", "2023-10-15", "Festival", "Hindu", False,
     SOURCE_RELIGIOUS,
     "verified",
     "Navratri start date; 9 days leading to Dasara."),
    ("Navratri / Durga Puja (Start)", "2024-10-03", "Festival", "Hindu", False,
     SOURCE_RELIGIOUS,
     "verified",
     "Navratri start date; 9 days leading to Dasara."),

    # ---- Dasara / Dussehra ----
    ("Dasara / Dussehra", "2022-10-05", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Vijayadashami — Karnataka's state festival. Mysuru Dasara celebrations peak on this day."),
    ("Dasara / Dussehra", "2023-10-24", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Vijayadashami."),
    ("Dasara / Dussehra", "2024-10-12", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Vijayadashami."),

    # ---- Ugadi ----
    ("Ugadi", "2022-04-02", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Karnataka / Telugu New Year. Karnataka state holiday."),
    ("Ugadi", "2023-03-22", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Karnataka / Telugu New Year."),
    ("Ugadi", "2024-04-09", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Karnataka / Telugu New Year."),

    # ---- Makar Sankranti ----
    ("Makar Sankranti", "2022-01-14", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Solar transit festival. Karnataka state holiday."),
    ("Makar Sankranti", "2023-01-14", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Solar transit festival."),
    ("Makar Sankranti", "2024-01-15", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Solar transit — falls on 15 Jan in 2024 due to precise solar entry time after midnight."),

    # ---- Holi ----
    ("Holi", "2022-03-18", "Festival", "Hindu", False,
     SOURCE_RELIGIOUS,
     "verified",
     "Main Holi day (Dhulandi). Not a Karnataka state holiday but widely observed."),
    ("Holi", "2023-03-08", "Festival", "Hindu", False,
     SOURCE_RELIGIOUS,
     "verified",
     "Main Holi day."),
    ("Holi", "2024-03-25", "Festival", "Hindu", False,
     SOURCE_RELIGIOUS,
     "verified",
     "Main Holi day."),

    # ---- Christmas ----
    ("Christmas", "2022-12-25", "Festival", "Christian", True,
     SOURCE_NATIONAL,
     "verified",
     "National public holiday."),
    ("Christmas", "2023-12-25", "Festival", "Christian", True,
     SOURCE_NATIONAL,
     "verified",
     "National public holiday."),
    ("Christmas", "2024-12-25", "Festival", "Christian", True,
     SOURCE_NATIONAL,
     "verified",
     "National public holiday."),

    # ---- Eid ul-Fitr ----
    ("Eid ul-Fitr", "2022-05-03", "Festival", "Islamic", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Subject to moon sighting; date per drikpanchang.com / govt notification."),
    ("Eid ul-Fitr", "2023-04-21", "Festival", "Islamic", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Subject to moon sighting."),
    ("Eid ul-Fitr", "2024-04-10", "Festival", "Islamic", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Subject to moon sighting."),

    # ---- Eid ul-Adha ----
    ("Eid ul-Adha", "2022-07-10", "Festival", "Islamic", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Bakrid. Subject to moon sighting."),
    ("Eid ul-Adha", "2023-06-29", "Festival", "Islamic", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Bakrid."),
    ("Eid ul-Adha", "2024-06-17", "Festival", "Islamic", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Bakrid."),

    # ---- Independence Day ----
    ("Independence Day", "2022-08-15", "Public Holiday", "National", True,
     SOURCE_NATIONAL,
     "verified",
     "National public holiday. Fixed date."),
    ("Independence Day", "2023-08-15", "Public Holiday", "National", True,
     SOURCE_NATIONAL,
     "verified",
     "National public holiday."),
    ("Independence Day", "2024-08-15", "Public Holiday", "National", True,
     SOURCE_NATIONAL,
     "verified",
     "National public holiday."),

    # ---- Republic Day ----
    ("Republic Day", "2022-01-26", "Public Holiday", "National", True,
     SOURCE_NATIONAL,
     "verified",
     "National public holiday. Fixed date."),
    ("Republic Day", "2023-01-26", "Public Holiday", "National", True,
     SOURCE_NATIONAL,
     "verified",
     "National public holiday."),
    ("Republic Day", "2024-01-26", "Public Holiday", "National", True,
     SOURCE_NATIONAL,
     "verified",
     "National public holiday."),

    # ---- Karnataka Rajyotsava ----
    ("Karnataka Rajyotsava", "2022-11-01", "Public Holiday", "State", True,
     SOURCE_NATIONAL,
     "verified",
     "Karnataka Formation Day / Kannada Rajyotsava. Karnataka state holiday. Fixed date."),
    ("Karnataka Rajyotsava", "2023-11-01", "Public Holiday", "State", True,
     SOURCE_NATIONAL,
     "verified",
     "Karnataka Formation Day."),
    ("Karnataka Rajyotsava", "2024-11-01", "Public Holiday", "State", True,
     SOURCE_NATIONAL,
     "verified",
     "Karnataka Formation Day. NOTE: coincides with Diwali in 2024."),

    # ---- Good Friday ----
    ("Good Friday", "2022-04-15", "Festival", "Christian", True,
     SOURCE_NATIONAL,
     "verified",
     "National public holiday."),
    ("Good Friday", "2023-04-07", "Festival", "Christian", True,
     SOURCE_NATIONAL,
     "verified",
     "National public holiday."),
    ("Good Friday", "2024-03-29", "Festival", "Christian", True,
     SOURCE_NATIONAL,
     "verified",
     "National public holiday."),

    # ---- May Day / Labour Day ----
    ("May Day / Labour Day", "2022-05-01", "Public Holiday", "National", True,
     SOURCE_NATIONAL,
     "verified",
     "International Workers Day. Karnataka state holiday. Fixed date."),
    ("May Day / Labour Day", "2023-05-01", "Public Holiday", "National", True,
     SOURCE_NATIONAL,
     "verified",
     "May Day."),
    ("May Day / Labour Day", "2024-05-01", "Public Holiday", "National", True,
     SOURCE_NATIONAL,
     "verified",
     "May Day."),

    # ---- Ram Navami ----
    ("Ram Navami", "2022-04-10", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Karnataka state holiday."),
    ("Ram Navami", "2023-03-30", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Karnataka state holiday."),
    ("Ram Navami", "2024-04-17", "Festival", "Hindu", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Karnataka state holiday."),

    # ---- Muharram ----
    ("Muharram", "2022-08-09", "Festival", "Islamic", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Islamic New Year / Ashura. Subject to moon sighting."),
    ("Muharram", "2023-07-29", "Festival", "Islamic", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Muharram."),
    ("Muharram", "2024-07-17", "Festival", "Islamic", True,
     SOURCE_RELIGIOUS,
     "verified",
     "Muharram."),
]

# ---------------------------------------------------------------------------
# Multi-day festival definitions
# key = event_name as appears in VERIFIED_EVENTS
# value = dict with expansion rule
# ---------------------------------------------------------------------------

MULTIDAY_RULES = {
    # Ganesh Chaturthi lasts 10 days from start date
    "Ganesh Chaturthi": {
        "duration_days": 10,
        "anchor": "start",   # start_date = event_date, end_date = event_date + 9
    },
    # Diwali: 3 days (day before, Diwali, day after)
    "Diwali": {
        "duration_days": 3,
        "anchor": "middle",  # start_date = event_date - 1, end_date = event_date + 1
    },
    # Navratri: 9 days ending the day before Dasara (the Dasara row marks the end)
    # We store Navratri as a separate row based on the "Navratri / Durga Puja (Start)" seed.
    "Navratri / Durga Puja (Start)": {
        "duration_days": 9,
        "anchor": "start",   # 9 days of Navratri; Dasara is day 10
    },
}


def compute_dates(event_name: str, event_date: date) -> tuple[date, date, int]:
    """
    Return (start_date, end_date, duration_days) for an event.
    Single-day events have start == end.
    """
    rule = MULTIDAY_RULES.get(event_name)
    if rule is None:
        return event_date, event_date, 1

    n = rule["duration_days"]
    anchor = rule["anchor"]

    if anchor == "start":
        return event_date, event_date + timedelta(days=n - 1), n
    elif anchor == "middle":
        half = n // 2
        return event_date - timedelta(days=half), event_date + timedelta(days=n - half - 1), n
    elif anchor == "end":
        return event_date - timedelta(days=n - 1), event_date, n
    else:
        return event_date, event_date, 1


def build_festival_calendar() -> pd.DataFrame:
    """Build the primary festival_calendar DataFrame from VERIFIED_EVENTS."""
    rows = []
    for (event_name, date_str, event_type, festival_category,
         official_holiday_flag, source_url, verification_status, notes) in VERIFIED_EVENTS:

        event_date = date.fromisoformat(date_str)
        start_date, end_date, duration_days = compute_dates(event_name, event_date)

        rows.append({
            "event_id":            str(uuid.uuid4()),
            "event_name":          event_name,
            "event_date":          event_date.isoformat(),
            "event_type":          event_type,
            "festival_category":   festival_category,
            "state":               "Karnataka",
            "official_holiday_flag": official_holiday_flag,
            "start_date":          start_date.isoformat(),
            "end_date":            end_date.isoformat(),
            "duration_days":       duration_days,
            "source_url":          source_url,
            "verification_status": verification_status,
            "notes":               notes,
        })

    df = pd.DataFrame(rows)
    df["event_date"] = pd.to_datetime(df["event_date"])
    df["start_date"] = pd.to_datetime(df["start_date"])
    df["end_date"]   = pd.to_datetime(df["end_date"])
    df = df.sort_values(["event_date", "event_name"]).reset_index(drop=True)
    return df


# ---------------------------------------------------------------------------
# Long-weekend / bridge leave analysis
# ---------------------------------------------------------------------------

def build_long_weekend_calendar(festival_df: pd.DataFrame) -> pd.DataFrame:
    """
    Identify long weekends and bridge-leave opportunities for 2022-2024.

    Rules:
      1. Standard weekends (Sat + Sun) — always present.
      2. Official holidays on Monday → 3-day weekend (Sat + Sun + Mon).
      3. Official holidays on Friday  → 3-day weekend (Fri + Sat + Sun).
      4. Official holidays on Thursday → potential 4-day weekend with Fri bridge leave.
         (Bridge leave is NOT an official holiday — clearly marked.)
      5. Official holidays on Tuesday  → potential 4-day weekend with Mon bridge leave.
      6. Multi-day festival clusters   — consecutive holidays / festival days.
    """
    rows = []

    # Build a lookup of official holidays by date
    official_holidays = festival_df[festival_df["official_holiday_flag"] == True].copy()
    holiday_dates: dict[date, str] = {}
    for _, row in official_holidays.iterrows():
        d = row["event_date"].date()
        name = row["event_name"]
        if d in holiday_dates:
            holiday_dates[d] += " / " + name
        else:
            holiday_dates[d] = name

    # Also index by expanded date ranges for multi-day festivals
    festival_date_ranges: list[tuple[date, date, str]] = []
    for _, row in festival_df.iterrows():
        s = row["start_date"].date()
        e = row["end_date"].date()
        if e > s:
            festival_date_ranges.append((s, e, row["event_name"]))

    # --- Standard weekends 2022-2024 ---
    for year in [2022, 2023, 2024]:
        d = date(year, 1, 1)
        while d <= date(year, 12, 31):
            if d.weekday() == 5:  # Saturday
                sunday = d + timedelta(days=1)
                rows.append({
                    "period_type":           "Standard Weekend",
                    "start_date":            d.isoformat(),
                    "end_date":              sunday.isoformat(),
                    "duration_days":         2,
                    "holiday_names":         "",
                    "is_official_holiday":   False,
                    "bridge_leave_required": False,
                    "bridge_leave_date":     "",
                    "notes":                 "Regular Sat-Sun weekend",
                })
            d += timedelta(days=1)

    # --- Long weekends formed by official holidays ---
    for h_date, h_name in sorted(holiday_dates.items()):
        weekday = h_date.weekday()   # 0=Mon … 6=Sun

        if weekday == 0:  # Monday
            rows.append({
                "period_type":           "Long Weekend (Mon Holiday)",
                "start_date":            (h_date - timedelta(days=2)).isoformat(),
                "end_date":              h_date.isoformat(),
                "duration_days":         3,
                "holiday_names":         h_name,
                "is_official_holiday":   True,
                "bridge_leave_required": False,
                "bridge_leave_date":     "",
                "notes":                 f"{h_name} on Monday extends weekend to 3 days (Sat–Mon).",
            })

        elif weekday == 4:  # Friday
            rows.append({
                "period_type":           "Long Weekend (Fri Holiday)",
                "start_date":            h_date.isoformat(),
                "end_date":              (h_date + timedelta(days=2)).isoformat(),
                "duration_days":         3,
                "holiday_names":         h_name,
                "is_official_holiday":   True,
                "bridge_leave_required": False,
                "bridge_leave_date":     "",
                "notes":                 f"{h_name} on Friday extends weekend to 3 days (Fri–Sun).",
            })

        elif weekday == 3:  # Thursday → bridge Friday for 4-day weekend
            bridge_date = h_date + timedelta(days=1)
            rows.append({
                "period_type":           "Bridge Leave Opportunity (Thu Holiday)",
                "start_date":            h_date.isoformat(),
                "end_date":              (h_date + timedelta(days=3)).isoformat(),
                "duration_days":         4,
                "holiday_names":         h_name,
                "is_official_holiday":   False,
                "bridge_leave_required": True,
                "bridge_leave_date":     bridge_date.isoformat(),
                "notes":                 (
                    f"⚠ NOT an official holiday. {h_name} on Thursday; taking Fri "
                    f"{bridge_date} as leave creates a 4-day weekend (Thu–Sun)."
                ),
            })

        elif weekday == 1:  # Tuesday → bridge Monday for 4-day weekend
            bridge_date = h_date - timedelta(days=1)
            rows.append({
                "period_type":           "Bridge Leave Opportunity (Tue Holiday)",
                "start_date":            (h_date - timedelta(days=3)).isoformat(),
                "end_date":              h_date.isoformat(),
                "duration_days":         4,
                "holiday_names":         h_name,
                "is_official_holiday":   False,
                "bridge_leave_required": True,
                "bridge_leave_date":     bridge_date.isoformat(),
                "notes":                 (
                    f"⚠ NOT an official holiday. {h_name} on Tuesday; taking Mon "
                    f"{bridge_date} as leave creates a 4-day weekend (Sat–Tue)."
                ),
            })

    # --- Multi-day festival clusters ---
    for s, e, name in festival_date_ranges:
        rows.append({
            "period_type":           "Multi-Day Festival Cluster",
            "start_date":            s.isoformat(),
            "end_date":              e.isoformat(),
            "duration_days":         (e - s).days + 1,
            "holiday_names":         name,
            "is_official_holiday":   False,
            "bridge_leave_required": False,
            "bridge_leave_date":     "",
            "notes":                 (
                f"Multi-day festival period: {name} runs {s} to {e}. "
                "Individual days may or may not be official holidays — check festival_calendar.csv."
            ),
        })

    df = pd.DataFrame(rows)
    df["start_date"] = pd.to_datetime(df["start_date"])
    df["end_date"]   = pd.to_datetime(df["end_date"])
    df = df.sort_values(["start_date", "period_type"]).reset_index(drop=True)
    return df


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    log.info("=" * 60)
    log.info("Festival Calendar Builder — start")

    # 1. Build primary calendar
    log.info("Building festival calendar from verified event data …")
    festival_df = build_festival_calendar()
    log.info(f"  {len(festival_df)} event rows generated")

    # 2. Save raw seed
    raw_path = RAW_FESTIVAL_DIR / "festival_events_raw.csv"
    festival_df.to_csv(raw_path, index=False, encoding="utf-8")
    log.info(f"  Raw calendar saved: {raw_path}")

    # 3. Save processed calendar
    cal_path = PROCESSED_DIR / "festival_calendar.csv"
    festival_df.to_csv(cal_path, index=False, encoding="utf-8")
    log.info(f"  Processed calendar saved: {cal_path}")

    # 4. Build long-weekend calendar
    log.info("Building long-weekend calendar …")
    lw_df = build_long_weekend_calendar(festival_df)
    log.info(f"  {len(lw_df)} period rows generated")

    lw_path = PROCESSED_DIR / "long_weekend_calendar.csv"
    lw_df.to_csv(lw_path, index=False, encoding="utf-8")
    log.info(f"  Long-weekend calendar saved: {lw_path}")

    # 5. Summary
    n_official  = festival_df["official_holiday_flag"].sum()
    n_festival  = len(festival_df[festival_df["event_type"] == "Festival"])
    n_public    = len(festival_df[festival_df["event_type"] == "Public Holiday"])
    n_multiday  = len(festival_df[festival_df["duration_days"] > 1])
    n_longwknd  = len(lw_df[lw_df["period_type"].str.startswith("Long Weekend")])
    n_bridge    = len(lw_df[lw_df["bridge_leave_required"] == True])
    n_cluster   = len(lw_df[lw_df["period_type"] == "Multi-Day Festival Cluster"])

    print("\n" + "=" * 60)
    print("FESTIVAL CALENDAR BUILD — SUMMARY")
    print("=" * 60)
    print(f"Total event rows       : {len(festival_df)}")
    print(f"  Official holidays    : {n_official}")
    print(f"  Festival events      : {n_festival}")
    print(f"  Public holidays      : {n_public}")
    print(f"  Multi-day festivals  : {n_multiday}")
    print()
    print(f"Long-weekend periods   : {n_longwknd}")
    print(f"Bridge leave opps.     : {n_bridge}  (⚠ NOT official holidays)")
    print(f"Multi-day clusters     : {n_cluster}")
    print()
    print(f"Outputs:")
    print(f"  {cal_path}")
    print(f"  {lw_path}")
    print(f"  {raw_path}")
    print(f"  Log: {LOG_PATH}")

    # Highlight notable coincidences
    print("\nNotable date coincidences in dataset:")
    for _, row in festival_df.iterrows():
        if "coincides" in str(row["notes"]).lower() or "NOTE" in str(row["notes"]):
            print(f"  ⚠  {row['event_date'].date()} — {row['event_name']}: {row['notes']}")

    print("=" * 60 + "\n")
    log.info("Festival Calendar Builder — complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())
