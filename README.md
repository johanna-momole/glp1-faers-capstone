# Sex-Stratified Pharmacovigilance Signal Detection for GLP-1 Therapies Using FAERS

**Student:** Johanna Momole | MBMI, University of Pennsylvania
**Advisor:** Charles E. Leonard, PharmD, MSCE
**Project type:** Methods-forward, hypothesis-generating pharmacovigilance capstone

---

## Overview

This project detects and characterizes adverse event reporting signals for GLP-1
receptor agonists (semaglutide, liraglutide, dulaglutide, exenatide, tirzepatide)
in the FDA Adverse Event Reporting System (FAERS), with a focus on whether
disproportionality patterns differ between female and male reporters.

**This is a signal detection project.** Findings are hypothesis-generating and
should not be interpreted as incidence estimates, causal effects, or true risk.

---

## Data

- **Source:** FAERS ASCII quarterly files (public, de-identified)
- **Primary window:** Q1 2021 – Q4 2024
- **Tables used:** DEMO, DRUG, REAC (+ INDI, OUTC, THER for sensitivity analyses)
- **Database:** PostgreSQL 15 (`faers_glp1`)

---

## Quick Start

### 1. Prerequisites

- Docker Desktop (for PostgreSQL)
- Python ≥ 3.11
- `pip install -r requirements.txt`

### 2. Environment setup

```bash
cp .env.example .env
# .env contains DATABASE_URL — edit if using non-default credentials
```

### 3. Start database

```bash
docker compose up -d
psql $DATABASE_URL -f sql/01_schema.sql
```

### 4. Load FAERS data

```bash
python src/load_faers.py --all
```

### 5. Harmonize and build analysis dataset

```bash
python src/harmonize.py
python src/build_analysis_dataset.py
```

### 6. Run signal detection

```bash
python src/run_ror.py
```

### 7. QA validation

```bash
python src/qa_pipeline.py
```

Results are written to `outputs/tables/` and `qa/`.

---

## Repository Structure

```
glp1-faers-capstone/
├── config/
│   ├── glp1_drug_dictionary.yaml   # GLP-1 drug name mapping
│   └── outcome_groups.yaml         # Pre-specified clinical outcome groups
├── data/
│   ├── raw/           # FAERS ASCII ZIPs (gitignored; not committed)
│   ├── intermediate/  # intermediate tables (not committed)
│   └── derived/       # analysis-ready exports
├── docs/
│   ├── capstone_project_memory.md
│   └── pipeline_overview.md
├── notebooks/         # Exploratory Jupyter notebooks
├── outputs/
│   ├── tables/        # ROR results, signal summaries
│   └── figures/       # Publication-quality plots
├── qa/                # QA CSV outputs and summary report
├── sql/
│   ├── 01_schema.sql         # DDL for all tables
│   ├── 02_deduplicate.sql    # FDA CASEID-aligned deduplication
│   └── 03_ror_analysis.sql   # ROR SQL (reference; run via run_ror.py)
├── src/
│   ├── load_faers.py          # Download + load raw FAERS
│   ├── harmonize.py           # Clean + type raw tables
│   ├── build_analysis_dataset.py  # Deduplicate + join + flag outcomes
│   ├── run_ror.py             # ROR + BH FDR signal detection
│   └── qa_pipeline.py         # All QA validation checks
├── manuscript/        # Draft manuscript (Quarto or LaTeX)
├── slides/            # Presentation slides
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

---

## Analysis Design

| Layer | Description |
|---|---|
| **A — Discovery** | Broad PT scan, BH FDR, min n≥3 |
| **B — Pre-specified** | 7 clinical groups (GI, pancreatitis, gallbladder, hypoglycemia, renal, psychiatric, cardiovascular) |
| **Sex strata** | Pooled, female-only, male-only |
| **Molecule strata** | Per-molecule + class-pooled |

**Signal criterion (primary):** ROR 95% CI lower bound > 1.0, n ≥ 3, BH-adjusted p < 0.05

---

## Milestones

| Milestone | Date |
|---|---|
| PR2 | March 13, 2026 |
| PR3 | April 10, 2026 |
| Abstract | April 27, 2026 |
| Presentation | May 8, 2026 |
| Final paper | May 11, 2026 |

---

## Interpretation Reminder

All findings from this analysis are:
- **Disproportionality signals**, not causal associations
- **Hypothesis-generating**, not confirmatory
- Subject to FAERS reporting biases (notoriety, under-reporting, missing indication data)
- Reported using language consistent with pharmacovigilance signal detection
