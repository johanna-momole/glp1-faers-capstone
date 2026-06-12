"""
build_analysis_dataset.py
=========================
Build the final analysis dataset from harmonized + deduplicated tables.

Pipeline:
    1. Run FDA-aligned deduplication (populate dedup_audit if empty).
    2. Join demo_deduped × drug_harmonized × reac_harmonized.
    3. Apply pre-specified clinical outcome group flags (config/outcome_groups.yaml).
    4. Write to analysis_dataset table.
    5. Add is_glp1 column to analysis_dataset for use in ROR queries.

Role-code filter (primary specification):
    Include all role codes (PS, SS, C, I) for exposure identification.
    Sensitivity analysis with PS-only is run separately via --role-codes PS.

Usage:
    python src/build_analysis_dataset.py
    python src/build_analysis_dataset.py --role-codes PS       # PS-only sensitivity
    python src/build_analysis_dataset.py --start-date 2019-01-01  # extended window

Environment:
    DATABASE_URL  postgresql://faers_user:faers_pass@localhost:5432/faers_glp1
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

import psycopg2
import psycopg2.extras
import yaml
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent
GROUPS_PATH = REPO_ROOT / "config" / "outcome_groups.yaml"
QA_DIR = REPO_ROOT / "qa"
QA_DIR.mkdir(exist_ok=True)


# ---------------------------------------------------------------------------
# Outcome groups
# ---------------------------------------------------------------------------

def load_outcome_groups() -> dict[str, list[str]]:
    """Return {column_name: [PT_UPPER, ...]}."""
    with open(GROUPS_PATH) as f:
        data = yaml.safe_load(f)
    return {
        grp["column"]: [pt.upper() for pt in grp["pts"]]
        for grp in data["groups"].values()
    }


# ---------------------------------------------------------------------------
# Deduplication
# ---------------------------------------------------------------------------

def ensure_dedup(conn):
    """Populate dedup_audit if it is empty, then return counts."""
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM dedup_audit")
    n = cur.fetchone()[0]
    if n == 0:
        log.info("dedup_audit is empty — running deduplication SQL...")
        ddl_path = REPO_ROOT / "sql" / "02_deduplicate.sql"
        with open(ddl_path) as f:
            sql = f.read()
        cur.execute(sql)
        conn.commit()
        cur.execute("SELECT COUNT(*) FROM dedup_audit")
        n = cur.fetchone()[0]
        log.info(f"  dedup_audit populated: {n:,} unique cases")
    else:
        log.info(f"  dedup_audit already populated with {n:,} cases")
    cur.close()
    return n


# ---------------------------------------------------------------------------
# Main build
# ---------------------------------------------------------------------------

def build(conn, role_codes: list[str] | None = None, start_date: str | None = None):
    outcome_groups = load_outcome_groups()
    group_cols = list(outcome_groups.keys())

    # Role-code filter
    if role_codes:
        role_filter = f"AND dh.role_cod = ANY(ARRAY{role_codes})"
    else:
        role_filter = ""  # include all

    # Date filter
    if start_date:
        date_filter = f"AND dd.fda_dt >= '{start_date}'"
    else:
        date_filter = "AND dd.fda_dt >= '2021-01-01'"  # primary window default

    log.info("Building analysis dataset...")
    log.info(f"  Role codes: {role_codes or 'all'}")
    log.info(f"  Start date: {start_date or '2021-01-01'}")

    cur = conn.cursor()
    cur.execute("TRUNCATE analysis_dataset")
    conn.commit()

    # We need is_glp1 in analysis_dataset — add it if not present
    cur.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name='analysis_dataset' AND column_name='is_glp1'
            ) THEN
                ALTER TABLE analysis_dataset ADD COLUMN is_glp1 BOOLEAN DEFAULT FALSE;
            END IF;
        END $$
    """)
    conn.commit()

    # Step 1: materialise GLP-1 case-molecule mappings into a temp table.
    # This avoids a full (case × all_drugs × all_reactions) cross-join and is
    # statistically correct: each case is counted once per molecule per reaction,
    # not once per drug per reaction.
    role_filter_drug = f"AND role_cod = ANY(ARRAY{role_codes})" if role_codes else ""
    log.info("  Building GLP-1 case temp table...")
    cur.execute(f"""
        DROP TABLE IF EXISTS _glp1_cases;
        CREATE TEMP TABLE _glp1_cases AS
            SELECT DISTINCT primaryid, molecule, role_cod
            FROM drug_harmonized
            WHERE is_glp1 = TRUE {role_filter_drug};
        CREATE INDEX ON _glp1_cases (primaryid);
    """)
    conn.commit()

    cur.execute("SELECT COUNT(DISTINCT primaryid) FROM _glp1_cases")
    n_glp1 = cur.fetchone()[0]
    log.info(f"    GLP-1 cases in temp table: {n_glp1:,}")

    # Step 2: GLP-1 cases — one row per (case × molecule × reaction)
    log.info("  Inserting GLP-1 case rows...")
    cur.execute(f"""
        INSERT INTO analysis_dataset
            (primaryid, caseid, sex, age_years, fda_dt, event_dt, quarter,
             occp_cod, molecule, role_cod, pt, is_glp1)
        SELECT
            dd.primaryid, dd.caseid, dd.sex, dd.age_years,
            dd.fda_dt, dd.event_dt, dd.quarter, dd.occp_cod,
            gc.molecule, gc.role_cod,
            rh.pt_clean AS pt,
            TRUE
        FROM demo_deduped dd
        JOIN _glp1_cases gc      ON dd.primaryid = gc.primaryid
        JOIN reac_harmonized rh  ON dd.primaryid = rh.primaryid
        WHERE dd.fda_dt <= '2024-12-31'
          {date_filter}
    """)
    conn.commit()

    # Step 3: non-GLP-1 cases — one row per (case × reaction), denominator only
    log.info("  Inserting non-GLP-1 case rows (denominator)...")
    cur.execute(f"""
        INSERT INTO analysis_dataset
            (primaryid, caseid, sex, age_years, fda_dt, event_dt, quarter,
             occp_cod, molecule, role_cod, pt, is_glp1)
        SELECT
            dd.primaryid, dd.caseid, dd.sex, dd.age_years,
            dd.fda_dt, dd.event_dt, dd.quarter, dd.occp_cod,
            NULL, NULL,
            rh.pt_clean AS pt,
            FALSE
        FROM demo_deduped dd
        JOIN reac_harmonized rh ON dd.primaryid = rh.primaryid
        WHERE dd.fda_dt <= '2024-12-31'
          {date_filter}
          AND NOT EXISTS (
              SELECT 1 FROM _glp1_cases gc WHERE gc.primaryid = dd.primaryid
          )
    """)
    conn.commit()

    cur.execute("SELECT COUNT(*) FROM analysis_dataset")
    n_rows = cur.fetchone()[0]
    log.info(f"  analysis_dataset: {n_rows:,} rows inserted")

    # Apply outcome group flags
    log.info("  Applying outcome group flags...")
    for col, pts in outcome_groups.items():
        pt_list = ", ".join(f"'{p}'" for p in pts)
        cur.execute(f"""
            UPDATE analysis_dataset
            SET {col} = TRUE
            WHERE pt IN ({pt_list})
        """)
    conn.commit()

    # QA: counts by group
    qa_rows = [["group", "column", "n_flagged"]]
    for col in group_cols:
        cur.execute(f"SELECT COUNT(*) FROM analysis_dataset WHERE {col} = TRUE")
        n = cur.fetchone()[0]
        qa_rows.append([col.replace("grp_", ""), col, n])
    cur.close()

    _write_qa("analysis_dataset_group_counts.csv", qa_rows)
    log.info(f"  Group flag QA written to qa/analysis_dataset_group_counts.csv")

    return n_rows


