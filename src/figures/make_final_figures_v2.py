"""
make_final_figures_v2.py
========================
Improved, presentation-ready versions of the three capstone figures.
No analysis or statistics are changed. Only visual design is updated.

Inputs (read-only, never recomputed):
    outputs/tables/sex_difference_test.csv   -> Figure 1
    qa/stimulated_reporting_quarterly.csv    -> Figure 2
    qa/group_level_ror.csv                   -> Figure 3

Outputs saved to outputs/figures/:
    figure1_sex_scatter_v2.png / .pdf
    figure1_sex_scatter_slide.png
    figure2_quarterly_trend_v2.png / .pdf
    figure2_quarterly_trend_slide.png
    figure3_clinical_groups_forest_v2.png / .pdf
    figure3_clinical_groups_forest_slide.png

Usage:
    python src/figures/make_final_figures_v2.py

Design conventions (consistent across all three figures):
    Female        #D94F3D  (red-orange)
    Male          #2B6CB0  (steel blue)
    Shared/gray   #888888
    Consumer      #C9736A  (muted rose)
    HP            #5B84B1  (muted blue)
    Other/unknown #BBBBBB  (light gray)
    Background    white
    Font          sans-serif (DejaVu Sans, matplotlib default)
"""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.lines as mlines
import matplotlib.ticker as mticker
import numpy as np

# ---------------------------------------------------------------------------
# Try to import adjustText; fall back gracefully if unavailable
# ---------------------------------------------------------------------------
try:
    from adjustText import adjust_text
    HAS_ADJUST_TEXT = True
except ImportError:
    HAS_ADJUST_TEXT = False
    print("adjustText not available; using manual label offsets for Figure 1.")

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
OUT_DIR   = REPO_ROOT / "outputs" / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

DATA_SCATTER  = REPO_ROOT / "outputs" / "tables" / "sex_difference_test.csv"
DATA_TREND    = REPO_ROOT / "qa" / "stimulated_reporting_quarterly.csv"
DATA_FOREST   = REPO_ROOT / "qa" / "group_level_ror.csv"

# ---------------------------------------------------------------------------
# Shared design constants
# ---------------------------------------------------------------------------
C_FEMALE   = "#D94F3D"   # red-orange
C_MALE     = "#2B6CB0"   # steel blue
C_SHARED   = "#888888"   # gray
C_CONSUMER = "#C9736A"   # muted rose/coral
C_HP       = "#5B84B1"   # muted blue
C_OTHER    = "#BBBBBB"   # light gray

TITLE_SIZE  = 13
SUPTITLE_SIZE = 11
LABEL_SIZE  = 10
TICK_SIZE   = 9
FOOTNOTE_SIZE = 7.5
ANNOT_SIZE  = 8.5

DPI = 300

plt.rcParams.update({
    "figure.facecolor":  "white",
    "axes.facecolor":    "white",
    "axes.edgecolor":    "#333333",
    "axes.linewidth":    0.8,
    "axes.spines.top":   False,
    "axes.spines.right": False,
    "grid.color":        "#EEEEEE",
    "grid.linewidth":    0.5,
    "font.family":       "sans-serif",
    "xtick.labelsize":   TICK_SIZE,
    "ytick.labelsize":   TICK_SIZE,
})


def save(fig, stem: str, slide: bool = False):
    """Save PNG + PDF for v2; PNG only for slide version."""
    tag = "_slide" if slide else "_v2"
    for ext in (["png"] if slide else ["png", "pdf"]):
        path = OUT_DIR / f"{stem}{tag}.{ext}"
        fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor="white")
        print(f"  Saved: {path.name}")


# ===========================================================================
# FIGURE 1: Female vs Male ROR scatter
# ===========================================================================

# Classification display config: (label, color, alpha, size, zorder)
CAT_STYLE = {
    "shared":                    ("Shared signal",              C_SHARED,  0.35, 18, 2),
    "female-dominant":           ("Female-dominant signal",     C_FEMALE,  0.90, 65, 5),
    "male-dominant":             ("Male-dominant signal",       C_MALE,    0.90, 65, 5),
    "female-only-tested":        ("Female-only signal",         C_FEMALE,  0.60, 35, 4),
    "male-only-tested":          ("Male-only signal",           C_MALE,    0.60, 35, 4),
    "neither":                   ("Not elevated in either stratum", "#DDDDDD", 0.12, 8, 1),
}

