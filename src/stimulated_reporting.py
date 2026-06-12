"""
stimulated_reporting.py
=======================
Diagnostic to assess whether the observed quarterly surge in GLP-1 reports
is driven by consumer reporting, HCP reporting, or is mixed.

Advisor requirement: check for stimulated reporting, specifically quarterly
volume trends and reporter-type composition.

Approach
--------
1. Join analysis_dataset (deduped, GLP-1 cases) with demo_harmonized
   to recover rept_cod (reporter type).
2. Aggregate by quarter and reporter type category:
     HP = healthcare professional (MD, DO, NP, PA, etc.)
     CN = consumer / non-HCP
     Other = manufacturer, regulatory, unknown
3. Compute GLP-1 vs all-FAERS reporter-type proportions quarterly.
4. Output interpretable CSVs + a plain-text summary.

Outputs
-------
    qa/stimulated_reporting_quarterly.csv  — by quarter × reporter type
    qa/stimulated_reporting_summary.txt    — narrative summary

Usage
-----
    python src/stimulated_reporting.py
"""

from __future__ import annotations

import csv
import logging
import math
import os
from pathlib import Path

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
QA_DIR = REPO_ROOT / "qa"
QA_DIR.mkdir(parents=True, exist_ok=True)

# FAERS occp_cod (occupation code) categories
# CN = consumer; MD = physician; HP = other health professional; PH = pharmacist
# LW = lawyer; OT = other; blank = unknown
OCCP_COD_MAP = {
    "CN": "consumer",
    "MD": "health_professional",
    "HP": "health_professional",
    "PH": "health_professional",
    "NP": "health_professional",
    "LW": "other_or_unknown",
    "OT": "other_or_unknown",
}


def rept_category(code: str) -> str:
    if not code or not code.strip():
        return "missing"
    return OCCP_COD_MAP.get(code.strip().upper(), "other_or_unknown")