def _write_qa(filename, rows):
    import csv
    path = QA_DIR / filename
    with open(path, "w", newline="") as f:
        csv.writer(f).writerows(rows)


def write_descriptive_summary(conn):
    """Write descriptive counts to QA files."""
    queries = {
        "sex_distribution.csv": """
            SELECT sex, COUNT(DISTINCT caseid) AS n_cases
            FROM analysis_dataset GROUP BY sex ORDER BY sex
        """,
        "molecule_counts.csv": """
            SELECT molecule, COUNT(DISTINCT caseid) AS n_cases,
                   SUM(CASE WHEN is_glp1 THEN 1 ELSE 0 END) AS n_glp1_reports
            FROM analysis_dataset
            WHERE is_glp1 = TRUE
            GROUP BY molecule ORDER BY n_cases DESC
        """,
        "top_pts_overall.csv": """
            SELECT pt, COUNT(*) AS n
            FROM analysis_dataset
            WHERE is_glp1 = TRUE
            GROUP BY pt ORDER BY n DESC LIMIT 100
        """,
        "quarterly_volume.csv": """
            SELECT quarter, COUNT(DISTINCT caseid) AS n_cases,
                   SUM(CASE WHEN is_glp1 THEN 1 ELSE 0 END) AS n_glp1_reports
            FROM analysis_dataset
            GROUP BY quarter ORDER BY quarter
        """,
    }
    import csv
    for filename, sql in queries.items():
        cur = conn.cursor()
        cur.execute(sql)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description]
        cur.close()
        path = QA_DIR / filename
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)
        log.info(f"  QA summary: {filename} ({len(rows)} rows)")


def main():
    parser = argparse.ArgumentParser(description="Build FAERS GLP-1 analysis dataset")
    parser.add_argument("--role-codes", nargs="+", default=None,
                        help="Role codes to include (default: all). E.g. --role-codes PS SS")
    parser.add_argument("--start-date", default=None,
                        help="Start date for fda_dt filter (default: 2021-01-01)")
    parser.add_argument("--db-url", default=os.getenv("DATABASE_URL"))
    args = parser.parse_args()

    if not args.db_url:
        sys.exit("ERROR: DATABASE_URL not set.")

    conn = psycopg2.connect(args.db_url)
    try:
        ensure_dedup(conn)
        n = build(conn, role_codes=args.role_codes, start_date=args.start_date)
        write_descriptive_summary(conn)
        log.info(f"Analysis dataset complete: {n:,} rows")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
