"""
harmonize.py
============
Harmonize raw FAERS tables into typed, cleaned intermediate tables.

Steps performed:
    1. DEMO → demo_harmonized
       - Normalize sex to 'F', 'M', or NULL
       - Convert age to years (handles age_cod: YR, MON, WK, DY, HR, DEC)
       - Parse fda_dt and event_dt as DATE
       - Normalize primaryid / caseid to BIGINT

    2. DRUG → drug_harmonized
       - Uppercase drugname
       - Apply GLP-1 drug dictionary (exact match first, then fuzzy)
       - Tag is_glp1, set molecule, retain role_cod

    3. REAC → reac_harmonized
       - Uppercase and trim pt

Usage:
    python src/harmonize.py
    python src/harmonize.py --step demo    # run only demo step
    python src/harmonize.py --step drug
    python src/harmonize.py --step reac

Environment:
    DATABASE_URL  postgresql://faers_user:faers_pass@localhost:5432/faers_glp1
"""

from __future__ import annotations

import argparse
import logging
import os
import re
import sys
from pathlib import Path

import psycopg2
import psycopg2.extras
import yaml
from dotenv import load_dotenv

try:
    from rapidfuzz import process as fuzz_process, fuzz
    HAS_FUZZY = True
except ImportError:
    HAS_FUZZY = False
    logging.warning("rapidfuzz not installed; fuzzy matching disabled. pip install rapidfuzz")

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent
DICT_PATH = REPO_ROOT / "config" / "glp1_drug_dictionary.yaml"
QA_DIR = REPO_ROOT / "qa"
QA_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Drug dictionary helpers
# ---------------------------------------------------------------------------

def load_drug_dictionary() -> tuple[dict, list[str], list[str]]:
    """Return (exact_map, all_glp1_terms, exclusions)."""
    with open(DICT_PATH) as f:
        data = yaml.safe_load(f)

    exact_map: dict[str, str] = {}   # uppercase term → molecule name
    all_terms: list[str] = []
    exclusions = [e.upper() for e in data.get("exclusions", [])]

    for mol in data["molecules"]:
        name = mol["molecule"]
        for term in mol.get("brand_names", []) + mol.get("generic_variants", []):
            key = term.upper().strip()
            exact_map[key] = name
            all_terms.append(key)

    return exact_map, all_terms, exclusions


# ---------------------------------------------------------------------------
# Age normalization
# ---------------------------------------------------------------------------

AGE_COD_TO_YEARS = {
    "YR": 1.0,
    "YEAR": 1.0,
    "YEARS": 1.0,
    "MON": 1 / 12,
    "MONTH": 1 / 12,
    "WK": 1 / 52.18,
    "WEEK": 1 / 52.18,
    "DY": 1 / 365.25,
    "DAY": 1 / 365.25,
    "HR": 1 / 8766,
    "DEC": 10.0,
    "DECADE": 10.0,
}


def normalize_age(age_str: str | None, age_cod: str | None) -> float | None:
    if not age_str:
        return None
    try:
        age_val = float(re.sub(r"[^\d.]", "", age_str))
    except ValueError:
        return None
    multiplier = AGE_COD_TO_YEARS.get((age_cod or "YR").upper(), 1.0)
    result = age_val * multiplier
    # Sanity check: ages > 120 or < 0 are suspect
    if result < 0 or result > 120:
        return None
    return round(result, 2)


# ---------------------------------------------------------------------------
# Date parsing
# ---------------------------------------------------------------------------

def parse_faers_date(date_str: str | None) -> str | None:
    """Convert FAERS YYYYMMDD or YYYYMM or YYYY to ISO date string or NULL."""
    if not date_str or len(date_str) < 4:
        return None
    ds = re.sub(r"\D", "", date_str)
    if len(ds) == 8:
        return f"{ds[:4]}-{ds[4:6]}-{ds[6:8]}"
    if len(ds) == 6:
        return f"{ds[:4]}-{ds[4:6]}-01"
    if len(ds) == 4:
        return f"{ds[:4]}-01-01"
    return None


