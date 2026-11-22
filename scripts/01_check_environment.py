#!/usr/bin/env python3
"""
01_check_environment.py
-----------------------
Pre-flight environment check for the Bengaluru Festival Demand project.

Checks performed
~~~~~~~~~~~~~~~~
1.  Python version  (>= 3.8)
2.  Required third-party packages are importable
3.  MySQL connectivity using credentials in .env
4.  Required directory structure exists (creates missing dirs)
5.  Google Trends CSV files present in data/raw/google_trends/

Exit codes
~~~~~~~~~~
0 — all checks passed
1 — one or more critical checks failed

Usage
~~~~~
    python scripts/01_check_environment.py
    python scripts/01_check_environment.py --env-file /path/to/.env
"""

import argparse
import importlib
import logging
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Bootstrap: load .env BEFORE importing anything that reads env-vars
# ---------------------------------------------------------------------------
# Resolve project root (this script lives in <root>/scripts/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(PROJECT_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "scripts"))


def _bootstrap_dotenv(env_file: Path) -> None:
    """Load .env silently; warn if python-dotenv is missing."""
    try:
        from dotenv import load_dotenv  # type: ignore
        load_dotenv(dotenv_path=env_file, override=False)
    except ImportError:
        print(
            "[WARN] python-dotenv not installed — cannot load .env file. "
            "Environment variables must be set manually."
        )


# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

def _setup_logging(log_level_str: str) -> logging.Logger:
    level = getattr(logging, log_level_str.upper(), logging.INFO)
    logging.basicConfig(
        format="%(asctime)s  %(levelname)-8s  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        level=level,
    )
    return logging.getLogger("env_check")


# ---------------------------------------------------------------------------
# Individual checks
# ---------------------------------------------------------------------------

REQUIRED_PACKAGES = [
    "pandas",
    "numpy",
    "requests",
    "sqlalchemy",
    "pymysql",
    "dotenv",        # python-dotenv exposes the 'dotenv' namespace
    "tqdm",
    "tenacity",
    "pytz",
]

REQUIRED_DIRS = [
    "data/raw/weather",
    "data/raw/google_trends",
    "data/raw/gdelt",
    "data/raw/festival_calendar",
    "data/staging",
    "data/processed",
    "data/reports",
    "logs",
    "scripts",
]

GOOGLE_TRENDS_EXPECTED_FILES = [
    "trends_shopping.csv",
    "trends_food_gifting.csv",
    "trends_travel.csv",
    "trends_festival_interest.csv",
]


def check_python_version(logger: logging.Logger) -> bool:
    """Return True if Python >= 3.8."""
    major, minor = sys.version_info.major, sys.version_info.minor
    ok = (major, minor) >= (3, 8)
    if ok:
        logger.info("Python version: %d.%d  ✓", major, minor)
    else:
        logger.error(
            "Python %d.%d detected — Python >= 3.8 is required. "
            "Please upgrade your Python installation.",
            major,
            minor,
        )
    return ok


def check_packages(logger: logging.Logger) -> bool:
    """Return True if all required packages are importable."""
    all_ok = True
    for pkg in REQUIRED_PACKAGES:
        try:
            importlib.import_module(pkg)
            logger.info("Package %-20s importable  ✓", pkg)
        except ImportError:
            install_name = "python-dotenv" if pkg == "dotenv" else pkg
            logger.error(
                "Package %-20s NOT FOUND — run: pip install %s",
                pkg,
                install_name,
            )
            all_ok = False
    return all_ok


