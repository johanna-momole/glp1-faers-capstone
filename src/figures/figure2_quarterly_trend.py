"""
figure2_quarterly_trend.py
===========================
Figure 2: Quarterly GLP-1 report volume + consumer reporter percentage.

Left axis  (bars)  : GLP-1 unique cases per quarter
Right axis (line)  : % consumer reporters among GLP-1 cases
Annotations        : key FDA approval events

Input : qa/stimulated_reporting_quarterly.csv
Output: outputs/figures/figure2_quarterly_trend.png  (300 dpi)
        outputs/figures/figure2_quarterly_trend.pdf

Usage
-----
    python src/figures/figure2_quarterly_trend.py
"""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
IN_FILE   = REPO_ROOT / "qa" / "stimulated_reporting_quarterly.csv"
OUT_DIR   = REPO_ROOT / "outputs" / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Key FDA approval/event dates (quarter label, event text, y-position for label)
EVENTS = [
    ("2021Q2", "Wegovy\napproved\n(Jun 2021)",   0.55),
    ("2022Q2", "Mounjaro\napproved\n(May 2022)", 0.55),
    ("2023Q4", "Zepbound\napproved\n(Nov 2023)", 0.55),
]

BAR_COLOR_HP  = "#4477AA"   # health professional — blue
BAR_COLOR_CN  = "#EE6677"   # consumer — red/pink
BAR_COLOR_OT  = "#AAAAAA"   # other/unknown — grey
LINE_COLOR    = "#AA3377"   # consumer % line — purple


def load_data():
    rows = []
    with open(IN_FILE, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({
                "quarter":    r["quarter"],
                "glp1_total": int(r["glp1_total"]),
                "hp":         int(r["glp1_health_professional"]),
                "consumer":   int(r["glp1_consumer"]),
                "other":      int(r["glp1_other_or_unknown"]) + int(r["glp1_missing"]),
                "pct_cn":     float(r["pct_consumer_glp1"]) if r["pct_consumer_glp1"] else 0.0,
            })
    return sorted(rows, key=lambda r: r["quarter"])


def make_figure(rows):
    quarters  = [r["quarter"] for r in rows]
    totals    = [r["glp1_total"] for r in rows]
    hp_counts = [r["hp"]       for r in rows]
    cn_counts = [r["consumer"] for r in rows]
    ot_counts = [r["other"]    for r in rows]
    pct_cn    = [r["pct_cn"]   for r in rows]
    x = np.arange(len(quarters))

    fig, ax1 = plt.subplots(figsize=(12, 5.5))
    ax2 = ax1.twinx()

    width = 0.65
    bars_hp = ax1.bar(x, hp_counts, width, color=BAR_COLOR_HP,  label="Health professional", zorder=2)
    bars_cn = ax1.bar(x, cn_counts, width, bottom=hp_counts,
                      color=BAR_COLOR_CN, label="Consumer", zorder=2)
    bottoms_ot = [h + c for h, c in zip(hp_counts, cn_counts)]
    bars_ot = ax1.bar(x, ot_counts, width, bottom=bottoms_ot,
                      color=BAR_COLOR_OT, label="Other / unknown", zorder=2)

    line = ax2.plot(x, pct_cn, color=LINE_COLOR, lw=2, marker="o",
                    markersize=5, zorder=3, label="Consumer % (right axis)")

    ax1.set_xlabel("Quarter", fontsize=11)
    ax1.set_ylabel("Unique GLP-1 cases (deduplicated)", fontsize=11)
    ax2.set_ylabel("Consumer reporter %", fontsize=11, color=LINE_COLOR)
    ax2.tick_params(axis="y", labelcolor=LINE_COLOR)
    ax2.set_ylim(0, 100)
    ax2.yaxis.set_major_formatter(mticker.PercentFormatter())

    ax1.set_xticks(x)
    ax1.set_xticklabels(quarters, rotation=45, ha="right", fontsize=8)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{int(v):,}"))

    # Annotation: FDA events
    q_idx = {q: i for i, q in enumerate(quarters)}
    y_top = max(totals)
    for q_label, text, frac in EVENTS:
        if q_label not in q_idx:
            continue
        xi = q_idx[q_label]
        ax1.axvline(xi, color="#444444", lw=1, ls=":", zorder=1)
        ax1.text(xi + 0.05, y_top * frac, text,
                 fontsize=7, color="#333333", va="top",
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#CCCCCC", alpha=0.85))

    # Legends
    handles1, labels1 = ax1.get_legend_handles_labels()
    handles2 = [line[0]]
    ax1.legend(handles1 + handles2,
               labels1 + ["Consumer % (right axis)"],
               loc="upper left", fontsize=8, framealpha=0.85)

    ax1.set_title(
        "Quarterly GLP-1 Report Volume and Consumer Reporter Composition\n"
        "FAERS Q1 2021 – Q4 2024 (Deduplicated cases)",
        fontsize=11, pad=10
    )
    fig.text(
        0.5, 0.0,
        "Reporter type based on FAERS occupation code (occp_cod). "
        "Consumer-heavy reporting and volume surges following product approvals\n"
        "are consistent with notoriety-driven (stimulated) reporting — "
        "a recognized limitation in spontaneous pharmacovigilance data.",
        ha="center", fontsize=7.5, color="#555555", style="italic"
    )

    plt.tight_layout(rect=[0, 0.06, 1, 1])

    for ext in ["png", "pdf"]:
        p = OUT_DIR / f"figure2_quarterly_trend.{ext}"
        fig.savefig(p, dpi=300, bbox_inches="tight")
        print(f"Saved: {p}")

    plt.close(fig)


def main():
    rows = load_data()
    print(f"Loaded {len(rows)} quarters")
    make_figure(rows)


if __name__ == "__main__":
    main()