# ---------------------------------------------------------------------------
# Sex normalization
# ---------------------------------------------------------------------------

SEX_MAP = {
    "F": "F", "FEMALE": "F", "WOMAN": "F", "GIRL": "F", "W": "F",
    "M": "M", "MALE": "M", "MAN": "M", "BOY": "M",
}


def normalize_sex(sex_str: str | None) -> str | None:
    if not sex_str:
        return None
    return SEX_MAP.get(sex_str.upper().strip())


# ---------------------------------------------------------------------------
# Step 1: Harmonize DEMO
# ---------------------------------------------------------------------------

def harmonize_demo(conn):
    log.info("Harmonizing DEMO table...")
    cur = conn.cursor(name="demo_fetch", cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("""
        SELECT primaryid, caseid, caseversion, quarter, sex, age, age_cod,
               occp_cod, reporter_country, rept_cod, fda_dt, event_dt, i_f_code
        FROM raw_demo
    """)

    rows = []
    skipped = 0
    for row in cur:
        try:
            pid = int(row["primaryid"]) if row["primaryid"] else None
            cid = int(row["caseid"]) if row["caseid"] else None
            if pid is None or cid is None:
                skipped += 1
                continue
            ver = int(row["caseversion"]) if row["caseversion"] else 0
            rows.append((
                pid,
                cid,
                ver,
                row["quarter"],
                normalize_sex(row["sex"]),
                normalize_age(row["age"], row["age_cod"]),
                row["occp_cod"],
                row["reporter_country"],
                row["rept_cod"],
                parse_faers_date(row["fda_dt"]),
                parse_faers_date(row["event_dt"]),
                row["i_f_code"],
            ))
        except Exception as exc:
            skipped += 1
            log.debug(f"Skipping demo row (primaryid={row.get('primaryid')}): {exc}")
    cur.close()

    ins_cur = conn.cursor()
    ins_cur.execute("TRUNCATE demo_harmonized")
    psycopg2.extras.execute_batch(
        ins_cur,
        """
        INSERT INTO demo_harmonized
            (primaryid, caseid, caseversion, quarter, sex, age_years, occp_cod,
             reporter_country, rept_cod, fda_dt, event_dt, i_f_code)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """,
        rows,
        page_size=10000,
    )
    conn.commit()
    ins_cur.close()
    log.info(f"  demo_harmonized: {len(rows):,} rows inserted; {skipped:,} skipped")
    _write_qa("harmonize_demo_summary.csv",
              [["total_raw_rows", "inserted", "skipped"],
               [len(rows) + skipped, len(rows), skipped]])


# ---------------------------------------------------------------------------
# Step 2: Harmonize DRUG
# ---------------------------------------------------------------------------

def harmonize_drug(conn):
    log.info("Harmonizing DRUG table...")
    exact_map, all_terms, exclusions = load_drug_dictionary()

    cur = conn.cursor(name="drug_fetch", cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("""
        SELECT primaryid, caseid, drug_seq, role_cod, drugname, prod_ai
        FROM raw_drug
    """)

    rows = []
    unmatched = []
    skipped = 0

    for row in cur:
        try:
            pid = int(row["primaryid"]) if row["primaryid"] else None
            cid = int(row["caseid"]) if row["caseid"] else None
            if pid is None or cid is None:
                skipped += 1
                continue

            raw_name = (row["drugname"] or "").strip()
            std_name = raw_name.upper()

            # Exclusion check
            if std_name in exclusions:
                molecule = None
                is_glp1 = False
            elif std_name in exact_map:
                molecule = exact_map[std_name]
                is_glp1 = True
            elif HAS_FUZZY and len(std_name) > 4:
                match, score, _ = fuzz_process.extractOne(
                    std_name, all_terms, scorer=fuzz.WRatio
                ) or (None, 0, None)
                if score >= 90 and match and match not in exclusions:
                    molecule = exact_map.get(match)
                    is_glp1 = True
                    unmatched.append({"raw": raw_name, "matched": match, "score": score})
                else:
                    molecule = None
                    is_glp1 = False
                    if score >= 70:  # Log borderline for manual review
                        unmatched.append({"raw": raw_name, "matched": match or "", "score": score})
            else:
                molecule = None
                is_glp1 = False

            rows.append((
                pid, cid,
                int(row["drug_seq"]) if row["drug_seq"] else None,
                row["role_cod"],
                raw_name,
                std_name,
                molecule,
                is_glp1,
                row["prod_ai"],
            ))
        except Exception as exc:
            skipped += 1
            log.debug(f"Skipping drug row: {exc}")

    cur.close()

    ins_cur = conn.cursor()
    ins_cur.execute("TRUNCATE drug_harmonized")
    psycopg2.extras.execute_batch(
        ins_cur,
        """
        INSERT INTO drug_harmonized
            (primaryid, caseid, drug_seq, role_cod, drugname_raw, drugname_std,
             molecule, is_glp1, prod_ai)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """,
        rows,
        page_size=10000,
    )
    conn.commit()
    ins_cur.close()

    glp1_rows = sum(1 for r in rows if r[7])  # is_glp1
    log.info(f"  drug_harmonized: {len(rows):,} rows; {glp1_rows:,} GLP-1 matched; {skipped:,} skipped")

    # Write unmatched/borderline for manual review
    if unmatched:
        _write_qa(
            "drug_fuzzy_review.csv",
            [["raw_name", "matched_term", "score"]] +
            [[u["raw"], u["matched"], u["score"]] for u in unmatched],
        )
        log.info(f"  Fuzzy review candidates written to qa/drug_fuzzy_review.csv ({len(unmatched)} entries)")

    _write_qa("harmonize_drug_summary.csv",
              [["total_rows", "glp1_matched", "skipped"],
               [len(rows), glp1_rows, skipped]])


# ---------------------------------------------------------------------------
# Step 3: Harmonize REAC
# ---------------------------------------------------------------------------

def harmonize_reac(conn):
    log.info("Harmonizing REAC table...")
    cur = conn.cursor(name="reac_fetch", cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("SELECT primaryid, caseid, pt FROM raw_reac")

    rows = []
    skipped = 0
    for row in cur:
        try:
            pid = int(row["primaryid"]) if row["primaryid"] else None
            cid = int(row["caseid"]) if row["caseid"] else None
            if pid is None or cid is None:
                skipped += 1
                continue
            pt_raw = (row["pt"] or "").strip()
            rows.append((pid, cid, pt_raw, pt_raw.upper()))
        except Exception as exc:
            skipped += 1
            log.debug(f"Skipping reac row: {exc}")
    cur.close()

    ins_cur = conn.cursor()
    ins_cur.execute("TRUNCATE reac_harmonized")
    psycopg2.extras.execute_batch(
        ins_cur,
        "INSERT INTO reac_harmonized (primaryid, caseid, pt, pt_clean) VALUES (%s,%s,%s,%s)",
        rows,
        page_size=10000,
    )
    conn.commit()
    ins_cur.close()
    log.info(f"  reac_harmonized: {len(rows):,} rows; {skipped:,} skipped")


# ---------------------------------------------------------------------------
# QA helper
# ---------------------------------------------------------------------------

def _write_qa(filename: str, rows: list):
    import csv
    path = QA_DIR / filename
    with open(path, "w", newline="") as f:
        csv.writer(f).writerows(rows)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Harmonize raw FAERS tables")
    parser.add_argument("--step", choices=["demo", "drug", "reac", "all"], default="all")
    parser.add_argument("--db-url", default=os.getenv("DATABASE_URL"))
    args = parser.parse_args()

    if not args.db_url:
        sys.exit("ERROR: DATABASE_URL not set.")

    conn = psycopg2.connect(args.db_url)
    try:
        if args.step in ("demo", "all"):
            harmonize_demo(conn)
        if args.step in ("drug", "all"):
            harmonize_drug(conn)
        if args.step in ("reac", "all"):
            harmonize_reac(conn)
    finally:
        conn.close()
    log.info("Harmonization complete.")


if __name__ == "__main__":
    main()
