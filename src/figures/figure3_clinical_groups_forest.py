"""
figure3_clinical_groups_forest.py
==================================
Figure 3: Side-by-side forest plot of ROR for pre-specified clinical groups,
female and male strata.

Each group (GI, pancreatitis, gallbladder, hypoglycemia, renal, psychiatric,
cardiovascular) is represented as a row. Two CI bars are plotted side-by-side:
one for the female stratum and one for the male stratum.

Group-level ROR is computed case-level from the analysis_dataset:
  A case is counted as "having the event" if ANY of its rows has the group
  flag = TRUE. This avoids double-counting cases with multiple PTs in a group.

Comparator: non-GLP-1 cases in the same sex stratum.

Input  : live PostgreSQL database (analysis_dataset)
Output : outputs/figures/figure3_clinical_groups_forest.png (300 dpi)
         outputs/figures/figure3_clinical_groups_forest.pdf
         qa/group_level_ror.csv   (intermediate for audit/tables)

Usage
-----
    python src/figures/figure3_clinical_groups_forest.py
"""

from __future__ import annotations

import csv
import math
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.lines as mlines
import numpy as np
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
OUT_DIR   = REPO_ROOT / "outputs" / "figures"
QA_DIR    = REPO_ROOT / "qa"
OUT_DIR.mkdir(parents=True, exist_ok=True)
QA_DIR.mkdir(parents=True, exist_ok=True)

GROUPS = [
    ("grp_gi",              "Gastrointestinal"),
    ("grp_pancreatitis",    "Pancreatitis"),
    ("grp_gallbladder",     "Gallbladder / Biliary"),
    ("grp_hypoglycemia",    "Hypoglycemia"),
    ("grp_renal",           "Renal"),
    ("grp_psychiatric",     "Psychiatric"),
    ("grp_cardiovascular",  "Cardiovascular"),
]

COLOR_F = "#CC3311"   # female — red
COLOR_M = "#0077BB"   # male — blue
OFFSET  = 0.18        # vertical offset between F and M bars


def norm_cdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def compute_ror(a, b, c, d):
    """Compute ROR, 95% CI, and p-value from 2×2 counts."""
    if min(a, b, c, d) <= 0:
        return None, None, None, None
    ror = (a / b) / (c / d)
    se  = math.sqrt(1/a + 1/b + 1/c + 1/d)
    ln  = math.log(ror)
    ci_lo = math.exp(ln - 1.96 * se)
    ci_hi = math.exp(ln + 1.96 * se)
    z     = ln / se
    p     = float(2 * (1 - norm_cdf(abs(z))))
    return round(ror, 4), round(ci_lo, 4), round(ci_hi, 4), round(p, 6)