def check_mysql(logger: logging.Logger) -> bool:
    """Return True if a MySQL connection can be established."""
    import os

    host = os.getenv("MYSQL_HOST", "")
    port_str = os.getenv("MYSQL_PORT", "3306")
    user = os.getenv("MYSQL_USER", "")
    password = os.getenv("MYSQL_PASSWORD", "")
    database = os.getenv("MYSQL_DATABASE", "")

    missing = [
        var
        for var, val in {
            "MYSQL_HOST": host,
            "MYSQL_USER": user,
            "MYSQL_PASSWORD": password,
            "MYSQL_DATABASE": database,
        }.items()
        if not val
    ]
    if missing:
        logger.error(
            "MySQL env vars not set: %s — copy .env.example to .env and fill in values.",
            ", ".join(missing),
        )
        return False

    try:
        port = int(port_str)
    except ValueError:
        logger.error("MYSQL_PORT='%s' is not a valid integer.", port_str)
        return False

    try:
        import sqlalchemy  # noqa: F401 — already checked above
        from sqlalchemy import create_engine, text

        # Connect to MySQL server first to ensure database exists
        base_url = (
            f"mysql+pymysql://{user}:{password}@{host}:{port}/"
            "?connect_timeout=5"
        )
        base_engine = create_engine(base_url)
        with base_engine.connect() as conn:
            conn.execute(text(f"CREATE DATABASE IF NOT EXISTS `{database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"))
            conn.commit()
        base_engine.dispose()

        url = (
            f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}"
            "?connect_timeout=5"
        )
        engine = create_engine(url, pool_pre_ping=True)
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1")).scalar()
        if result == 1:
            logger.info(
                "MySQL connection: %s@%s:%s/%s  ✓", user, host, port, database
            )
            return True
        else:
            logger.error("MySQL connection returned unexpected result: %s", result)
            return False
    except Exception as exc:  # noqa: BLE001
        logger.error(
            "MySQL connection FAILED: %s\n"
            "  → Check MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE in .env\n"
            "  → Ensure the MySQL server is running and the database exists.",
            exc,
        )
        return False


def check_directories(logger: logging.Logger, data_dir_override: str | None) -> bool:
    """Create any missing required directories. Always returns True."""
    import os

    base = Path(data_dir_override) if data_dir_override else PROJECT_ROOT

    for rel in REQUIRED_DIRS:
        target = (base / rel) if not Path(rel).is_absolute() else Path(rel)
        # For dirs not starting with 'data' or 'logs', anchor at project root
        if rel in ("logs", "scripts") or rel.startswith("data"):
            target = PROJECT_ROOT / rel

        if target.exists():
            logger.info("Directory %-45s exists  ✓", str(target))
        else:
            target.mkdir(parents=True, exist_ok=True)
            logger.info("Directory %-45s CREATED  ✓", str(target))

    return True


def check_google_trends(logger: logging.Logger) -> bool:
    """
    Check for Google Trends CSV files in data/raw/google_trends/.
    Returns True (non-critical) but logs a warning if any are missing.
    """
    trends_dir = PROJECT_ROOT / "data" / "raw" / "google_trends"
    found = list(trends_dir.glob("*.csv")) if trends_dir.exists() else []
    found_names = {f.name for f in found}

    all_present = True
    for expected in GOOGLE_TRENDS_EXPECTED_FILES:
        if expected in found_names:
            logger.info("Google Trends file  %-40s found  ✓", expected)
        else:
            logger.warning(
                "Google Trends file  %-40s MISSING\n"
                "  → Download manually from https://trends.google.com/trends/ "
                "and save to %s",
                expected,
                trends_dir,
            )
            all_present = False

    # Check for any unexpected CSVs (bonus files are fine — just report them)
    extra = found_names - set(GOOGLE_TRENDS_EXPECTED_FILES)
    for name in sorted(extra):
        logger.info("Google Trends file  %-40s found (extra)  ✓", name)

    if not found:
        logger.warning(
            "No Google Trends CSV files found in %s\n"
            "  → This check is non-critical; script 04_process_google_trends.py "
            "will generate a download checklist.",
            trends_dir,
        )

    return all_present


if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ---------------------------------------------------------------------------
# Summary printer
# ---------------------------------------------------------------------------

def _separator(char: str = "-", width: int = 60) -> str:
    return char * width