def run(conn):
    log.info("Querying quarterly GLP-1 report volumes by reporter type...")

    # GLP-1 cases only — join analysis_dataset to demo_harmonized for occp_cod
    sql_glp1 = """
    SELECT
        ad.quarter,
        dh.occp_cod,
        COUNT(DISTINCT ad.primaryid) AS n_cases
    FROM analysis_dataset ad
    JOIN demo_harmonized dh ON dh.primaryid = ad.primaryid
    WHERE ad.is_glp1 = TRUE
    GROUP BY ad.quarter, dh.occp_cod
    ORDER BY ad.quarter, dh.occp_cod
    """

    # All FAERS unique cases (deduped) by quarter for denominator context
    sql_all = """
    SELECT
        quarter,
        occp_cod,
        COUNT(DISTINCT primaryid) AS n_cases
    FROM demo_harmonized
    WHERE primaryid IN (SELECT primaryid_kept FROM dedup_audit)
    GROUP BY quarter, occp_cod
    ORDER BY quarter, occp_cod
    """

    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)

    cur.execute(sql_glp1)
    glp1_rows = cur.fetchall()

    cur.execute(sql_all)
    all_rows = cur.fetchall()
    cur.close()

    # Aggregate into quarter × category dicts
    def aggregate(rows):
        from collections import defaultdict
        out = defaultdict(lambda: defaultdict(int))
        for row in rows:
            q = row["quarter"]
            cat = rept_category(row["occp_cod"])
            out[q][cat] += row["n_cases"]
        return out

    glp1_by_q = aggregate(glp1_rows)
    all_by_q  = aggregate(all_rows)

    quarters = sorted(set(glp1_by_q) | set(all_by_q))
    categories = ["health_professional", "consumer", "other_or_unknown", "missing"]

    # Write quarterly CSV for GLP-1
    csv_path = QA_DIR / "stimulated_reporting_quarterly.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        header = ["quarter", "glp1_total",
                  "glp1_health_professional", "glp1_consumer",
                  "glp1_other_or_unknown", "glp1_missing",
                  "pct_consumer_glp1",
                  "all_total", "pct_consumer_all"]
        writer.writerow(header)

        for q in quarters:
            gd = glp1_by_q.get(q, {})
            ad = all_by_q.get(q, {})
            g_total = sum(gd.values()) or 0
            a_total = sum(ad.values()) or 0
            g_hp  = gd.get("health_professional", 0)
            g_cn  = gd.get("consumer", 0)
            g_ot  = gd.get("other_or_unknown", 0)
            g_mis = gd.get("missing", 0)
            a_cn  = ad.get("consumer", 0)
            pct_cn_glp1 = round(g_cn / g_total * 100, 1) if g_total > 0 else None
            pct_cn_all  = round(a_cn / a_total * 100, 1) if a_total > 0 else None
            writer.writerow([
                q, g_total, g_hp, g_cn, g_ot, g_mis,
                pct_cn_glp1, a_total, pct_cn_all
            ])

    log.info(f"Quarterly breakdown → {csv_path}")

    # Build narrative summary
    lines = [
        "Stimulated Reporting Diagnostic — Summary",
        "=" * 55,
        "",
        "GLP-1 quarterly case counts and consumer reporter %:",
        f"{'Quarter':<10} {'GLP1_Total':>11} {'HP':>7} {'Consumer':>10} {'%Consumer':>10}",
        "-" * 55,
    ]
    glp1_totals = []
    consumer_pcts = []
    for q in quarters:
        gd = glp1_by_q.get(q, {})
        g_total = sum(gd.values()) or 0
        g_hp  = gd.get("health_professional", 0)
        g_cn  = gd.get("consumer", 0)
        pct_cn = g_cn / g_total * 100 if g_total > 0 else 0
        glp1_totals.append((q, g_total))
        consumer_pcts.append((q, pct_cn))
        lines.append(f"{q:<10} {g_total:>11,} {g_hp:>7,} {g_cn:>10,} {pct_cn:>9.1f}%")

    # Detect surge: compare 2021-2022 average vs 2023-2024 average
    early = [t for q, t in glp1_totals if q < "2023Q1"]
    late  = [t for q, t in glp1_totals if q >= "2023Q1"]
    avg_early = sum(early) / len(early) if early else 0
    avg_late  = sum(late)  / len(late)  if late  else 0
    surge_factor = avg_late / avg_early if avg_early > 0 else float("nan")

    early_pcts = [p for q, p in consumer_pcts if q < "2023Q1"]
    late_pcts  = [p for q, p in consumer_pcts if q >= "2023Q1"]
    avg_pct_early = sum(early_pcts) / len(early_pcts) if early_pcts else 0
    avg_pct_late  = sum(late_pcts)  / len(late_pcts)  if late_pcts  else 0

    lines += [
        "",
        f"Average GLP-1 cases/quarter 2021-2022: {avg_early:,.0f}",
        f"Average GLP-1 cases/quarter 2023-2024: {avg_late:,.0f}",
        f"Surge factor (late/early):             {surge_factor:.1f}x",
        "",
        f"Average consumer % 2021-2022: {avg_pct_early:.1f}%",
        f"Average consumer % 2023-2024: {avg_pct_late:.1f}%",
        "",
        "Interpretation note:",
        "  A rising consumer % alongside volume surge is consistent with",
        "  notoriety/stimulated reporting (media attention, social media).",
        "  A stable or declining consumer % suggests provider-driven uptake.",
        "  Either pattern should be discussed as a FAERS limitation.",
        "  These diagnostics do not distinguish true signal from reporting artifact.",
    ]

    summary_path = QA_DIR / "stimulated_reporting_summary.txt"
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    log.info(f"Summary → {summary_path}")
    for line in lines:
        log.info(line)


def main():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise SystemExit("DATABASE_URL not set.")
    conn = psycopg2.connect(db_url)
    run(conn)
    conn.close()


if __name__ == "__main__":
    main()