def query_group_ror(conn, grp_col: str, sex_filter: str | None) -> dict:
    """
    Compute group-level ROR for one group × one sex stratum.
    Returns dict with a, b, c, d, ror, ci_lower, ci_upper, p_value.
    """
    sex_clause = f"AND sex = '{sex_filter}'" if sex_filter else ""

    # Case-level aggregation: did this primaryid have the group event?
    sql = f"""
    WITH case_flags AS (
        SELECT
            primaryid,
            is_glp1,
            MAX({grp_col}::int) AS has_event
        FROM analysis_dataset
        WHERE TRUE {sex_clause}
        GROUP BY primaryid, is_glp1
    ),
    counts AS (
        SELECT
            SUM(CASE WHEN is_glp1 AND has_event = 1 THEN 1 ELSE 0 END)::BIGINT AS a,
            SUM(CASE WHEN is_glp1 AND has_event = 0 THEN 1 ELSE 0 END)::BIGINT AS b,
            SUM(CASE WHEN NOT is_glp1 AND has_event = 1 THEN 1 ELSE 0 END)::BIGINT AS c,
            SUM(CASE WHEN NOT is_glp1 AND has_event = 0 THEN 1 ELSE 0 END)::BIGINT AS d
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
    return {"a": a, "b": b, "c": c, "d": d,
            "ror": ror, "ci_lower": ci_lo, "ci_upper": ci_hi, "p_value": p}


def run_all(conn):
    results = []
    for grp_col, grp_label in GROUPS:
        print(f"  Computing: {grp_label}")
        for sex, sex_label in [("F", "female"), ("M", "male")]:
            r = query_group_ror(conn, grp_col, sex)
            r.update({"group": grp_label, "grp_col": grp_col, "sex": sex_label})
            results.append(r)
    return results


def write_qa(results):
    qa_path = QA_DIR / "group_level_ror.csv"
    fields = ["group", "sex", "a", "b", "c", "d", "ror", "ci_lower", "ci_upper", "p_value"]
    with open(qa_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(results)
    print(f"Group ROR table -> {qa_path}")
    return qa_path


def make_figure(results):
    # Index by group × sex
    data = {}
    for r in results:
        data[(r["group"], r["sex"])] = r

    groups = [label for _, label in GROUPS]
    n = len(groups)
    y_pos = np.arange(n)

    fig, ax = plt.subplots(figsize=(9, 5.5))

    legend_handles = []

    for i, grp_label in enumerate(groups):
        for j, (sex, color, offset) in enumerate([
            ("female", COLOR_F, +OFFSET),
            ("male",   COLOR_M, -OFFSET),
        ]):
            r = data.get((grp_label, sex))
            if r is None or r["ror"] is None:
                continue

            ror_v  = r["ror"]
            ci_lo  = r["ci_lower"]
            ci_hi  = r["ci_upper"]
            y      = y_pos[i] + offset

            # Error bars in log space, displayed in linear space
            ax.errorbar(
                ror_v, y,
                xerr=[[ror_v - ci_lo], [ci_hi - ror_v]],
                fmt="o", color=color,
                markersize=7, capsize=4, lw=1.5, capthick=1.5,
                zorder=3
            )

            # Annotate n_exposed and ROR text
            ax.text(
                ci_hi + 0.03, y,
                f"  n={r['a']:,}  ROR={ror_v:.2f} ({ci_lo:.2f}–{ci_hi:.2f})",
                va="center", ha="left", fontsize=7, color=color
            )

    # Reference line at ROR = 1
    ax.axvline(1.0, color="#444444", lw=1, ls="--", zorder=1)

    # Y-axis labels
    ax.set_yticks(y_pos)
    ax.set_yticklabels(groups, fontsize=10)
    ax.set_xlabel("Reporting Odds Ratio (95% CI)", fontsize=11)
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        lambda x, _: f"{x:.1f}" if x < 10 else f"{x:.0f}"
    ))
    ax.set_xlim(left=0.5)

    # Invert y-axis so first group is at top
    ax.invert_yaxis()

    # Legend
    legend_handles = [
        mlines.Line2D([], [], color=COLOR_F, marker="o", lw=1.5,
                      markersize=7, label="Female"),
        mlines.Line2D([], [], color=COLOR_M, marker="o", lw=1.5,
                      markersize=7, label="Male"),
        mlines.Line2D([], [], color="#444444", lw=1, ls="--", label="ROR = 1 (no disproportionality)"),
    ]
    ax.legend(handles=legend_handles, fontsize=9, loc="lower right", framealpha=0.85)

    ax.set_title(
        "Pre-Specified Clinical Group Signals — Female vs Male\n"
        "GLP-1 Therapies, FAERS Q1 2021 – Q4 2024",
        fontsize=11, pad=10
    )
    ax.grid(axis="x", color="#EEEEEE", zorder=0)

    fig.text(
        0.5, 0.0,
        "Group-level ROR computed at the case level (a case counts once per group regardless "
        "of number of PTs). Comparator = all non-GLP-1 cases in the same sex stratum.\n"
        "Results are disproportionality signals only — not incidence or causal estimates.",
        ha="center", fontsize=7.5, color="#555555", style="italic"
    )

    plt.tight_layout(rect=[0, 0.07, 1, 1])

    for ext in ["png", "pdf"]:
        p = OUT_DIR / f"figure3_clinical_groups_forest.{ext}"
        fig.savefig(p, dpi=300, bbox_inches="tight")
        print(f"Saved: {p}")

    plt.close(fig)


def main():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise SystemExit("DATABASE_URL not set.")
    conn = psycopg2.connect(db_url)

    print("Computing group-level ROR from analysis_dataset...")
    results = run_all(conn)
    conn.close()

    write_qa(results)
    make_figure(results)
    print("Figure 3 complete.")


if __name__ == "__main__":
    main()
