"""
suicidality_subdomain.py
========================
Targeted analysis of the suicidality sub-domain within the broader
project-defined psychiatric composite group.

Regulatory context
------------------
FDA evaluated a suicidality signal for GLP-1 receptor agonists in 2023-2024
(ultimately concluding insufficient evidence for a causal link as of the
review period). The sub-domain analysis is grounded in MedDRA SMQ 20000012
"Suicide/self-injury", which represents the most defensible regulatory anchor
within our broader psychiatric group.

Scope distinction
-----------------
Broader psychiatric composite (grp_psychiatric):
    22 PTs spanning depression, anxiety, suicidality, sleep, aggression, mood.
    Project-defined; spans multiple SMQ domains. Not attributed to any single SMQ.

Suicidality sub-domain (this analysis):
    8 PTs closely aligned with MedDRA SMQ "Suicide/self-injury":
    SUICIDAL IDEATION, SUICIDAL BEHAVIOUR, SUICIDAL BEHAVIOR,
    COMPLETED SUICIDE, SUICIDE ATTEMPT, SELF-INJURIOUS BEHAVIOUR,
    SELF-INJURIOUS BEHAVIOR, SELF-INJURIOUS IDEATION
    These map directly to FDA's safety evaluation for this drug class.

Outputs
-------
    outputs/sensitivity/suicidality_subdomain/pt_level_suicidality.csv
        — PT-level ROR for each suicidality term from primary analysis
    outputs/sensitivity/suicidality_subdomain/cluster_ror_suicidality.csv
        — Cluster-level ROR (suicidality as a group) for overall/F/M strata
    qa/suicidality_summary.txt
        — Plain-language summary and regulatory context note

Usage
-----
    python src/suicidality_subdomain.py
"""

from __future__ import annotations

import csv
import math
import os
from pathlib import Path

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR   = REPO_ROOT / "outputs" / "sensitivity" / "suicidality_subdomain"
QA_DIR    = REPO_ROOT / "qa"
PRIMARY   = REPO_ROOT / "outputs" / "tables"
OUT_DIR.mkdir(parents=True, exist_ok=True)
QA_DIR.mkdir(parents=True, exist_ok=True)

# SMQ "Suicide/self-injury" aligned PTs from our psychiatric group
SUICIDALITY_PTS = {
    "SUICIDAL IDEATION",
    "SUICIDAL BEHAVIOUR",
    "SUICIDAL BEHAVIOR",
    "COMPLETED SUICIDE",
    "SUICIDE ATTEMPT",
    "SELF-INJURIOUS BEHAVIOUR",
    "SELF-INJURIOUS BEHAVIOR",
    "SELF-INJURIOUS IDEATION",
}


# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------

def norm_cdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def compute_ror(a, b, c, d):
    if min(a, b, c, d) <= 0:
        return None, None, None, None
    ror   = (a / b) / (c / d)
    se    = math.sqrt(1/a + 1/b + 1/c + 1/d)
    ln    = math.log(ror)
    ci_lo = math.exp(ln - 1.96 * se)
    ci_hi = math.exp(ln + 1.96 * se)
    z     = ln / se
    p     = float(2 * (1 - norm_cdf(abs(z))))
    return round(ror, 4), round(ci_lo, 4), round(ci_hi, 4), round(p, 6)


# ---------------------------------------------------------------------------
# Part 1: Extract PT-level results from primary ROR outputs
# ---------------------------------------------------------------------------

def extract_pt_level():
    """Pull suicidality PT rows from overall/female/male primary ROR outputs."""
    results = []
    for stratum in ["overall", "female", "male"]:
        path = PRIMARY / f"ror_{stratum}.csv"
        if not path.exists():
            print(f"  WARNING: {path} not found")
            continue
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["pt"].upper() in SUICIDALITY_PTS:
                    results.append({
                        "stratum":      stratum,
                        "pt":           row["pt"],
                        "n_exposed":    row["n_exposed"],
                        "ror":          row["ror"],
                        "ci_lower":     row["ci_lower"],
                        "ci_upper":     row["ci_upper"],
                        "bh_adjusted_p": row["bh_adjusted_p"],
                        "signal_bh":    row["signal_bh"],
                    })

    out_path = OUT_DIR / "pt_level_suicidality.csv"
    fields = ["stratum", "pt", "n_exposed", "ror", "ci_lower", "ci_upper",
              "bh_adjusted_p", "signal_bh"]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(sorted(results, key=lambda r: (r["stratum"], -float(r["ror"]))))
    print(f"PT-level results -> {out_path.name}  ({len(results)} rows)")
    return results


# ---------------------------------------------------------------------------
# Part 2: Cluster-level ROR for suicidality as a group
# ---------------------------------------------------------------------------

