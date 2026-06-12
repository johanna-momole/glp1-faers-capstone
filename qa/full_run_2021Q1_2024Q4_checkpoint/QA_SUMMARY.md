# QA Pipeline Summary

**Run time:** 2026-04-10 08:25


## Check Results

| Check file | Rows returned |
|---|---|
| 01_raw_row_counts_by_quarter.csv | 48 |
| 02_demo_missingness.csv | 1 |
| 03_sex_distribution_harmonized.csv | 3 |
| 04_sex_distribution_analysis.csv | 3 |
| 05_dedup_stats.csv | 1 |
| 06_drug_match_rate.csv | 1 |
| 07_glp1_by_molecule.csv | 5 |
| 08_quarterly_volume_trend.csv | 16 |
| 09_reporter_type_distribution.csv | 6 |
| 10_top20_pts_overall.csv | 20 |
| 11_top20_pts_female.csv | 20 |
| 12_top20_pts_male.csv | 20 |
| 13_outcome_group_counts.csv | 1 |
| 14_age_summary_by_sex.csv | 3 |
| 15_role_code_distribution.csv | 4 |

## Interpretation Notes

- Check 08 (quarterly trend) for sudden volume spikes (stimulated reporting).
- Check 09 (reporter type): consumer-heavy reporting may inflate signal counts.
- Check 05 (dedup): duplicate versions removed should be > 0 for a real dataset.
- Check 06 (drug match): low GLP-1 match rate may indicate dictionary gaps.
- Review qa/drug_fuzzy_review.csv for any borderline fuzzy matches before finalizing.
