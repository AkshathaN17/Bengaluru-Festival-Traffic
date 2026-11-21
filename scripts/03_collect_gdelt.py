"""
03_collect_gdelt.py
====================
Collects festival/demand-related article metadata for Bengaluru from the
GDELT DOC API v2 (https://api.gdeltproject.org/api/v2/doc/doc).

NOTE: Only article *metadata* (title, URL, domain, date) is collected.
      Article text is NOT available through this API and is NEVER fabricated.

Fallback: If the DOC API consistently fails (all queries return non-200 or
          malformed responses), the script falls back to Google News RSS feeds,
          which provide the same metadata fields (title, URL, published_at).
          Fallback data is clearly tagged source="GOOGLE_NEWS_RSS".

Usage:
    python scripts/03_collect_gdelt.py [--force-refresh] [--queries Q1 Q2 ...]

Arguments:
    --force-refresh   Ignore cache; re-fetch all queries from the API.
    --queries         Override the default query list (space-separated strings).
    --start-date      Override start date (YYYYMMDD, default: 3 months ago).
    --end-date        Override end date (YYYYMMDD, default: today).
"""

import argparse
import json
import logging
import re
import time
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import feedparser  # type: ignore
except ImportError:
    feedparser = None  # Handled in fetch_google_news_rss_fallback
import pandas as pd
import requests
from tenacity import (
    RetryError,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_fixed,
)

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "gdelt"
STAGING_DIR = PROJECT_ROOT / "data" / "staging"
LOG_DIR = PROJECT_ROOT / "logs"