def compute_cluster_ror(conn):
    """
    Group-level ROR treating any suicidality PT as a case-level event.
    Computed for overall, female, and male strata.
    """
    pt_list = ", ".join(f"'{pt}'" for pt in SUICIDALITY_PTS)

    results = []
    for sex_label, sex_filter in [("overall", None), ("female", "F"), ("male", "M")]:
        sex_clause = f"AND sex = '{sex_filter}'" if sex_filter else ""

        sql = f"""
        WITH case_flags AS (
            SELECT
                primaryid,
                is_glp1,
                MAX((UPPER(pt) IN ({pt_list}))::int) AS has_suicidality
            FROM analysis_dataset
            WHERE TRUE {sex_clause}
            GROUP BY primaryid, is_glp1
        ),
        counts AS (
            SELECT
                SUM(CASE WHEN is_glp1 AND has_suicidality = 1 THEN 1 ELSE 0 END)::BIGINT AS a,
                SUM(CASE WHEN is_glp1 AND has_suicidality = 0 THEN 1 ELSE 0 END)::BIGINT AS b,
                SUM(CASE WHEN NOT is_glp1 AND has_suicidality = 1 THEN 1 ELSE 0 END)::BIGINT AS c,
                SUM(CASE WHEN NOT is_glp1 AND has_suicidality = 0 THEN 1 ELSE 0 END)::BIGINT AS d
            FROM case_flags
        )
        SELECT a, b, c, d FROM counts
        """
        cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        cur.execute(sql)
        row = cur.fetchone()
        cur.close()

        a, b, c, d = row["a"], row["b"], row["c"], row["d"]
        ror, ci_lo, ci_hi, p = compute_ror(a, b, c, d)
        signal = ci_lo is not None and ci_lo > 1.0

        results.append({
            "stratum":   sex_label,
            "n_glp1_cases_with_suicidality": a,
            "n_glp1_cases_without":          b,
            "n_nonglp1_cases_with":          c,
            "n_nonglp1_cases_without":        d,
            "ror":       ror,
            "ci_lower":  ci_lo,
            "ci_upper":  ci_hi,
            "p_value":   p,
            "signal_ci": signal,
        })
        print(f"  {sex_label:8s}: n_exposed={a}  ROR={ror}  95%CI [{ci_lo}, {ci_hi}]  p={p}  signal={signal}")

    out_path = OUT_DIR / "cluster_ror_suicidality.csv"
    fields = ["stratum", "n_glp1_cases_with_suicidality", "n_glp1_cases_without",
              "n_nonglp1_cases_with", "n_nonglp1_cases_without",
              "ror", "ci_lower", "ci_upper", "p_value", "signal_ci"]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(results)
    print(f"Cluster ROR -> {out_path.name}")
    return results


# ---------------------------------------------------------------------------
# Part 3: QA summary
# ---------------------------------------------------------------------------

def write_summary(pt_results, cluster_results):
    lines = [
        "Suicidality Sub-Domain Analysis — Summary",
        "=" * 60,
        "",
        "Scope",
        "-----",
        "This analysis isolates 8 PTs closely aligned with MedDRA SMQ",
        "'Suicide/self-injury' (SMQ 20000012) from the broader 22-PT",
        "project-defined psychiatric composite (grp_psychiatric).",
        "",
        "Sub-domain PTs:",
    ] + [f"  - {pt}" for pt in sorted(SUICIDALITY_PTS)] + [
        "",
        "Regulatory context: FDA evaluated suicidality signal for GLP-1",
        "class in 2023-2024. This sub-domain is the most defensible",
        "regulatory anchor within our psychiatric grouping.",
        "",
        "Cluster-level ROR (suicidality as a group)",
        "-" * 60,
        f"{'Stratum':<10} {'n_exposed':>10} {'ROR':>8} {'CI_lo':>8} {'CI_hi':>8} {'Signal':>8}",
    ]
    for r in cluster_results:
        lines.append(
            f"{r['stratum']:<10} {r['n_glp1_cases_with_suicidality']:>10,} "
            f"{r['ror'] or 'N/A':>8} {r['ci_lower'] or 'N/A':>8} "
            f"{r['ci_upper'] or 'N/A':>8} {str(r['signal_ci']):>8}"
        )
    lines += [
        "",
        "PT-level signals (primary analysis, BH-adjusted)",
        "-" * 60,
    ]
    for r in pt_results:
        lines.append(
            f"  [{r['stratum']:<8}] {r['pt']:<35} ROR={r['ror']:>8}  "
            f"n={r['n_exposed']:>5}  signal={r['signal_bh']}"
        )
    lines += [
        "",
        "Interpretation caution",
        "-" * 60,
        "ROR < 1 for suicidality cluster is consistent with the FDA's",
        "2024 conclusion that GLP-1 therapies do not appear to increase",
        "suicidality risk at the population level. However, FAERS cannot",
        "establish or exclude causal relationships. This is a signal-",
        "detection finding only. The cluster-level ROR should be",
        "presented with explicit notation that it is SMQ-aligned but",
        "not an exact SMQ replication (no SMQ license in this project).",
    ]

    qa_path = QA_DIR / "suicidality_summary.txt"
    with open(qa_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    for line in lines:
        print(line)
    print(f"Summary -> {qa_path}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise SystemExit("DATABASE_URL not set.")

    print("=== Part 1: PT-level extraction ===")
    pt_results = extract_pt_level()

    print("\n=== Part 2: Cluster-level ROR ===")
    conn = psycopg2.connect(db_url)
    cluster_results = compute_cluster_ror(conn)
    conn.close()

    print("\n=== Part 3: Summary ===")
    write_summary(pt_results, cluster_results)
    print("\nSuicidality sub-domain analysis complete.")


if __name__ == "__main__":
    main()
