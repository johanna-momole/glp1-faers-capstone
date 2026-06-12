"""
sex_difference_test.py
======================
Formal Z-test comparing female vs male log-ROR for each MedDRA PT,
followed by BH FDR correction and conservative, publication-safe signal
classification.

Method
------
For each PT evaluable in both female and male ROR outputs (n_exposed >= min_n
in each stratum):

    SE_stratum = sqrt(1/a + 1/b + 1/c + 1/d)   (exact from 2×2 cell counts)
    Z = (ln ROR_F - ln ROR_M) / sqrt(SE_F² + SE_M²)
    p_sex_diff = two-sided normal p-value
    BH correction applied across all tested PTs.

Refined signal classification taxonomy
---------------------------------------
Applied ONLY to PTs that are a BH-adjusted signal in at least one stratum.

  shared               Both-sex signal; sex-difference test NOT significant
                       (bh_p_sex_diff >= 0.05). Cannot distinguish whether
                       the true magnitude differs.

  female-dominant      BH-signal in both sexes; sex difference IS significant
                       (bh_p_sex_diff < 0.05); ROR_F > ROR_M.
                       Interpretation: disproportionality is meaningfully
                       higher in females, not merely a count artifact.

  male-dominant        BH-signal in both sexes; sex difference significant;
                       ROR_M > ROR_F.

  female-only-tested   Tested in both strata (n_exposed >= min_n in each);
                       BH-signal in female stratum only.
                       Male stratum had enough cases to evaluate but did not
                       generate a signal.

  male-only-tested     Tested in both strata; BH-signal in male stratum only.

  female-only-not-evaluable
                       BH-signal in female stratum; PT is absent from male
                       ROR output or below count threshold in male stratum.
                       The male-stratum evidence is insufficient to evaluate.
                       This is the weakest classification — use with caution.

  male-only-not-evaluable
                       BH-signal in male stratum; PT not evaluable in female.

PTs with no signal in either stratum are included in the full test output
as "neither" but excluded from signal_classification.csv.

Outputs
-------
    outputs/tables/sex_difference_test.csv     full test results (all tested PTs)
    outputs/tables/signal_classification.csv   signal-bearing PTs with category
    qa/sex_diff_summary.txt                    plain-language summary

Usage
-----
    python src/sex_difference_test.py
    python src/sex_difference_test.py --min-n 5
"""

from __future__ import annotations

import argparse
import csv
import logging
import math
from collections import Counter
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR   = REPO_ROOT / "outputs" / "tables"
QA_DIR    = REPO_ROOT / "qa"

# Ordered for display / sorting
CLASSIFICATION_ORDER = [
    "shared",
    "female-dominant",
    "male-dominant",
    "female-only-tested",
    "male-only-tested",
    "female-only-not-evaluable",
    "male-only-not-evaluable",
    "neither",
]


# ---------------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------------

