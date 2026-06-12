# Pipeline Overview

## Data Flow

```
FDA FAERS ASCII ZIPs
       │
       ▼
src/load_faers.py
  → data/raw/YYYYQX/*.zip
  → INSERT INTO raw_demo, raw_drug, raw_reac, raw_indi, raw_outc, raw_ther
  → QA: qa/load_row_counts.csv
       │
       ▼
src/harmonize.py
  → demo_harmonized  (typed, sex/age/date normalized)
  → drug_harmonized  (GLP-1 dictionary matched, is_glp1 flag, molecule label)
  → reac_harmonized  (pt uppercased/trimmed)
  → QA: qa/harmonize_demo_summary.csv
        qa/harmonize_drug_summary.csv
        qa/drug_fuzzy_review.csv  ← manual review required
       │
       ▼
sql/02_deduplicate.sql  (run automatically by build_analysis_dataset.py)
  → dedup_audit         (CASEID-level: retained primaryid, versions removed)
  → demo_deduped VIEW   (only retained primaryids)
  → QA: printed counts (capture via psql \o)
       │
       ▼
src/build_analysis_dataset.py
  → analysis_dataset    (one row per case × drug × event, post-dedup)
  → Outcome group flags: grp_gi, grp_pancreatitis, grp_gallbladder,
                         grp_hypoglycemia, grp_renal, grp_psychiatric,
                         grp_cardiovascular
  → QA: qa/analysis_dataset_group_counts.csv
        qa/sex_distribution.csv
        qa/molecule_counts.csv
        qa/top_pts_overall.csv
        qa/quarterly_volume.csv
       │
       ▼
src/run_ror.py
  → outputs/tables/ror_overall.csv
  → outputs/tables/ror_female.csv
  → outputs/tables/ror_male.csv
  → outputs/tables/ror_semaglutide.csv   (and other molecules)
  → outputs/tables/signal_summary.csv
       │
       ▼
src/qa_pipeline.py
  → qa/01_raw_row_counts_by_quarter.csv   ... qa/15_role_code_distribution.csv
  → qa/QA_SUMMARY.md
```

## Run Order

```bash
# 0. Start PostgreSQL
docker compose up -d

# 1. Create schema
psql $DATABASE_URL -f sql/01_schema.sql

# 2. Download and load raw data
python src/load_faers.py --all

# 3. Harmonize
python src/harmonize.py

# 4. Build analysis dataset (runs dedup automatically)
python src/build_analysis_dataset.py

# 5. Run ROR
python src/run_ror.py

# 6. Full QA
python src/qa_pipeline.py
```

## Sensitivity Analyses

| Analysis | Command |
|---|---|
| PS-only role codes | `python src/run_ror.py --ps-only` |
| Strict count threshold n≥5 | `python src/run_ror.py --min-n 5` |
| Extended time window (2019–2024) | `python src/build_analysis_dataset.py --start-date 2019-01-01` then re-run ROR |
| Per-molecule | `python src/run_ror.py --stratum semaglutide` (repeat per molecule) |
| Female-only | `python src/run_ror.py --stratum female` |
| Male-only | `python src/run_ror.py --stratum male` |

## Key Design Decisions

| Decision | Rationale |
|---|---|
| Dedup: keep latest by fda_dt + caseversion + primaryid | FDA CASEID-aligned guidance; advisor requirement |
| Role code: all codes for primary analysis | Maximizes case detection; PS-only is a sensitivity |
| Count threshold: n ≥ 3 primary, n ≥ 5 sensitivity | Standard in FAERS signal detection literature |
| Multiple testing: BH FDR | Discovery scan has many simultaneous comparisons |
| Comparator: all non-GLP-1 reports in stratum | Standard FAERS disproportionality denominator |
| Sex: F and M only in primary stratified analysis | Unknown/missing coded separately; not forced |

## Limitations (per project memory)

- Spontaneous reporting; reporting biases apply
- No incidence denominator; ROR ≠ true relative risk
- Indication (diabetes vs obesity) not reliably available in FAERS
- Stimulated reporting may inflate signals (check quarterly trends)
- Sex is self-reported; non-binary/unrecorded categories excluded from primary strata
- Tirzepatide is a dual GIP/GLP-1 agonist; sensitivity analysis should flag