# Curated label set: category -> max PTs to label (by |z_sex_diff|)
LABEL_BUDGET = {
    "female-dominant":    4,
    "male-dominant":      5,
    "female-only-tested": 2,
    "male-only-tested":   2,
}

FOOTNOTE_F1 = (
    "Each point is one MedDRA Preferred Term. PTs shown had at least 3 GLP-1 cases "
    "in both sex strata.\nResults are disproportionality signals only, not causal estimates."
)


def load_scatter():
    rows = []
    with open(DATA_SCATTER, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rf = r.get("ror_female")
            rm = r.get("ror_male")
            if not rf or not rm:
                continue
            rf, rm = float(rf), float(rm)
            if rf <= 0 or rm <= 0:
                continue
            rows.append({
                "pt":   r["pt"],
                "lf":   math.log10(rf),
                "lm":   math.log10(rm),
                "z":    float(r["z_sex_diff"]) if r["z_sex_diff"] else 0.0,
                "cat":  r["signal_classification"],
                "nf":   int(r["n_exposed_female"]) if r["n_exposed_female"] else 0,
            })
    return rows


def pick_labels(rows):
    """Pick up to LABEL_BUDGET PTs per target category, sorted by |z|."""
    labels = []
    for cat, n_max in LABEL_BUDGET.items():
        subset = sorted(
            [r for r in rows if r["cat"] == cat],
            key=lambda r: abs(r["z"]), reverse=True
        )[:n_max]
        labels.extend(subset)
    return labels


def _make_scatter(rows, slide=False):
    w, h = (12, 6.5) if slide else (8.5, 7.5)
    fig, ax = plt.subplots(figsize=(w, h))

    # Plot order: neither first, then ascending prominence
    order = ["neither", "shared", "female-only-tested", "male-only-tested",
             "female-dominant", "male-dominant"]

    for cat in order:
        subset = [r for r in rows if r["cat"] == cat]
        if not subset:
            continue
        label_text, color, alpha, size, zord = CAT_STYLE[cat]
        ax.scatter(
            [r["lf"] for r in subset],
            [r["lm"] for r in subset],
            c=color, s=size, alpha=alpha, linewidths=0,
            zorder=zord, label=label_text,
        )

    # Diagonal reference line
    vals = [r["lf"] for r in rows] + [r["lm"] for r in rows]
    vmin, vmax = min(vals) - 0.15, max(vals) + 0.15
    ax.plot([vmin, vmax], [vmin, vmax], color="#555555", lw=1.0, ls="--", zorder=6)

    # Label diagonal inline
    mid = (vmin + vmax) / 2
    ax.text(mid + 0.05, mid + 0.12, "Equal female/male\ndisproportionality",
            fontsize=7.5, color="#555555", rotation=38, ha="left", va="bottom",
            rotation_mode="anchor")

    # Directional annotations
    ax.text(vmax - 0.05, vmin + 0.10, "More disproportionate\nin males",
            fontsize=ANNOT_SIZE, color=C_MALE, ha="right", va="bottom",
            style="italic", zorder=7)
    ax.text(vmin + 0.05, vmax - 0.10, "More disproportionate\nin females",
            fontsize=ANNOT_SIZE, color=C_FEMALE, ha="left", va="top",
            style="italic", zorder=7)

    ax.set_xlim(vmin, vmax)
    ax.set_ylim(vmin, vmax)
    ax.set_xlabel("log\u2081\u2080 ROR  (female stratum)", fontsize=LABEL_SIZE)
    ax.set_ylabel("log\u2081\u2080 ROR  (male stratum)",   fontsize=LABEL_SIZE)

    # PT labels
    label_rows = pick_labels(rows)
    texts = []
    for r in label_rows:
        short = r["pt"][:38] + ("..." if len(r["pt"]) > 38 else "")
        color = CAT_STYLE[r["cat"]][1]
        t = ax.text(r["lf"], r["lm"], short,
                    fontsize=6.5, color=color, zorder=8,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white",
                              ec=color, alpha=0.75, lw=0.5))
        texts.append(t)

    if HAS_ADJUST_TEXT and texts:
        adjust_text(
            texts, ax=ax,
            arrowprops=dict(arrowstyle="-", color="#999999", lw=0.5),
            expand=(1.3, 1.6), force_text=(0.4, 0.5),
            only_move={"text": "xy"},
        )

    # Legend
    handles = []
    for cat in ["shared", "female-dominant", "male-dominant",
                "female-only-tested", "male-only-tested", "neither"]:
        label_text, color, alpha, size, _ = CAT_STYLE[cat]
        handles.append(mpatches.Patch(
            facecolor=color, alpha=max(alpha, 0.5), label=label_text,
            edgecolor="none"
        ))
    handles.append(mlines.Line2D([], [], color="#555555", ls="--", lw=1.0,
                                 label="Equal disproportionality"))
    ax.legend(handles=handles, fontsize=7.5, loc="upper left",
              framealpha=0.9, edgecolor="#CCCCCC", frameon=True)

    # Titles
    ax.set_title(
        "Sex-stratified PT signals show shared and sex-dominant reporting patterns",
        fontsize=TITLE_SIZE, fontweight="bold", pad=8, loc="left"
    )
    ax.annotate(
        "GLP-1 therapies in FAERS, Q1 2021 to Q4 2024",
        xy=(0, 1.02), xycoords="axes fraction",
        fontsize=SUPTITLE_SIZE, color="#555555"
    )

    # Footnote
    fig.text(0.5, -0.03, FOOTNOTE_F1, ha="center",
             fontsize=FOOTNOTE_SIZE, color="#666666", style="italic",
             wrap=True)

    ax.grid(True, zorder=0, alpha=0.5)
    plt.tight_layout()
    return fig