for _d in (RAW_DIR, STAGING_DIR, LOG_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "gdelt_collection.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("gdelt_collector")

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
GDELT_DOC_API = "https://api.gdeltproject.org/api/v2/doc/doc"
REQUEST_TIMEOUT = 30          # seconds
RETRY_ATTEMPTS = 3
RETRY_WAIT_SECONDS = 30
SLEEP_BETWEEN_REQUESTS = 2    # seconds
SLEEP_BETWEEN_GROUPS = 5      # seconds
MAX_RECORDS = 250

# Queries — both Bengaluru and Bangalore spellings are intentional.
DEFAULT_QUERIES: List[str] = [
    "Bengaluru Diwali shopping",
    "Bangalore Diwali traffic",
    "Bengaluru Ganesh Chaturthi",
    "Bengaluru Durga Puja",
    "Bengaluru Dasara",
    "Bengaluru festival travel",
    "Bengaluru holiday travel",
    "Bengaluru long weekend",
    "Bengaluru market festival",
    "Bengaluru traffic festival",
    "Bengaluru restaurant festival",
    "Bangalore traffic",
    "Karnataka festival travel",
    "Bengaluru Ugadi",
    "Bengaluru Sankranti",
    "Bangalore Diwali",
]

# Map query keywords → canonical festival name
QUERY_TO_FESTIVAL: Dict[str, str] = {
    "diwali shopping":        "Diwali",
    "diwali traffic":         "Diwali",
    "bangalore diwali":       "Diwali",
    "ganesh chaturthi":       "Ganesh Chaturthi",
    "durga puja":             "Durga Puja / Navratri",
    "dasara":                 "Dasara / Dussehra",
    "festival travel":        "General Festival",
    "holiday travel":         "General Holiday",
    "long weekend":           "Long Weekend",
    "market festival":        "General Festival",
    "traffic festival":       "General Festival",
    "restaurant festival":    "General Festival",
    "bangalore traffic":      "General Traffic",
    "karnataka festival":     "General Festival",
    "ugadi":                  "Ugadi",
    "sankranti":              "Makar Sankranti",
}

TOPIC_MAP: Dict[str, str] = {
    "shopping":    "Retail / Shopping",
    "traffic":     "Traffic / Transport",
    "travel":      "Travel / Tourism",
    "restaurant":  "Food & Beverage",
    "market":      "Retail / Shopping",
    "festival":    "Festival / Cultural",
    "holiday":     "Tourism / Holiday",
    "weekend":     "Tourism / Holiday",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def slugify(text: str) -> str:
    """Convert a query string to a safe filesystem slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "_", text)
    return text[:80]


def _festival_from_query(query: str) -> str:
    q_lower = query.lower()
    for key, val in QUERY_TO_FESTIVAL.items():
        if key in q_lower:
            return val
    return "General"


def _topic_from_query(query: str) -> str:
    q_lower = query.lower()
    for key, val in TOPIC_MAP.items():
        if key in q_lower:
            return val
    return "General"


def _parse_gdelt_date(raw: Optional[str]) -> Optional[str]:
    """
    Parse GDELT date strings.
    GDELT typically uses 'YYYYMMDDHHmmss' or 'YYYY-MM-DD HH:MM:SS'.
    Returns ISO-8601 string or None.
    """
    if not raw:
        return None
    raw = str(raw).strip()
    # Try compact format: 20231112143000
    for fmt in ("%Y%m%d%H%M%S", "%Y%m%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            dt = datetime.strptime(raw[:len(fmt.replace("%", "XX").replace("X", "00"))], fmt)
            # rough length check
            dt = datetime.strptime(raw[: 14 if len(raw) >= 14 else 8], "%Y%m%d%H%M%S" if len(raw) >= 14 else "%Y%m%d")
            return dt.isoformat()
        except (ValueError, Exception):
            pass
    # Fallback: try pandas
    try:
        return pd.to_datetime(raw).isoformat()
    except Exception:
        return None


def _parse_gdelt_date_v2(raw: Optional[str]) -> Optional[str]:
    """Robust GDELT date parser."""
    if not raw:
        return None
    s = str(raw).strip()
    # 14-digit compact
    if re.match(r"^\d{14}$", s):
        try:
            return datetime.strptime(s, "%Y%m%d%H%M%S").isoformat()
        except ValueError:
            pass
    # 8-digit compact
    if re.match(r"^\d{8}$", s):
        try:
            return datetime.strptime(s, "%Y%m%d").isoformat()
        except ValueError:
            pass
    # ISO-like
    try:
        return pd.to_datetime(s).isoformat()
    except Exception:
        return None


def _extract_domain(url: str) -> str:
    """Extract domain from URL without external dependencies."""
    try:
        # Strip protocol
        u = re.sub(r"^https?://", "", url)
        domain = u.split("/")[0].split("?")[0]
        # Remove port
        domain = domain.split(":")[0]
        # Remove leading www.
        domain = re.sub(r"^www\.", "", domain)
        return domain.lower()
    except Exception:
        return ""


def _build_date_range(start_date: str, end_date: str) -> Tuple[str, str]:
    """
    Return (startdatetime, enddatetime) in GDELT format: YYYYMMDDHHmmss.
    """
    sd = datetime.strptime(start_date, "%Y%m%d")
    ed = datetime.strptime(end_date, "%Y%m%d")
    return sd.strftime("%Y%m%d%H%M%S"), ed.strftime("%Y%m%d%H%M%S")


# ---------------------------------------------------------------------------
# GDELT DOC API
# ---------------------------------------------------------------------------

@retry(
    retry=retry_if_exception_type((requests.Timeout, requests.ConnectionError)),
    stop=stop_after_attempt(RETRY_ATTEMPTS),
    wait=wait_fixed(RETRY_WAIT_SECONDS),
    reraise=True,
)
def _fetch_gdelt(params: Dict[str, Any]) -> requests.Response:
    """Raw HTTP GET to GDELT DOC API with tenacity retries."""
    return requests.get(GDELT_DOC_API, params=params, timeout=REQUEST_TIMEOUT)


def fetch_gdelt_query(
    query: str,
    start_dt: str,
    end_dt: str,
) -> Tuple[Optional[List[Dict]], Optional[str]]:
    """
    Fetch article list for a single query from the GDELT DOC API.

    Returns (articles_list, error_message).
    articles_list is None on failure; error_message is None on success.
    """
    params = {
        "query":          query,
        "mode":           "artlist",
        "format":         "json",
        "maxrecords":     MAX_RECORDS,
        "sort":           "DateDesc",
        "STARTDATETIME":  start_dt,
        "ENDDATETIME":    end_dt,
    }

    try:
        resp = _fetch_gdelt(params)
    except RetryError as exc:
        msg = f"RetryError after {RETRY_ATTEMPTS} attempts: {exc}"
        logger.error(msg)
        return None, msg
    except requests.RequestException as exc:
        msg = f"RequestException: {exc}"
        logger.error(msg)
        return None, msg

    if resp.status_code != 200:
        msg = f"HTTP {resp.status_code} for query '{query}'"
        logger.error(msg)
        return None, msg

    try:
        data = resp.json()
    except json.JSONDecodeError as exc:
        msg = f"JSON decode error for query '{query}': {exc}"
        logger.error(msg)
        return None, msg

    # GDELT DOC API returns {"articles": [...]} or {"artlist": [...]}
    articles = data.get("articles") or data.get("artlist") or []
    if not isinstance(articles, list):
        msg = f"Unexpected JSON structure for query '{query}': keys={list(data.keys())}"
        logger.warning(msg)
        return [], msg

    return articles, None


# ---------------------------------------------------------------------------
# Google News RSS Fallback
# ---------------------------------------------------------------------------

def fetch_google_news_rss(query: str) -> Tuple[List[Dict], Optional[str]]:
    """
    Fallback: query Google News RSS when GDELT DOC API is unavailable.

    NOTE: Google News RSS provides only metadata (title, URL, published_at).
          No article text is available. Data tagged source='GOOGLE_NEWS_RSS'.
    """
    encoded = requests.utils.quote(query)
    rss_url = f"https://news.google.com/rss/search?q={encoded}&hl=en-IN&gl=IN&ceid=IN:en"
    logger.info(f"[FALLBACK] Fetching Google News RSS: {rss_url}")

    try:
        if feedparser is not None:
            feed = feedparser.parse(rss_url)
            articles = []
            for entry in feed.entries:
                articles.append({
                    "url":          entry.get("link", ""),
                    "title":        entry.get("title", ""),
                    "seendate":     entry.get("published", ""),
                    "domain":       _extract_domain(entry.get("link", "")),
                    "language":     "en",
                    "_source_tag":  "GOOGLE_NEWS_RSS",
                })
            return articles, None
        else:
            resp = requests.get(rss_url, timeout=15)
            if resp.status_code != 200:
                return [], f"HTTP {resp.status_code}"
            root = ET.fromstring(resp.content)
            articles = []
            for item in root.findall(".//item"):
                link = item.findtext("link") or ""
                title = item.findtext("title") or ""
                pub_date = item.findtext("pubDate") or ""
                articles.append({
                    "url":          link,
                    "title":        title,
                    "seendate":     pub_date,
                    "domain":       _extract_domain(link),
                    "language":     "en",
                    "_source_tag":  "GOOGLE_NEWS_RSS",
                })
            return articles, None
    except Exception as exc:
        return [], f"RSS error: {exc}"


# ---------------------------------------------------------------------------
# Flattening
# ---------------------------------------------------------------------------

def flatten_articles(
    articles: List[Dict],
    query: str,
    source_tag: str = "GDELT_DOC_API",
) -> List[Dict]:
    """
    Convert raw GDELT (or fallback RSS) article dicts to standardised flat rows.

    Fields produced:
        article_id, title, url, domain, published_at, observed_at,
        query_keyword, festival_name, topic, language, collected_at, source
    """
    festival = _festival_from_query(query)
    topic    = _topic_from_query(query)
    now_iso  = datetime.now(timezone.utc).isoformat()
    rows = []

    for art in articles:
        url   = art.get("url", "").strip()
        title = art.get("title", "").strip()

        if not url:
            continue  # skip articles without a URL

        # Date: prefer seendate, fall back to dateadded or published
        raw_date = (
            art.get("seendate")
            or art.get("dateadded")
            or art.get("published")
            or ""
        )
        published_at = _parse_gdelt_date_v2(raw_date)

        domain   = art.get("domain", "") or _extract_domain(url)
        language = art.get("language", art.get("lang", "")) or "unknown"

        rows.append({
            "article_id":    str(uuid.uuid4()),
            "title":         title,
            "url":           url,
            "domain":        domain,
            "published_at":  published_at,
            "observed_at":   raw_date,
            "query_keyword": query,
            "festival_name": festival,
            "topic":         topic,
            "language":      language,
            "collected_at":  now_iso,
            "source":        art.get("_source_tag", source_tag),
        })

    return rows


# ---------------------------------------------------------------------------
# Cache helpers
# ---------------------------------------------------------------------------

def cache_path(slug: str) -> Path:
    return RAW_DIR / f"gdelt_{slug}.json"


def load_cache(slug: str) -> Optional[List[Dict]]:
    p = cache_path(slug)
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, list):
                logger.info(f"[CACHE HIT] {p.name} ({len(data)} articles)")
                return data
        except json.JSONDecodeError:
            logger.warning(f"[CACHE CORRUPT] {p.name} — will re-fetch")
    return None


def save_cache(slug: str, articles: List[Dict]) -> None:
    p = cache_path(slug)
    p.write_text(json.dumps(articles, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.debug(f"[CACHE SAVED] {p.name}")


# ---------------------------------------------------------------------------
# Main collection loop
# ---------------------------------------------------------------------------

def run_collection(
    queries: List[str],
    start_date: str,
    end_date: str,
    force_refresh: bool = False,
) -> Tuple[List[Dict], Dict]:
    """
    Run the full collection loop.

    Returns:
        all_rows   — list of flat article dicts (pre-dedup)
        log_data   — per-query collection log
    """
    start_dt, end_dt = _build_date_range(start_date, end_date)
    logger.info(
        f"Collection window: {start_dt} → {end_dt}  |  "
        f"{len(queries)} queries  |  force_refresh={force_refresh}"
    )

    collection_log: Dict[str, Any] = {}
    all_rows: List[Dict] = []

    # Track whether the primary API appears to be functioning at all
    consecutive_api_failures = 0
    USE_FALLBACK = False

    for i, query in enumerate(queries):
        slug = slugify(query)
        log_entry: Dict[str, Any] = {
            "query":        query,
            "slug":         slug,
            "timestamp":    datetime.now(timezone.utc).isoformat(),
            "source":       None,
            "articles_raw": 0,
            "error":        None,
            "cached":       False,
        }

        # --- Cache check ---
        cached_articles = None if force_refresh else load_cache(slug)
        if cached_articles is not None:
            log_entry["cached"] = True
            log_entry["source"] = "CACHE"
            log_entry["articles_raw"] = len(cached_articles)
            rows = flatten_articles(cached_articles, query)
            all_rows.extend(rows)
            collection_log[slug] = log_entry
            logger.info(f"[{i+1}/{len(queries)}] '{query}' — {len(rows)} rows (cached)")
            time.sleep(SLEEP_BETWEEN_REQUESTS)
            continue

        # --- Primary API ---
        articles = None
        error_msg = None

        if not USE_FALLBACK:
            logger.info(f"[{i+1}/{len(queries)}] Querying GDELT DOC API: '{query}'")
            articles, error_msg = fetch_gdelt_query(query, start_dt, end_dt)

            if error_msg:
                consecutive_api_failures += 1
                logger.warning(
                    f"  API failure #{consecutive_api_failures}: {error_msg}"
                )
                if consecutive_api_failures >= 3:
                    logger.warning(
                        "  3 consecutive API failures — switching to Google News RSS fallback "
                        "for remaining queries. Fallback data tagged source='GOOGLE_NEWS_RSS'."
                    )
                    USE_FALLBACK = True
            else:
                consecutive_api_failures = 0

        # --- Fallback ---
        if USE_FALLBACK or (articles is None and error_msg):
            logger.info(f"  [FALLBACK] Google News RSS for '{query}'")
            articles, fb_err = fetch_google_news_rss(query)
            if fb_err:
                log_entry["error"] = f"primary={error_msg}; fallback={fb_err}"
                collection_log[slug] = log_entry
                logger.error(f"  Both primary and fallback failed for '{query}'")
                time.sleep(SLEEP_BETWEEN_REQUESTS)
                continue
            log_entry["source"] = "GOOGLE_NEWS_RSS"
            error_msg = None  # fallback succeeded
        else:
            log_entry["source"] = "GDELT_DOC_API"

        log_entry["articles_raw"] = len(articles) if articles else 0
        log_entry["error"] = error_msg

        # Save raw cache
        if articles:
            save_cache(slug, articles)

        rows = flatten_articles(
            articles or [],
            query,
            source_tag=log_entry["source"] or "GDELT_DOC_API",
        )
        all_rows.extend(rows)
        collection_log[slug] = log_entry

        logger.info(
            f"  → {len(articles or [])} raw articles, "
            f"{len(rows)} rows, source={log_entry['source']}"
        )

        # Rate limiting: extra pause between logical groups (every 4 queries)
        time.sleep(SLEEP_BETWEEN_GROUPS if (i + 1) % 4 == 0 else SLEEP_BETWEEN_REQUESTS)

    return all_rows, collection_log


# ---------------------------------------------------------------------------
# Deduplication & output
# ---------------------------------------------------------------------------

def deduplicate(rows: List[Dict]) -> pd.DataFrame:
    """Deduplicate by URL — keep the first occurrence (DateDesc order)."""
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    before = len(df)
    df = df.drop_duplicates(subset=["url"], keep="first").reset_index(drop=True)
    logger.info(f"Deduplication: {before} → {len(df)} rows ({before - len(df)} dupes removed)")
    return df


def save_outputs(df: pd.DataFrame, collection_log: Dict, queries: List[str]) -> None:
    """Write CSV, collection log JSON, and metadata JSON."""
    # Flattened CSV
    out_csv = STAGING_DIR / "gdelt_articles.csv"
    df.to_csv(out_csv, index=False, encoding="utf-8")
    logger.info(f"Saved: {out_csv}  ({len(df)} rows)")

    # Collection log
    log_path = RAW_DIR / "collection_log.json"
    log_path.write_text(
        json.dumps(collection_log, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    logger.info(f"Saved: {log_path}")

    # Metadata
    now_iso = datetime.now(timezone.utc).isoformat()
    published_dates = pd.to_datetime(df["published_at"], errors="coerce").dropna()
    meta = {
        "script":               "03_collect_gdelt.py",
        "source":               "GDELT DOC API v2 / Google News RSS (fallback)",
        "endpoint":             GDELT_DOC_API,
        "api_documentation":    "https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/",
        "content_note":         (
            "METADATA ONLY. This dataset contains article titles, URLs, and publication "
            "dates. Full article text is NOT available through this API and has NOT been "
            "collected or fabricated."
        ),
        "queries":              queries,
        "total_queries":        len(queries),
        "total_articles":       len(df),
        "unique_urls":          int(df["url"].nunique()) if not df.empty else 0,
        "published_at_min":     published_dates.min().isoformat() if not published_dates.empty else None,
        "published_at_max":     published_dates.max().isoformat() if not published_dates.empty else None,
        "failed_queries":       [
            v["query"] for v in collection_log.values()
            if v.get("error") and v.get("articles_raw", 0) == 0
        ],
        "sources_used":         list(df["source"].unique().tolist()) if not df.empty else [],
        "collection_timestamp": now_iso,
        "output_csv":           str(out_csv),
        "max_records_per_query": MAX_RECORDS,
        "rate_limit_sleep_s":   SLEEP_BETWEEN_REQUESTS,
        "retry_attempts":       RETRY_ATTEMPTS,
        "retry_wait_s":         RETRY_WAIT_SECONDS,
    }
    meta_path = RAW_DIR / "metadata.json"
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(f"Saved: {meta_path}")


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------

def print_summary(df: pd.DataFrame, collection_log: Dict, queries: List[str]) -> None:
    total = len(queries)
    failed = [
        v["query"] for v in collection_log.values()
        if v.get("error") and v.get("articles_raw", 0) == 0
    ]
    cached = [v["query"] for v in collection_log.values() if v.get("cached")]
    unique_urls = int(df["url"].nunique()) if not df.empty else 0
    published_dates = pd.to_datetime(df["published_at"], errors="coerce").dropna()

    print("\n" + "=" * 60)
    print("  GDELT Collection Summary")
    print("=" * 60)
    print(f"  Queries run:        {total}")
    print(f"  Queries cached:     {len(cached)}")
    print(f"  Articles collected: {len(df)}")
    print(f"  Unique URLs:        {unique_urls}")
    if not published_dates.empty:
        print(f"  Date range:         {published_dates.min().date()} → {published_dates.max().date()}")
    else:
        print("  Date range:         N/A (no parseable dates)")
    print(f"  Failed queries:     {len(failed)}")
    if failed:
        for q in failed:
            print(f"    ✗  {q}")
    sources = df["source"].value_counts().to_dict() if not df.empty else {}
    if sources:
        print("  Sources used:")
        for src, cnt in sources.items():
            print(f"    {src}: {cnt} articles")
    print("=" * 60)
    print(f"  CSV → data/staging/gdelt_articles.csv")
    print(f"  Log → data/raw/gdelt/collection_log.json")
    print(f"  Meta→ data/raw/gdelt/metadata.json")
    print("=" * 60 + "\n")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    today = datetime.utcnow()
    three_months_ago = today - timedelta(days=90)
    parser = argparse.ArgumentParser(
        description="Collect GDELT article metadata for Bengaluru festival demand analysis."
    )
    parser.add_argument(
        "--force-refresh",
        action="store_true",
        default=False,
        help="Ignore local cache and re-fetch all queries from the API.",
    )
    parser.add_argument(
        "--queries",
        nargs="+",
        default=None,
        help="Override the default query list.",
    )
    parser.add_argument(
        "--start-date",
        default=three_months_ago.strftime("%Y%m%d"),
        help="Start date for GDELT window, format YYYYMMDD (default: 90 days ago).",
    )
    parser.add_argument(
        "--end-date",
        default=today.strftime("%Y%m%d"),
        help="End date for GDELT window, format YYYYMMDD (default: today).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    queries     = args.queries or DEFAULT_QUERIES
    start_date  = args.start_date   # e.g. "20260801"
    end_date    = args.end_date     # e.g. "20261121"

    logger.info("=" * 60)
    logger.info("  Bengaluru Festival Demand — GDELT Collector")
    logger.info("=" * 60)
    logger.info(f"  Queries:     {len(queries)}")
    logger.info(f"  Date range:  {start_date} → {end_date}")
    logger.info(f"  Force fetch: {args.force_refresh}")
    logger.info("=" * 60)

    # Run collection
    all_rows, collection_log = run_collection(
        queries=queries,
        start_date=start_date,
        end_date=end_date,
        force_refresh=args.force_refresh,
    )

    # Deduplicate
    df = deduplicate(all_rows)

    # Save outputs
    save_outputs(df, collection_log, queries)

    # Summary
    print_summary(df, collection_log, queries)


if __name__ == "__main__":
    main()
