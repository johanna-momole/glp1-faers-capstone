"""
run_ror.py
==========
Execute the ROR signal detection analysis and apply Benjamini-Hochberg FDR.

Steps:
    1. Run SQL-based ROR calculations for each stratum
       (overall, female, male, per-molecule).
    2. Apply BH FDR adjustment within each stratum.
    3. Export results to outputs/tables/.
    4. Print a summary of signals detected per stratum.

Usage:
    python src/run_ror.py
    python src/run_ror.py --stratum female   # single stratum
    python src/run_ror.py --min-n 5          # stricter count threshold
    python src/run_ror.py --ps-only          # PS role-code sensitivity

Environment:
    DATABASE_URL  postgresql://faers_user:faers_pass@localhost:5432/faers_glp1
"""

from __future__ import annotations

import argparse
import csv
import logging
import os
import sys
from pathlib import Path

import numpy as np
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
OUT_DIR = REPO_ROOT / "outputs" / "tables"
OUT_DIR.mkdir(parents=True, exist_ok=True)

MOLECULES = ["semaglutide", "liraglutide", "dulaglutide", "exenatide", "tirzepatide"]


# ---------------------------------------------------------------------------
# BH FDR adjustment
# ---------------------------------------------------------------------------

def bh_adjust(p_values: list[float]) -> list[float]:
    """Benjamini-Hochberg FDR correction. Returns adjusted p-values."""
    n = len(p_values)
    if n == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    adjusted = [1.0] * n
    prev = 1.0
    for rank, (i, p) in enumerate(reversed(indexed)):
        adj = p * n / (n - rank)
        adj = min(adj, prev)
        adjusted[i] = adj
        prev = adj
    return adjusted


# ---------------------------------------------------------------------------
# ROR query for a single stratum
# ---------------------------------------------------------------------------

def compute_ror_stratum(conn, label: str, sex_filter: str | None,
                         molecule_filter: str | None, min_n: int,
                         role_codes: list[str] | None,
                         age_clause: str = "") -> list[dict]:
    """
    Compute ROR 2×2 for all PTs in a given stratum.
    Returns list of result dicts.
    age_clause: optional SQL fragment e.g. "AND age_years < 45"
    """
    # role_clause applies only to the exposure definition (exposed_cases),
    # NOT to the base population — this preserves non-GLP-1 comparator rows
    # whose role_cod is NULL.
    role_clause = f"AND role_cod = ANY(ARRAY{role_codes})" if role_codes else ""

    sex_clause = ""
    if sex_filter == "F":
        sex_clause = "AND sex = 'F'"
    elif sex_filter == "M":
        sex_clause = "AND sex = 'M'"

    mol_clause = ""
    if molecule_filter:
        mol_clause = f"AND molecule = '{molecule_filter}'"

    sql = f"""
    WITH
    base AS (
        SELECT primaryid, pt, is_glp1, molecule, role_cod
        FROM analysis_dataset
        WHERE TRUE {sex_clause} {age_clause}
    ),
    exposed_cases AS (
        SELECT DISTINCT primaryid FROM base
        WHERE is_glp1 = TRUE {mol_clause} {role_clause}
    ),
    flagged AS (
        SELECT DISTINCT b.primaryid, b.pt,
               (b.primaryid IN (SELECT primaryid FROM exposed_cases))::INT AS is_exposed
        FROM base b
    ),
    counts AS (
        SELECT pt,
               SUM(CASE WHEN is_exposed = 1 THEN 1 ELSE 0 END)::BIGINT AS a,
               SUM(CASE WHEN is_exposed = 0 THEN 1 ELSE 0 END)::BIGINT AS c
        FROM flagged GROUP BY pt
    ),
    totals AS (
        SELECT
            SUM(CASE WHEN is_exposed = 1 THEN 1 ELSE 0 END)::BIGINT AS tot_exp,
            SUM(CASE WHEN is_exposed = 0 THEN 1 ELSE 0 END)::BIGINT AS tot_unexp
        FROM flagged
    )
    SELECT
        c.pt,
        c.a AS n_a,
        (t.tot_exp   - c.a) AS n_b,
        c.c AS n_c,
        (t.tot_unexp - c.c) AS n_d,
        t.tot_exp,
        t.tot_unexp
    FROM counts c, totals t
    WHERE c.a >= {min_n}
      AND (t.tot_exp - c.a) > 0
      AND c.c > 0
      AND (t.tot_unexp - c.c) > 0
    ORDER BY c.a DESC
    """

    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cur.execute(sql)
    raw_rows = cur.fetchall()
    cur.close()

    results = []
    for row in raw_rows:
        a, b, c, d = row["n_a"], row["n_b"], row["n_c"], row["n_d"]
        ror = (a / b) / (c / d)
        se = np.sqrt(1/a + 1/b + 1/c + 1/d)
        ln_ror = np.log(ror)
        ci_lo = np.exp(ln_ror - 1.96 * se)
        ci_hi = np.exp(ln_ror + 1.96 * se)
        # p-value from normal approximation on ln(ROR)
        z = ln_ror / se
        p_val = float(2 * (1 - _norm_cdf(abs(z))))
        results.append({
            "analysis_label": label,
            "pt": row["pt"],
            "n_exposed": a,
            "n_b": b,
            "n_c": c,
            "n_d": d,
            "ror": round(ror, 4),
            "ci_lower": round(ci_lo, 4),
            "ci_upper": round(ci_hi, 4),
            "p_value": p_val,
            "bh_adjusted_p": None,     # filled in after
            "signal": ci_lo > 1.0,
        })
    return results