def print_summary(results: dict[str, tuple[bool, bool]]) -> None:
    """
    Print a formatted PASS / FAIL summary table.

    results: {label: (passed, is_critical)}
    """
    print()
    print(_separator("="))
    print("  ENVIRONMENT CHECK SUMMARY")
    print(_separator("="))

    any_critical_fail = False
    any_warning = False

    for label, (passed, critical) in results.items():
        if passed:
            status = "PASS [OK]"
        elif critical:
            status = "FAIL [CRITICAL]"
            any_critical_fail = True
        else:
            status = "WARN [non-critical]"
            any_warning = True

        print(f"  {status:<22}  {label}")

    print(_separator("-"))

    if any_critical_fail:
        print("  OVERALL: [X] FAILED - fix the CRITICAL issues above and re-run.")
    elif any_warning:
        print("  OVERALL: [!] PASSED WITH WARNINGS - review warnings above.")
    else:
        print("  OVERALL: [OK] ALL CHECKS PASSED")

    print(_separator("="))
    print()



# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Pre-flight environment check for Bengaluru Festival Demand project."
    )
    parser.add_argument(
        "--env-file",
        default=str(PROJECT_ROOT / ".env"),
        help="Path to .env file (default: <project_root>/.env)",
    )
    parser.add_argument(
        "--log-level",
        default=None,
        help="Override LOG_LEVEL from .env (DEBUG|INFO|WARNING|ERROR)",
    )
    parser.add_argument(
        "--skip-mysql",
        action="store_true",
        help="Skip the MySQL connectivity check (useful in CI without a DB).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    env_path = Path(args.env_file)
    _bootstrap_dotenv(env_path)

    import os

    log_level = args.log_level or os.getenv("LOG_LEVEL", "INFO")
    logger = _setup_logging(log_level)

    logger.info("Project root : %s", PROJECT_ROOT)
    logger.info(".env file    : %s%s", env_path, "" if env_path.exists() else "  (not found)")
    logger.info("")

    # -------------------------------------------------------------------
    # Run checks
    # -------------------------------------------------------------------
    results: dict[str, tuple[bool, bool]] = {}  # label -> (passed, is_critical)

    # 1. Python version — critical
    logger.info("── Check 1/5: Python version ─────────────────────────────")
    py_ok = check_python_version(logger)
    results["Python >= 3.8"] = (py_ok, True)
    if not py_ok:
        # Cannot reliably continue
        print_summary(results)
        sys.exit(1)

    # 2. Packages — critical
    logger.info("")
    logger.info("── Check 2/5: Required packages ──────────────────────────")
    pkg_ok = check_packages(logger)
    results["Required packages importable"] = (pkg_ok, True)

    # 3. Directory structure — always succeeds (creates dirs)
    logger.info("")
    logger.info("── Check 3/5: Directory structure ────────────────────────")
    data_dir = os.getenv("DATA_DIR", None)
    dir_ok = check_directories(logger, data_dir)
    results["Directory structure"] = (dir_ok, False)

    # 4. MySQL — critical (unless skipped)
    logger.info("")
    logger.info("── Check 4/5: MySQL connectivity ─────────────────────────")
    if args.skip_mysql:
        logger.info("MySQL check SKIPPED (--skip-mysql flag set).")
        results["MySQL connectivity"] = (True, False)
        mysql_ok = True
    else:
        mysql_ok = check_mysql(logger)
        results["MySQL connectivity"] = (mysql_ok, True)

    # 5. Google Trends files — non-critical warning
    logger.info("")
    logger.info("── Check 5/5: Google Trends CSV files ────────────────────")
    trends_ok = check_google_trends(logger)
    results["Google Trends CSV files present"] = (trends_ok, False)

    # -------------------------------------------------------------------
    # Summary
    # -------------------------------------------------------------------
    print_summary(results)

    critical_failures = [
        label
        for label, (passed, critical) in results.items()
        if critical and not passed
    ]
    if critical_failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