def make_figure1():
    print("\n=== Figure 1: Sex-stratified scatter ===")
    rows = load_scatter()
    print(f"  Loaded {len(rows):,} jointly evaluable PTs")

    fig = _make_scatter(rows, slide=False)
    save(fig, "figure1_sex_scatter")
    plt.close(fig)

    fig_s = _make_scatter(rows, slide=True)
    save(fig_s, "figure1_sex_scatter", slide=True)
    plt.close(fig_s)


# ===========================================================================
# FIGURE 2: Quarterly trend + consumer reporter %
# ===========================================================================

FOOTNOTE_F2 = (
    "Reporter type was based on FAERS occupation code (occp_cod). "
    "Consumer-heavy reporting and volume increases after product approvals\n"
    "suggest public attention may have influenced reporting patterns. "
    "Vertical lines mark FDA approval dates."
)

EVENTS = [
    ("2021Q2", "Wegovy\n(Jun 2021)"),
    ("2022Q2", "Mounjaro\n(May 2022)"),
    ("2023Q4", "Zepbound\n(Nov 2023)"),
]


def load_trend():
    rows = []
    with open(DATA_TREND, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({
                "quarter": r["quarter"],
                "total":   int(r["glp1_total"]),
                "hp":      int(r["glp1_health_professional"]),
                "cn":      int(r["glp1_consumer"]),
                "other":   int(r["glp1_other_or_unknown"]) + int(r["glp1_missing"]),
                "pct_cn":  float(r["pct_consumer_glp1"]) if r["pct_consumer_glp1"] else 0.0,
            })
    return sorted(rows, key=lambda r: r["quarter"])


def _make_trend(rows, slide=False):
    w, h = (13, 5.5) if slide else (12, 5.8)
    fig, ax1 = plt.subplots(figsize=(w, h))
    ax2 = ax1.twinx()

    quarters  = [r["quarter"] for r in rows]
    hp_vals   = [r["hp"]     for r in rows]
    cn_vals   = [r["cn"]     for r in rows]
    ot_vals   = [r["other"]  for r in rows]
    pct_cn    = [r["pct_cn"] for r in rows]
    x = np.arange(len(quarters))
    w_bar = 0.68

    ax1.bar(x, hp_vals, w_bar, color=C_HP,       label="Health professional", zorder=2)
    ax1.bar(x, cn_vals, w_bar, bottom=hp_vals,
            color=C_CONSUMER, label="Consumer", zorder=2)
    bot_ot = [a + b for a, b in zip(hp_vals, cn_vals)]
    ax1.bar(x, ot_vals, w_bar, bottom=bot_ot,
            color=C_OTHER, label="Other / unknown", zorder=2)

    line, = ax2.plot(x, pct_cn, color="#8B1A1A", lw=2.0, marker="o",
                     markersize=5, zorder=4, label="Consumer %")

    # Milestone verticals
    q_idx = {q: i for i, q in enumerate(quarters)}
    totals = [r["total"] for r in rows]
    y_top  = max(totals)

    label_ys = [0.82, 0.72, 0.82]   # stagger heights to avoid overlap
    for (q_lbl, text), frac in zip(EVENTS, label_ys):
        if q_lbl not in q_idx:
            continue
        xi = q_idx[q_lbl]
        ax1.axvline(xi, color="#888888", lw=0.9, ls=":", zorder=1)
        ax1.text(xi + 0.08, y_top * frac, text,
                 fontsize=7.5, color="#444444", va="top",
                 bbox=dict(boxstyle="round,pad=0.25", fc="white",
                           ec="#BBBBBB", alpha=0.9, lw=0.6))

    # "Report volume rose sharply" callout near last bars
    last_surge = q_idx.get("2024Q1", len(quarters) - 4)
    ax1.annotate(
        "Report volume rose\nsharply after 2023",
        xy=(last_surge, totals[last_surge] * 0.95),
        xytext=(last_surge - 2.5, y_top * 0.92),
        fontsize=8, color="#333333",
        arrowprops=dict(arrowstyle="-|>", color="#666666", lw=0.8),
        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#CCCCCC",
                  alpha=0.9, lw=0.6),
    )

    # Consumer % annotation — place near middle of the line
    mid_idx = len(quarters) // 2
    ax2.annotate(
        "Consumer reports\nwere the majority\nacross all quarters",
        xy=(mid_idx, pct_cn[mid_idx]),
        xytext=(mid_idx - 3, pct_cn[mid_idx] + 12),
        fontsize=8, color="#8B1A1A",
        arrowprops=dict(arrowstyle="-|>", color="#8B1A1A", lw=0.8),
        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#C9736A",
                  alpha=0.9, lw=0.6),
    )

    # Axes formatting
    ax1.set_xticks(x)
    ax1.set_xticklabels(quarters, rotation=45, ha="right", fontsize=TICK_SIZE)
    ax1.set_ylabel("GLP-1 cases (deduplicated)", fontsize=LABEL_SIZE)
    ax1.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda v, _: f"{int(v):,}")
    )
    ax1.set_ylim(0, y_top * 1.15)

    ax2.set_ylabel("Consumer reporter percentage", fontsize=LABEL_SIZE,
                   color="#8B1A1A")
    ax2.tick_params(axis="y", labelcolor="#8B1A1A")
    ax2.yaxis.set_major_formatter(mticker.PercentFormatter())
    ax2.set_ylim(0, 100)

    # Remove top/right spines for ax1; keep ax2 right spine
    ax1.spines["top"].set_visible(False)
    ax2.spines["top"].set_visible(False)

    # Combined legend
    h1, l1 = ax1.get_legend_handles_labels()
    h2 = [mlines.Line2D([], [], color="#8B1A1A", lw=2, marker="o",
                         markersize=5, label="Consumer reporter %")]
    ax1.legend(h1 + h2, l1 + ["Consumer reporter %"],
               fontsize=8, loc="upper left", framealpha=0.9,
               edgecolor="#CCCCCC", frameon=True)

    # Titles
    ax1.set_title(
        "GLP-1 reporting increased sharply after 2023, with consumers contributing most reports",
        fontsize=TITLE_SIZE, fontweight="bold", pad=8, loc="left"
    )
    fig.text(0.01, 0.97, "Deduplicated FAERS cases, Q1 2021 to Q4 2024",
             fontsize=SUPTITLE_SIZE, color="#555555", va="top")

    fig.text(0.5, -0.05, FOOTNOTE_F2, ha="center",
             fontsize=FOOTNOTE_SIZE, color="#666666", style="italic")

    plt.tight_layout(rect=[0, 0.0, 1, 0.97])
    return fig


