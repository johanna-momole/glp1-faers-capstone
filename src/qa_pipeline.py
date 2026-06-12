"""
qa_pipeline.py
==============
Run all QA validation checks across the pipeline and write a summary report.

Checks performed:
    1. Raw table row counts by quarter
    2. Missingness in demo_harmonized (primaryid, caseid, sex, fda_dt, age)
    3. Sex distribution (F / M / NULL) before and after deduplication
    4. Deduplication statistics (cases before, after, versions removed)
    5. Drug dictionary match rate
    6. GLP-1 exposure counts by molecule
    7. Event-date completeness
    8. Reporter type (occp_cod) distribution
    9. Quarterly volume trend (stimulated-reporting check)
    10. Top 20 PTs overall and by sex
    11. Outcome group flag counts

Usage:
    python src/qa_pipeline.py
    python src/qa_pipeline.py --output-dir qa/

Environment:
    DATABASE_URL  postgresql://faers_user:faers_pass@localhost:5432/faers_glp1
"""

import csv
import logging
import os
import sys
from pathlib import Path
from datetime import datetime

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent


def run_query(conn, sql: str) -> list[dict]:
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cur.execute(sql)
    rows = [dict(r) for r in cur.fetchall()]
    cur.close()
    return rows


def write_csv(rows: list[dict], path: Path):
    if not rows:
        path.write_text("no_data\n")
        return
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


CHECKS = {
    "01_raw_row_counts_by_quarter.csv": """
        SELECT 'raw_demo' AS tbl, quarter, COUNT(*) AS n FROM raw_demo GROUP BY quarter
        UNION ALL
        SELECT 'raw_drug', quarter, COUNT(*) FROM raw_drug GROUP BY quarter
        UNION ALL
        SELECT 'raw_reac', quarter, COUNT(*) FROM raw_reac GROUP BY quarter
        ORDER BY tbl, quarter
    """,

    "02_demo_missingness.csv": """
        SELECT
            COUNT(*) AS total_rows,
            SUM(CASE WHEN primaryid IS NULL THEN 1 ELSE 0 END) AS null_primaryid,
            SUM(CASE WHEN caseid IS NULL THEN 1 ELSE 0 END) AS null_caseid,
            SUM(CASE WHEN sex IS NULL THEN 1 ELSE 0 END) AS null_sex,
            SUM(CASE WHEN fda_dt IS NULL THEN 1 ELSE 0 END) AS null_fda_dt,
            SUM(CASE WHEN age_years IS NULL THEN 1 ELSE 0 END) AS null_age_years,
            SUM(CASE WHEN event_dt IS NULL THEN 1 ELSE 0 END) AS null_event_dt
        FROM demo_harmonized
    """,

    "03_sex_distribution_harmonized.csv": """
        SELECT sex,
               COUNT(*) AS n_rows,
               COUNT(DISTINCT caseid) AS n_cases,
               ROUND(COUNT(*)::NUMERIC / SUM(COUNT(*)) OVER () * 100, 2) AS pct
        FROM demo_harmonized
        GROUP BY sex ORDER BY sex NULLS LAST
    """,

    "04_sex_distribution_analysis.csv": """
        SELECT sex,
               COUNT(DISTINCT caseid) AS n_cases
        FROM analysis_dataset
        GROUP BY sex ORDER BY sex NULLS LAST
    """,

    "05_dedup_stats.csv": """
        SELECT
            COUNT(*) AS total_unique_cases,
            SUM(n_versions) AS total_versions_seen,
            SUM(n_versions - 1) AS duplicate_versions_removed,
            SUM(CASE WHEN n_versions > 1 THEN 1 ELSE 0 END) AS cases_with_duplicates,
            MIN(fda_dt_kept) AS earliest_fda_dt,
            MAX(fda_dt_kept) AS latest_fda_dt
        FROM dedup_audit
    """,

    "06_drug_match_rate.csv": """
        SELECT
            COUNT(*) AS total_drug_rows,
            SUM(CASE WHEN is_glp1 THEN 1 ELSE 0 END) AS glp1_matched,
            SUM(CASE WHEN is_glp1 THEN 0 ELSE 1 END) AS not_glp1,
            ROUND(SUM(CASE WHEN is_glp1 THEN 1 ELSE 0 END)::NUMERIC / COUNT(*) * 100, 2) AS pct_glp1
        FROM drug_harmonized
    """,

    "07_glp1_by_molecule.csv": """
        SELECT molecule,
               COUNT(DISTINCT primaryid) AS n_reports,
               COUNT(DISTINCT caseid) AS n_cases
        FROM drug_harmonized
        WHERE is_glp1 = TRUE
        GROUP BY molecule ORDER BY n_cases DESC
    """,

    "08_quarterly_volume_trend.csv": """
        SELECT quarter,
               COUNT(DISTINCT caseid) AS n_cases_total,
               SUM(CASE WHEN is_glp1 THEN 1 ELSE 0 END) AS n_glp1_cases
        FROM analysis_dataset
        GROUP BY quarter ORDER BY quarter
    """,

    "09_reporter_type_distribution.csv": """
        SELECT occp_cod,
               COUNT(DISTINCT caseid) AS n_cases,
               ROUND(COUNT(DISTINCT caseid)::NUMERIC /
                     SUM(COUNT(DISTINCT caseid)) OVER () * 100, 2) AS pct
        FROM analysis_dataset
        GROUP BY occp_cod ORDER BY n_cases DESC
    """,

    "10_top20_pts_overall.csv": """
        SELECT pt, COUNT(*) AS n
        FROM analysis_dataset WHERE is_glp1 = TRUE
        GROUP BY pt ORDER BY n DESC LIMIT 20
    """,

    "11_top20_pts_female.csv": """
        SELECT pt, COUNT(*) AS n
        FROM analysis_dataset WHERE is_glp1 = TRUE AND sex = 'F'
        GROUP BY pt ORDER BY n DESC LIMIT 20
    """,

    "12_top20_pts_male.csv": """
        SELECT pt, COUNT(*) AS n
        FROM analysis_dataset WHERE is_glp1 = TRUE AND sex = 'M'
        GROUP BY pt ORDER BY n DESC LIMIT 20
    """,

    "13_outcome_group_counts.csv": """
        SELECT
            SUM(CASE WHEN grp_gi THEN 1 ELSE 0 END) AS grp_gi,
            SUM(CASE WHEN grp_pancreatitis THEN 1 ELSE 0 END) AS grp_pancreatitis,
            SUM(CASE WHEN grp_gallbladder THEN 1 ELSE 0 END) AS grp_gallbladder,
            SUM(CASE WHEN grp_hypoglycemia THEN 1 ELSE 0 END) AS grp_hypoglycemia,
            SUM(CASE WHEN grp_renal THEN 1 ELSE 0 END) AS grp_renal,
            SUM(CASE WHEN grp_psychiatric THEN 1 ELSE 0 END) AS grp_psychiatric,
            SUM(CASE WHEN grp_cardiovascular THEN 1 ELSE 0 END) AS grp_cardiovascular
        FROM analysis_dataset WHERE is_glp1 = TRUE
    """,

    "14_age_summary_by_sex.csv": """
        SELECT sex,
               COUNT(*) AS n,
               ROUND(AVG(age_years), 1) AS mean_age,
               ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY age_years)::NUMERIC, 1) AS median_age,
               ROUND(MIN(age_years), 1) AS min_age,
               ROUND(MAX(age_years), 1) AS max_age
        FROM analysis_dataset
        WHERE is_glp1 = TRUE AND age_years IS NOT NULL
        GROUP BY sex ORDER BY sex NULLS LAST
    """,

    "15_role_code_distribution.csv": """
        SELECT role_cod, COUNT(*) AS n
        FROM analysis_dataset WHERE is_glp1 = TRUE
        GROUP BY role_cod ORDER BY n DESC
    """,
}