def _norm_cdf(x: float) -> float:
    """Standard normal CDF via error function."""
    import math
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


# ---------------------------------------------------------------------------
# Apply BH and write outputs
# ---------------------------------------------------------------------------

def apply_bh_and_write(results: list[dict], label: str, out_dir: Path):
    if not results:
        log.warning(f"  [{label}] No results to write")
        return

    p_values = [r["p_value"] for r in results]
    adj = bh_adjust(p_values)
    for r, a in zip(results, adj):
        r["bh_adjusted_p"] = round(a, 6)
        r["signal_bh"] = r["signal"] and a < 0.05

    # Sort by ROR descending
    results.sort(key=lambda x: x["ror"], reverse=True)

    filename = out_dir / f"ror_{label.replace(' ', '_')}.csv"
    fields = ["analysis_label", "pt", "n_exposed", "ror", "ci_lower", "ci_upper",
              "p_value", "bh_adjusted_p", "signal", "signal_bh", "n_b", "n_c", "n_d"]
    with open(filename, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(results)

    n_signals = sum(1 for r in results if r.get("signal_bh"))
    log.info(f"  [{label}] {len(results):,} PTs evaluated; {n_signals} BH-adjusted signals; → {filename.name}")
    return results


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run ROR signal detection")
    parser.add_argument("--stratum", default="all",
                        choices=["all", "overall", "female", "male"] + MOLECULES)
    parser.add_argument("--min-n", type=int, default=3,
                        help="Minimum exposed case count (default: 3)")
    parser.add_argument("--ps-only", action="store_true",
                        help="Restrict to PS role code only (sensitivity analysis)")
    parser.add_argument("--age-stratum", default=None,
                        choices=["lt45", "45to64", "ge65"],
                        help="Age stratum filter for sensitivity analysis")
    parser.add_argument("--out-dir", default=None,
                        help="Output directory (default: outputs/tables/)")
    parser.add_argument("--db-url", default=os.getenv("DATABASE_URL"))
    args = parser.parse_args()

    if not args.db_url:
        sys.exit("ERROR: DATABASE_URL not set.")

    role_codes = ["PS"] if args.ps_only else None

    age_clause = ""
    if args.age_stratum == "lt45":
        age_clause = "AND age_years < 45"
    elif args.age_stratum == "45to64":
        age_clause = "AND age_years >= 45 AND age_years < 65"
    elif args.age_stratum == "ge65":
        age_clause = "AND age_years >= 65"

    out_dir = Path(args.out_dir) if args.out_dir else OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    conn = psycopg2.connect(args.db_url)

    strata = []
    if args.stratum == "all":
        strata = [
            ("overall", None, None),
            ("female",  "F",  None),
            ("male",    "M",  None),
        ] + [(mol, None, mol) for mol in MOLECULES]
    elif args.stratum == "overall":
        strata = [("overall", None, None)]
    elif args.stratum == "female":
        strata = [("female", "F", None)]
    elif args.stratum == "male":
        strata = [("male", "M", None)]
    elif args.stratum in MOLECULES:
        strata = [(args.stratum, None, args.stratum)]

    all_results = []
    for label, sex_filter, mol_filter in strata:
        log.info(f"Running stratum: {label}")
        results = compute_ror_stratum(
            conn, label, sex_filter, mol_filter,
            min_n=args.min_n, role_codes=role_codes,
            age_clause=age_clause
        )
        apply_bh_and_write(results, label, out_dir)
        all_results.extend(results)

    conn.close()

    # Summary table
    _write_signal_summary(all_results, out_dir)
    log.info("ROR analysis complete.")


def _write_signal_summary(all_results: list[dict], out_dir: Path = None):
    if out_dir is None:
        out_dir = OUT_DIR
    summary_path = out_dir / "signal_summary.csv"
    from collections import defaultdict
    by_stratum = defaultdict(list)
    for r in all_results:
        by_stratum[r["analysis_label"]].append(r)

    with open(summary_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["stratum", "n_pts_evaluated", "n_signals_raw", "n_signals_bh"])
        for label, rows in sorted(by_stratum.items()):
            w.writerow([
                label,
                len(rows),
                sum(1 for r in rows if r.get("signal")),
                sum(1 for r in rows if r.get("signal_bh")),
            ])
    log.info(f"Signal summary written to {summary_path.name}")


if __name__ == "__main__":
    main()
