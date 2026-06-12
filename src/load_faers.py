"""
load_faers.py
=============
Download and load FAERS ASCII quarterly files into PostgreSQL (faers_glp1).

Usage:
    python src/load_faers.py --quarters 2021Q1 2021Q2 ... 2024Q4
    python src/load_faers.py --all          # loads Q1 2021 – Q4 2024
    python src/load_faers.py --quarter 2024Q3  # single quarter

Assumptions:
    - FAERS ASCII zips follow the FDA naming convention:
        faers_ascii_YYYYQX.zip   (e.g., faers_ascii_2021q1.zip)
    - After unzipping, files are named DEMO24Q1.txt, DRUG24Q1.txt, etc.
      (older quarters use different case; the loader handles both)
    - Raw files are stored in  data/raw/YYYYQX/
    - The database connection string is read from the environment variable
      DATABASE_URL (override via --db-url).
    - Pipe-delimited ($) ASCII files; header row present.
    - All columns loaded as TEXT to raw_* tables without transformation.

Environment variables (or .env):
    DATABASE_URL  postgresql://faers_user:faers_pass@localhost:5432/faers_glp1
"""

from __future__ import annotations

import argparse
import os
import sys
import zipfile
import csv
import io
import logging
from pathlib import Path
from itertools import product

import psycopg2
import psycopg2.extras
import requests
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = REPO_ROOT / "data" / "raw"

# FAERS ASCII download base URL (FDA public server)
FAERS_BASE_URL = "https://fis.fda.gov/content/Exports/faers_ascii_{year}q{q}.zip"

# Table → file-name prefix mapping
TABLE_FILE_MAP = {
    "raw_demo": ["DEMO", "demo"],
    "raw_drug": ["DRUG", "drug"],
    "raw_reac": ["REAC", "reac"],
    "raw_indi": ["INDI", "indi"],
    "raw_outc": ["OUTC", "outc"],
    "raw_ther": ["THER", "ther"],
}

# Minimum columns expected per table (used for basic QA on load)
REQUIRED_COLUMNS = {
    "raw_demo": {"primaryid", "caseid", "sex", "fda_dt"},
    "raw_drug": {"primaryid", "caseid", "drugname", "role_cod"},
    "raw_reac": {"primaryid", "caseid", "pt"},
}


def quarter_range(start: str, end: str):
    """Yield quarter strings between start and end inclusive (e.g., '2021Q1')."""
    years = range(int(start[:4]), int(end[:4]) + 1)
    quarters = range(1, 5)
    for y, q in product(years, quarters):
        label = f"{y}Q{q}"
        if label < start or label > end:
            continue
        yield label


def download_quarter(quarter: str, dest_dir: Path) -> Path:
    """Download FAERS ASCII zip for a given quarter into dest_dir."""
    year = quarter[:4]
    q = quarter[-1]
    url = FAERS_BASE_URL.format(year=year, q=q)
    zip_path = dest_dir / f"faers_ascii_{year}q{q}.zip"

    if zip_path.exists():
        log.info(f"  ZIP already present: {zip_path.name} — skipping download")
        return zip_path

    log.info(f"  Downloading {url}")
    resp = requests.get(url, timeout=180, stream=True)
    resp.raise_for_status()
    with open(zip_path, "wb") as fh:
        for chunk in resp.iter_content(chunk_size=1024 * 256):
            fh.write(chunk)
    log.info(f"  Saved {zip_path.name} ({zip_path.stat().st_size / 1e6:.1f} MB)")
    return zip_path


def find_file_in_zip(zf: zipfile.ZipFile, prefixes: list[str]) -> str | None:
    """Return the first zip member whose name starts with one of the prefixes (case-insensitive)."""
    for name in zf.namelist():
        basename = Path(name).name.upper()
        for prefix in prefixes:
            if basename.startswith(prefix.upper()) and basename.endswith(".TXT"):
                return name
    return None