def make_figure2():
    print("\n=== Figure 2: Quarterly trend ===")
    rows = load_trend()
    print(f"  Loaded {len(rows)} quarters")

    fig = _make_trend(rows, slide=False)
    save(fig, "figure2_quarterly_trend")
    plt.close(fig)

    fig_s = _make_trend(rows, slide=True)
    save(fig_s, "figure2_quarterly_trend", slide=True)
    plt.close(fig_s)


# ===========================================================================
# FIGURE 3: Pre-specified clinical group forest plot
# ===========================================================================

GROUPS_ORDER = [
    "Gastrointestinal",
    "Pancreatitis",
    "Gallbladder / Biliary",
    "Hypoglycemia",
    "Renal",
    "Psychiatric",
    "Cardiovascular",
]

FOOTNOTE_F3_FULL = (
    "Group-level ROR was computed at the case level, with each case counted once per group. "
    "Comparator was all non-GLP-1 cases in the same sex stratum.\n"
    "Results are disproportionality signals only, not incidence or causal estimates. "
    "ROR < 1 should not be interpreted as protective."
)

FOOTNOTE_F3_SLIDE = (
    "Group-level ROR, 95% CI shown. Each case counted once per group. "
    "Comparator = non-GLP-1 cases (same sex stratum). "
    "ROR < 1 should not be interpreted as protective."
)

