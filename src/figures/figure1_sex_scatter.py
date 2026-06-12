"""
figure1_sex_scatter.py
======================
Figure 1: Female vs Male ROR comparison scatter plot.

Each point = one MedDRA Preferred Term jointly evaluable in both strata.
X-axis : log10(ROR_female)
Y-axis : log10(ROR_male)
Reference line: y = x (equal disproportionality in both sexes)
Color  : signal classification
Labels : top named PTs per non-"shared" category

Input : outputs/tables/sex_difference_test.csv
Output: outputs/figures/figure1_sex_scatter.png  (300 dpi, publication-ready)
        outputs/figures/figure1_sex_scatter.pdf  (vector, for slides/LaTeX)

Usage
-----
    python src/figures/figure1_sex_scatter.py
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
IN_FILE   = REPO_ROOT / "outputs" / "tables" / "sex_difference_test.csv"
OUT_DIR   = REPO_ROOT / "outputs" / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Color palette — colorblind-safe
COLORS = {
    "shared":                    "#999999",   # grey
    "female-dominant":           "#CC3311",   # red
    "male-dominant":             "#0077BB",   # blue
    "female-only-tested":        "#EE7733",   # orange
    "male-only-tested":          "#33BBEE",   # cyan
    "neither":                   "#DDDDDD",   # light grey (background)
}

ALPHAS = {
    "shared":             0.25,
    "neither":            0.10,
    "female-dominant":    0.85,
    "male-dominant":      0.85,
    "female-only-tested": 0.65,
    "male-only-tested":   0.65,
}

SIZES = {
    "shared":             18,
    "neither":            8,
    "female-dominant":    60,
    "male-dominant":      60,
    "female-only-tested": 35,
    "male-only-tested":   35,
}

LABELS_PER_CAT = 5   # number of PTs to label per non-shared category


def load_data():
    rows = []
    with open(IN_FILE, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ror_f = r.get("ror_female")
            ror_m = r.get("ror_male")
            if not ror_f or not ror_m:
                continue
            ror_f, ror_m = float(ror_f), float(ror_m)
            if ror_f <= 0 or ror_m <= 0:
                continue
            rows.append({
                "pt":             r["pt"],
                "log_ror_f":      math.log10(ror_f),
                "log_ror_m":      math.log10(ror_m),
                "ror_f":          ror_f,
                "ror_m":          ror_m,
                "z":              float(r["z_sex_diff"]) if r["z_sex_diff"] else 0,
                "classification": r["signal_classification"],
                "n_exposed_f":    int(r["n_exposed_female"]) if r["n_exposed_female"] else 0,
            })
    return rows


def select_labels(rows, cat, n=LABELS_PER_CAT):
    """Pick top n PTs in category by |z|, avoiding label overlap by spacing."""
    subset = [r for r in rows if r["classification"] == cat]
    subset.sort(key=lambda r: abs(r["z"]), reverse=True)
    return subset[:n]


def make_figure(rows):
    fig, ax = plt.subplots(figsize=(8, 7))

    # Plot order: neither first (background), then others on top
    order = ["neither", "shared", "female-only-tested", "male-only-tested",
             "female-dominant", "male-dominant"]

    for cat in order:
        subset = [r for r in rows if r["classification"] == cat]
        if not subset:
            continue
        xs = [r["log_ror_f"] for r in subset]
        ys = [r["log_ror_m"] for r in subset]
        ax.scatter(xs, ys,
                   c=COLORS.get(cat, "#AAAAAA"),
                   s=SIZES.get(cat, 18),
                   alpha=ALPHAS.get(cat, 0.4),
                   linewidths=0,
                   zorder={"neither": 1, "shared": 2}.get(cat, 3),
                   label=None)   # legend added manually below

    # Reference line y = x
    all_vals = [r["log_ror_f"] for r in rows] + [r["log_ror_m"] for r in rows]
    vmin, vmax = min(all_vals) - 0.1, max(all_vals) + 0.1
    ax.plot([vmin, vmax], [vmin, vmax], color="#444444", lw=0.8, ls="--",
            zorder=4, label="Equal disproportionality (ROR_F = ROR_M)")

    # Axis labels and zero lines
    ax.axhline(0, color="#AAAAAA", lw=0.5, zorder=0)
    ax.axvline(0, color="#AAAAAA", lw=0.5, zorder=0)
    ax.set_xlabel("log₁₀ ROR (female stratum)", fontsize=12)
    ax.set_ylabel("log₁₀ ROR (male stratum)", fontsize=12)
    ax.set_xlim(vmin, vmax)
    ax.set_ylim(vmin, vmax)

    # Annotations: label top PTs in each highlighted category
    label_cats = {
        "female-dominant":    ("right", "bottom", COLORS["female-dominant"]),
        "male-dominant":      ("left",  "top",    COLORS["male-dominant"]),
        "female-only-tested": ("right", "bottom", COLORS["female-only-tested"]),
        "male-only-tested":   ("left",  "top",    COLORS["male-only-tested"]),
    }
    texts = []
    for cat, (ha, va, color) in label_cats.items():
        for r in select_labels(rows, cat):
            short = r["pt"][:40] + ("…" if len(r["pt"]) > 40 else "")
            t = ax.annotate(
                short,
                xy=(r["log_ror_f"], r["log_ror_m"]),
                xytext=(6, 3), textcoords="offset points",
                fontsize=5.5, color=color,
                ha="left", va="bottom",
            )
            texts.append(t)

    # Legend
    legend_handles = [
        mpatches.Patch(color=COLORS["shared"],             label="Shared (no significant sex difference)"),
        mpatches.Patch(color=COLORS["female-dominant"],    label="Female-dominant (BH-sig sex difference, ROR_F > ROR_M)"),
        mpatches.Patch(color=COLORS["male-dominant"],      label="Male-dominant (BH-sig sex difference, ROR_M > ROR_F)"),
        mpatches.Patch(color=COLORS["female-only-tested"], label="Female-only-tested"),
        mpatches.Patch(color=COLORS["male-only-tested"],   label="Male-only-tested"),
        mpatches.Patch(color=COLORS["neither"],            label="Not a signal in either stratum"),
        plt.Line2D([0], [0], color="#444444", lw=0.8, ls="--", label="Equal disproportionality"),
    ]
    ax.legend(handles=legend_handles, fontsize=7, loc="upper left",
              framealpha=0.85, edgecolor="#CCCCCC")

    ax.set_title(
        "Female vs Male Reporting Odds Ratios — GLP-1 Therapies in FAERS\n"
        "(Q1 2021 – Q4 2024, BH-adjusted signals, jointly evaluable PTs only)",
        fontsize=10, pad=10
    )

    fig.text(0.5, 0.01,
             "Each point = one MedDRA Preferred Term. Points above the dashed line are "
             "disproportionately reported more in males; below in females.\n"
             "Only PTs with ≥3 GLP-1 cases in both strata are shown. "
             "Hypothesis-generating signal detection only — not causal inference.",
             ha="center", fontsize=7, color="#555555", style="italic",
             wrap=True)

    plt.tight_layout(rect=[0, 0.05, 1, 1])

    for ext in ["png", "pdf"]:
        p = OUT_DIR / f"figure1_sex_scatter.{ext}"
        fig.savefig(p, dpi=300, bbox_inches="tight")
        print(f"Saved: {p}")

    plt.close(fig)


def main():
    rows = load_data()
    print(f"Loaded {len(rows):,} jointly evaluable PTs")
    make_figure(rows)


if __name__ == "__main__":
    main()