def norm_cdf(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bh_adjust(p_values: list[float]) -> list[float]:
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


def load_ror_csv(path: Path) -> dict[str, dict]:
    """Load ror_*.csv into dict keyed by pt. Includes ALL rows."""
    rows = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows[row["pt"]] = {
                "n_exposed": int(row["n_exposed"]),
                "n_b":       int(row["n_b"]),
                "n_c":       int(row["n_c"]),
                "n_d":       int(row["n_d"]),
                "ror":       float(row["ror"]),
                "ci_lower":  float(row["ci_lower"]),
                "ci_upper":  float(row["ci_upper"]),
                "signal_bh": row.get("signal_bh", "False").strip() == "True",
            }
    return rows


# ---------------------------------------------------------------------------
# Core test
# ---------------------------------------------------------------------------

def run(min_n: int = 3) -> tuple[list[dict], list[dict]]:
    """
    Returns (tested_records, not_evaluable_records).
    tested_records   : PTs with n_exposed >= min_n in BOTH strata (Z-test run)
    not_evaluable    : signal-bearing PTs absent from one stratum or below min_n
    """
    female = load_ror_csv(OUT_DIR / "ror_female.csv")
    male   = load_ror_csv(OUT_DIR / "ror_male.csv")

    all_pts_with_signal = set(
        pt for pt, d in female.items() if d["signal_bh"]
    ) | set(
        pt for pt, d in male.items() if d["signal_bh"]
    )

    # --- Shared PTs: run Z-test ---
    shared_pts = sorted(
        pt for pt in female if pt in male
        and female[pt]["n_exposed"] >= min_n
        and male[pt]["n_exposed"] >= min_n
    )
    log.info(f"PTs in female ROR:              {len(female):,}")
    log.info(f"PTs in male ROR:                {len(male):,}")
    log.info(f"Jointly evaluable (n>={min_n} each):  {len(shared_pts):,}")

    tested = []
    for pt in shared_pts:
        f = female[pt]
        m = male[pt]
        a_f, b_f, c_f, d_f = f["n_exposed"], f["n_b"], f["n_c"], f["n_d"]
        a_m, b_m, c_m, d_m = m["n_exposed"], m["n_b"], m["n_c"], m["n_d"]

        if min(a_f, b_f, c_f, d_f, a_m, b_m, c_m, d_m) <= 0:
            continue

        se_f = math.sqrt(1/a_f + 1/b_f + 1/c_f + 1/d_f)
        se_m = math.sqrt(1/a_m + 1/b_m + 1/c_m + 1/d_m)
        ln_diff = math.log(f["ror"]) - math.log(m["ror"])
        se_diff = math.sqrt(se_f**2 + se_m**2)
        z = ln_diff / se_diff
        p_sex = float(2 * (1 - norm_cdf(abs(z))))

        tested.append({
            "pt": pt,
            "evaluable_in_both": True,
            "ror_female":       f["ror"],
            "ci_lower_female":  f["ci_lower"],
            "ci_upper_female":  f["ci_upper"],
            "n_exposed_female": a_f,
            "signal_bh_female": f["signal_bh"],
            "ror_male":         m["ror"],
            "ci_lower_male":    m["ci_lower"],
            "ci_upper_male":    m["ci_upper"],
            "n_exposed_male":   a_m,
            "signal_bh_male":   m["signal_bh"],
            "ror_ratio_f_over_m": round(f["ror"] / m["ror"], 4) if m["ror"] > 0 else None,
            "z_sex_diff":       round(z, 4),
            "p_sex_diff":       p_sex,
            "bh_p_sex_diff":    None,   # filled after BH
            "signal_classification": None,
        })

    # BH over all tested PTs
    p_vals = [r["p_sex_diff"] for r in tested]
    adj = bh_adjust(p_vals)
    for r, a in zip(tested, adj):
        r["bh_p_sex_diff"] = round(a, 6)

    # Classify tested PTs
    for r in tested:
        sig_f = r["signal_bh_female"]
        sig_m = r["signal_bh_male"]
        sex_sig = r["bh_p_sex_diff"] < 0.05

        if sig_f and sig_m:
            if not sex_sig:
                r["signal_classification"] = "shared"
            elif r["ror_female"] > r["ror_male"]:
                r["signal_classification"] = "female-dominant"
            else:
                r["signal_classification"] = "male-dominant"
        elif sig_f:
            r["signal_classification"] = "female-only-tested"
        elif sig_m:
            r["signal_classification"] = "male-only-tested"
        else:
            r["signal_classification"] = "neither"

    # --- Not-evaluable PTs: signal in one sex, other not testable ---
    tested_pts = {r["pt"] for r in tested}
    not_evaluable = []

    for pt, d in female.items():
        if not d["signal_bh"]:
            continue
        if pt in tested_pts:
            continue  # already handled above
        # Signal in female, not evaluable in male
        m = male.get(pt)
        not_evaluable.append({
            "pt": pt,
            "evaluable_in_both": False,
            "ror_female":        d["ror"],
            "ci_lower_female":   d["ci_lower"],
            "ci_upper_female":   d["ci_upper"],
            "n_exposed_female":  d["n_exposed"],
            "signal_bh_female":  True,
            "ror_male":          m["ror"] if m else None,
            "ci_lower_male":     m["ci_lower"] if m else None,
            "ci_upper_male":     m["ci_upper"] if m else None,
            "n_exposed_male":    m["n_exposed"] if m else None,
            "signal_bh_male":    m["signal_bh"] if m else None,
            "ror_ratio_f_over_m": None,
            "z_sex_diff":        None,
            "p_sex_diff":        None,
            "bh_p_sex_diff":     None,
            "signal_classification": "female-only-not-evaluable",
        })

    for pt, d in male.items():
        if not d["signal_bh"]:
            continue
        if pt in tested_pts:
            continue
        if pt in {r["pt"] for r in not_evaluable}:
            continue  # female-only already handled (shouldn't overlap, but guard)
        f2 = female.get(pt)
        not_evaluable.append({
            "pt": pt,
            "evaluable_in_both": False,
            "ror_female":        f2["ror"] if f2 else None,
            "ci_lower_female":   f2["ci_lower"] if f2 else None,
            "ci_upper_female":   f2["ci_upper"] if f2 else None,
            "n_exposed_female":  f2["n_exposed"] if f2 else None,
            "signal_bh_female":  f2["signal_bh"] if f2 else None,
            "ror_male":          d["ror"],
            "ci_lower_male":     d["ci_lower"],
            "ci_upper_male":     d["ci_upper"],
            "n_exposed_male":    d["n_exposed"],
            "signal_bh_male":    True,
            "ror_ratio_f_over_m": None,
            "z_sex_diff":        None,
            "p_sex_diff":        None,
            "bh_p_sex_diff":     None,
            "signal_classification": "male-only-not-evaluable",
        })

    return tested, not_evaluable


# ---------------------------------------------------------------------------
# Write outputs
# ---------------------------------------------------------------------------

FIELDS = [
    "pt", "evaluable_in_both",
    "ror_female", "ci_lower_female", "ci_upper_female",
    "n_exposed_female", "signal_bh_female",
    "ror_male", "ci_lower_male", "ci_upper_male",
    "n_exposed_male", "signal_bh_male",
    "ror_ratio_f_over_m", "z_sex_diff", "p_sex_diff", "bh_p_sex_diff",
    "signal_classification",
]


def write_outputs(tested: list[dict], not_evaluable: list[dict]):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)

    all_records = tested + not_evaluable

    # Full test output (tested PTs only, sorted by |z|)
    full_path = OUT_DIR / "sex_difference_test.csv"
    with open(full_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(sorted(
            tested,
            key=lambda r: abs(r["z_sex_diff"]) if r["z_sex_diff"] else 0,
            reverse=True
        ))
    log.info(f"Full test results ({len(tested):,} tested PTs) → {full_path.name}")

    # Signal classification (signal-bearing PTs only, all categories)
    classified = [r for r in all_records if r["signal_classification"] != "neither"]
    class_path = OUT_DIR / "signal_classification.csv"
    with open(class_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(sorted(
            classified,
            key=lambda r: (
                CLASSIFICATION_ORDER.index(r["signal_classification"]),
                -(r["z_sex_diff"] or 0)
            )
        ))
    log.info(f"Signal classification ({len(classified):,} signal-bearing PTs) → {class_path.name}")

    # Summary
    cats_tested = Counter(r["signal_classification"] for r in tested)
    cats_ne     = Counter(r["signal_classification"] for r in not_evaluable)

    n_sex_sig = sum(1 for r in tested if r["bh_p_sex_diff"] is not None and r["bh_p_sex_diff"] < 0.05)

    lines = [
        "Sex Difference Test — Summary",
        "=" * 60,
        "",
        f"PTs in female ROR output:               {sum(1 for _ in load_ror_csv(OUT_DIR / 'ror_female.csv')):,}",
        f"PTs in male ROR output:                 {sum(1 for _ in load_ror_csv(OUT_DIR / 'ror_male.csv')):,}",
        f"Jointly evaluable (n_exposed >= 3 each): {len(tested):,}",
        f"BH-significant sex difference:           {n_sex_sig:,}",
        "",
        "Signal classification counts",
        "-" * 60,
        "",
        "Jointly tested in both strata:",
        f"  shared                       : {cats_tested.get('shared', 0):>5}",
        f"  female-dominant              : {cats_tested.get('female-dominant', 0):>5}",
        f"  male-dominant                : {cats_tested.get('male-dominant', 0):>5}",
        f"  female-only-tested           : {cats_tested.get('female-only-tested', 0):>5}",
        f"  male-only-tested             : {cats_tested.get('male-only-tested', 0):>5}",
        f"  neither (not a signal either): {cats_tested.get('neither', 0):>5}",
        "",
        "Not jointly evaluable (one stratum below count threshold or absent):",
        f"  female-only-not-evaluable    : {cats_ne.get('female-only-not-evaluable', 0):>5}",
        f"  male-only-not-evaluable      : {cats_ne.get('male-only-not-evaluable', 0):>5}",
        "",
        "Classification definitions",
        "-" * 60,
        "  shared               : BH-signal in both; no significant sex difference",
        "  female-dominant      : BH-signal in both; bh_p_sex_diff < 0.05; ROR_F > ROR_M",
        "  male-dominant        : BH-signal in both; bh_p_sex_diff < 0.05; ROR_M > ROR_F",
        "  female-only-tested   : Tested in both; signal only in female stratum",
        "  male-only-tested     : Tested in both; signal only in male stratum",
        "  female-only-not-evaluable : Female signal; male stratum not evaluable",
        "  male-only-not-evaluable   : Male signal; female stratum not evaluable",
        "",
        "Note: female/male-only-not-evaluable categories cannot exclude the",
        "possibility that a signal exists in the unevaluable stratum. Present",
        "these with explicit caveats in manuscripts and presentations.",
    ]

    qa_path = QA_DIR / "sex_diff_summary.txt"
    with open(qa_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    for line in lines:
        log.info(line)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-n", type=int, default=3)
    args = parser.parse_args()

    tested, not_evaluable = run(min_n=args.min_n)
    write_outputs(tested, not_evaluable)
    log.info("Sex difference test complete.")


if __name__ == "__main__":
    main()