OFFSET = 0.22   # vertical offset between F and M markers


def load_forest():
    data = {}
    with open(DATA_FOREST, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            grp = r["group"]
            sex = r["sex"]
            data[(grp, sex)] = {
                "a":       int(r["a"]),
                "ror":     float(r["ror"]) if r["ror"] else None,
                "ci_lo":   float(r["ci_lower"]) if r["ci_lower"] else None,
                "ci_hi":   float(r["ci_upper"]) if r["ci_upper"] else None,
            }
    return data


def _make_forest(data, slide=False):
    w, h = (12, 5.2) if slide else (11, 5.5)
    fig, ax = plt.subplots(figsize=(w, h))

    n = len(GROUPS_ORDER)
    y_pos = np.arange(n)
    label_fontsize = 8 if slide else 7.5

    for i, grp in enumerate(GROUPS_ORDER):
        for sex, color, off in [("female", C_FEMALE, +OFFSET),
                                  ("male",   C_MALE,   -OFFSET)]:
            r = data.get((grp, sex))
            if r is None or r["ror"] is None:
                continue
            y = y_pos[i] + off
            ax.errorbar(
                r["ror"], y,
                xerr=[[r["ror"] - r["ci_lo"]], [r["ci_hi"] - r["ror"]]],
                fmt="o", color=color, markersize=7,
                capsize=4, lw=1.5, capthick=1.5, zorder=3,
            )

            # Labels
            if slide:
                # Slide version: ROR value only
                label_str = f"{r['ror']:.2f}"
            else:
                # Publication version: n, ROR, CI
                label_str = f"n={r['a']:,}   ROR {r['ror']:.2f} ({r['ci_lo']:.2f}–{r['ci_hi']:.2f})"

            # Place label to the right of upper CI (with a small margin)
            x_label = r["ci_hi"] * 1.04
            ax.text(x_label, y, label_str,
                    va="center", ha="left",
                    fontsize=label_fontsize, color=color)

    # ROR = 1 reference line
    ax.axvline(1.0, color="#333333", lw=1.1, ls="--", zorder=1)
    ax.text(1.0, n - 0.05, " ROR = 1",
            va="top", ha="left", fontsize=8, color="#333333", style="italic")

    # Directional annotations at top
    x_max = ax.get_xlim()[1] if ax.get_xlim()[1] > 1 else 10
    ax.text(0.52, -0.08, "ROR < 1: no elevated group-level signal",
            transform=ax.transAxes, fontsize=7.5,
            color="#777777", ha="center", va="top", style="italic")
    ax.text(0.82, n - 0.5, "ROR > 1:\ndisproportionate\nreporting signal",
            va="top", ha="left", fontsize=7.5, color="#555555", style="italic")

    # Axes
    ax.set_xscale("log")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(GROUPS_ORDER, fontsize=LABEL_SIZE)
    ax.invert_yaxis()
    ax.set_xlabel("Reporting Odds Ratio (95% CI, log scale)", fontsize=LABEL_SIZE)
    ax.xaxis.set_major_formatter(
        mticker.FuncFormatter(lambda v, _: f"{v:.1f}" if v < 10 else f"{v:.0f}")
    )
    ax.grid(axis="x", color="#EEEEEE", zorder=0)
    ax.set_xlim(left=0.45)

    # Legend
    legend_handles = [
        mlines.Line2D([], [], color=C_FEMALE, marker="o", lw=1.5,
                      markersize=7, label="Female stratum"),
        mlines.Line2D([], [], color=C_MALE,   marker="o", lw=1.5,
                      markersize=7, label="Male stratum"),
        mlines.Line2D([], [], color="#333333", lw=1.1, ls="--",
                      label="ROR = 1"),
    ]
    ax.legend(handles=legend_handles, fontsize=8.5, loc="lower right",
              framealpha=0.9, edgecolor="#CCCCCC", frameon=True)

    # Titles
    ax.set_title(
        "GI, pancreatitis, gallbladder/biliary, and hypoglycemia showed elevated\n"
        "reporting in both sexes",
        fontsize=TITLE_SIZE, fontweight="bold", pad=8, loc="left"
    )
    fig.text(0.01, 0.98,
             "Pre-specified clinical group signals, FAERS Q1 2021 to Q4 2024",
             fontsize=SUPTITLE_SIZE, color="#555555", va="top")

    footnote = FOOTNOTE_F3_SLIDE if slide else FOOTNOTE_F3_FULL
    fig.text(0.5, -0.04, footnote, ha="center",
             fontsize=FOOTNOTE_SIZE, color="#666666", style="italic")

    plt.tight_layout(rect=[0, 0.0, 1, 0.96])
    return fig


def make_figure3():
    print("\n=== Figure 3: Clinical group forest plot ===")
    data = load_forest()
    print(f"  Loaded {len(data)} group x sex entries")

    # Publication version (full labels)
    fig = _make_forest(data, slide=False)
    save(fig, "figure3_clinical_groups_forest")
    plt.close(fig)

    # Slide version (ROR value only)
    fig_s = _make_forest(data, slide=True)
    save(fig_s, "figure3_clinical_groups_forest", slide=True)
    plt.close(fig_s)


# ===========================================================================
# Main
# ===========================================================================

def main():
    print("=" * 55)
    print("Generating improved capstone figures (v2)")
    print(f"Output directory: {OUT_DIR}")
    print("=" * 55)

    make_figure1()
    make_figure2()
    make_figure3()

    print("\n" + "=" * 55)
    print("All figures saved. Summary of changes vs v1:")
    print("  Figure 1: takeaway title/subtitle; directional")
    print("    annotations; reduced labels (curated 10-14);")
    print("    adjustText repulsion; cleaner legend wording;")
    print("    'neither' points faded to near-invisible.")
    print("  Figure 2: takeaway title/subtitle; staggered")
    print("    approval labels; 'report volume' callout;")
    print("    consumer% annotation; conservative footnote.")
    print("  Figure 3: takeaway title; ROR=1 line labeled;")
    print("    directional annotations; slide = ROR only;")
    print("    pub = n + ROR + CI; log-scale x-axis;")
    print("    'not protective' footnote.")
    print("  All figures: white bg, consistent F/M colors,")
    print("    300 dpi PNG + PDF, separate slide 16:9 PNGs.")
    print("=" * 55)


if __name__ == "__main__":
    main()