def load_file_to_db(conn, table: str, text_content: str, quarter: str) -> int:
    """Parse a FAERS pipe-delimited file and insert rows into the given table."""
    reader = csv.DictReader(io.StringIO(text_content), delimiter="$")
    headers = [h.strip().lower() for h in reader.fieldnames or []]

    # Check required columns
    if table in REQUIRED_COLUMNS:
        missing = REQUIRED_COLUMNS[table] - set(headers)
        if missing:
            log.warning(f"    [{table}] Missing expected columns: {missing}")

    # Build INSERT
    cols = ["quarter"] + headers
    placeholders = ", ".join(["%s"] * len(cols))
    sql = f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({placeholders}) ON CONFLICT DO NOTHING"

    rows = []
    for row in reader:
        values = [quarter] + [row.get(h, "").strip() or None for h in headers]
        rows.append(values)

    with conn.cursor() as cur:
        psycopg2.extras.execute_batch(cur, sql, rows, page_size=5000)
    conn.commit()
    log.info(f"    [{table}] Inserted {len(rows):,} rows for {quarter}")
    return len(rows)


def load_quarter(conn, quarter: str, quarter_dir: Path) -> dict:
    """Load all FAERS tables for one quarter. Returns row counts per table."""
    counts = {}
    zip_files = list(quarter_dir.glob("*.zip"))
    if not zip_files:
        log.error(f"  No ZIP found in {quarter_dir}")
        return counts

    with zipfile.ZipFile(zip_files[0], "r") as zf:
        for table, prefixes in TABLE_FILE_MAP.items():
            member = find_file_in_zip(zf, prefixes)
            if member is None:
                log.warning(f"  [{table}] File not found in ZIP for {quarter}")
                continue
            log.info(f"  Reading {member} → {table}")
            raw_bytes = zf.read(member)
            # FAERS files are Latin-1 encoded
            text = raw_bytes.decode("latin-1", errors="replace")
            n = load_file_to_db(conn, table, text, quarter)
            counts[table] = n

    return counts


def write_qa_summary(counts_by_quarter: dict, out_path: Path):
    """Write a CSV QA summary of row counts per quarter and table."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    import csv as _csv
    tables = sorted({t for q in counts_by_quarter.values() for t in q})
    with open(out_path, "w", newline="") as f:
        writer = _csv.writer(f)
        writer.writerow(["quarter"] + tables)
        for quarter, counts in sorted(counts_by_quarter.items()):
            writer.writerow([quarter] + [counts.get(t, 0) for t in tables])
    log.info(f"QA summary written to {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Load FAERS ASCII data into PostgreSQL")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true", help="Load Q1 2021 – Q4 2024")
    group.add_argument("--quarter", type=str, help="Single quarter, e.g. 2022Q3")
    group.add_argument("--quarters", nargs="+", help="Explicit list of quarters")
    parser.add_argument("--db-url", default=os.getenv("DATABASE_URL"), help="PostgreSQL connection URL")
    parser.add_argument("--skip-download", action="store_true", help="Skip download; use existing ZIPs")
    args = parser.parse_args()

    if not args.db_url:
        sys.exit("ERROR: DATABASE_URL not set. Export it or pass --db-url.")

    if args.all:
        quarters = list(quarter_range("2021Q1", "2024Q4"))
    elif args.quarter:
        quarters = [args.quarter]
    else:
        quarters = args.quarters

    log.info(f"Quarters to process: {quarters}")
    conn = psycopg2.connect(args.db_url)

    counts_by_quarter = {}
    for q in quarters:
        log.info(f"=== Processing {q} ===")
        qdir = RAW_DIR / q
        qdir.mkdir(parents=True, exist_ok=True)

        if not args.skip_download:
            try:
                download_quarter(q, qdir)
            except Exception as exc:
                log.error(f"  Download failed for {q}: {exc}")
                continue

        counts = load_quarter(conn, q, qdir)
        counts_by_quarter[q] = counts

    conn.close()
    write_qa_summary(counts_by_quarter, REPO_ROOT / "qa" / "load_row_counts.csv")
    log.info("Done.")


if __name__ == "__main__":
    main()