def write_markdown_summary(qa_dir: Path, results: dict[str, int]):
    """Write a human-readable QA summary in markdown."""
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        f"# QA Pipeline Summary\n",
        f"**Run time:** {ts}\n",
        "\n## Check Results\n",
        "| Check file | Rows returned |",
        "|---|---|",
    ]
    for fname, n in sorted(results.items()):
        lines.append(f"| {fname} | {n} |")
    lines += [
        "\n## Interpretation Notes\n",
        "- Check 08 (quarterly trend) for sudden volume spikes (stimulated reporting).",
        "- Check 09 (reporter type): consumer-heavy reporting may inflate signal counts.",
        "- Check 05 (dedup): duplicate versions removed should be > 0 for a real dataset.",
        "- Check 06 (drug match): low GLP-1 match rate may indicate dictionary gaps.",
        "- Review qa/drug_fuzzy_review.csv for any borderline fuzzy matches before finalizing.",
    ]
    (qa_dir / "QA_SUMMARY.md").write_text("\n".join(lines) + "\n")
    log.info(f"  QA markdown summary: {qa_dir / 'QA_SUMMARY.md'}")


def main():
    parser = __import__("argparse").ArgumentParser(description="Run QA pipeline checks")
    parser.add_argument("--output-dir", default="qa")
    parser.add_argument("--db-url", default=os.getenv("DATABASE_URL"))
    args = parser.parse_args()

    if not args.db_url:
        sys.exit("ERROR: DATABASE_URL not set.")

    qa_dir = REPO_ROOT / args.output_dir
    qa_dir.mkdir(parents=True, exist_ok=True)

    conn = psycopg2.connect(args.db_url)
    row_counts = {}

    for filename, sql in CHECKS.items():
        log.info(f"  Running: {filename}")
        try:
            rows = run_query(conn, sql)
            write_csv(rows, qa_dir / filename)
            row_counts[filename] = len(rows)
        except Exception as exc:
            log.error(f"  FAILED: {filename} — {exc}")
            conn.rollback()
            row_counts[filename] = -1

    conn.close()
    write_markdown_summary(qa_dir, row_counts)
    log.info("QA pipeline complete.")


if __name__ == "__main__":
    main()
