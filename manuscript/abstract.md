# Abstract

## Sex-Stratified Pharmacovigilance Signal Detection for GLP-1 Therapies Using FAERS

Johanna Momole | Master of Biomedical Informatics | University of Pennsylvania  
Advisor: Charles E. Leonard, PharmD, MSCE

---

**Background.** GLP-1 receptor agonists have seen rapid prescribing growth across diabetes and obesity indications, yet their sex-stratified adverse event profiles in real-world spontaneous reporting data remain incompletely characterized. The FDA Adverse Event Reporting System (FAERS) enables hypothesis-generating pharmacovigilance signal detection at scale, though consumer-heavy reporting and potential notoriety-driven (stimulated) reporting represent important analytical limitations for this drug class.

**Objective.** To identify adverse event disproportionality signals associated with GLP-1 therapies in FAERS and characterize whether signal patterns differ between female and male reporters.

**Methods.** FAERS ASCII quarterly files from Q1 2021 through Q4 2024 were loaded into a structured PostgreSQL database. Five GLP-1 molecules were identified using a curated drug dictionary (semaglutide, liraglutide, dulaglutide, exenatide, tirzepatide). Cases were deduplicated using FDA CASEID-aligned logic retaining the most recent version. Reporting Odds Ratios (ROR) with 95% confidence intervals were computed for all MedDRA Preferred Terms (PTs) meeting a minimum count threshold (n ≥ 3), with Benjamini-Hochberg false discovery rate correction applied within each stratum. Sex-stratified analyses were conducted for female and male reporters separately. A formal Z-test on log-ROR was applied to compare female and male signal magnitudes across jointly evaluable PTs. Pre-specified clinical groups (gastrointestinal, pancreatitis, gallbladder/biliary, hypoglycemia, renal, psychiatric, cardiovascular) were evaluated at the case level. Sensitivity analyses examined PS-only role-code restriction, a stricter count threshold (n ≥ 5), and age stratification (<45, 45–64, ≥65 years).

**Results.** After deduplication, 158,638 unique GLP-1 cases and 5,875,427 non-GLP-1 comparator cases were identified. Female reporters comprised 60.1% of sex-coded GLP-1 cases (95,307 female vs 46,406 male). GLP-1 report volume increased 2.2-fold from 2021–2022 to 2023–2024, with consumer reporters constituting ≥70% throughout — rising from 74.9% to 80.0% over the study period, consistent with stimulated reporting. In the primary analysis, 665 BH-adjusted signals were detected overall, 509 in the female stratum, and 495 in the male stratum. Pre-specified clinical group analysis revealed elevated disproportionality for gastrointestinal events (ROR 2.33 female, 3.11 male), pancreatitis (5.85 female, 7.94 male), gallbladder/biliary events (2.94 female, 3.27 male), and hypoglycemia (2.74 female, 3.28 male). Renal, psychiatric, and cardiovascular groups showed ROR below 1. Formal sex-difference testing identified 210 shared signals, 66 sex-dominant signals (10 female-dominant, 56 male-dominant), and 186 sex-specific signals detected in only one stratum with sufficient power in both. A suicidality sub-domain analysis (aligned with MedDRA SMQ "Suicide/self-injury") yielded cluster-level ROR of 0.67 across all strata, consistent with the FDA's 2024 class-level evaluation. Primary findings were stable under PS-only and min-n≥5 sensitivity analyses.

**Conclusions.** GLP-1 therapies show robust disproportionate reporting for gastrointestinal, pancreatic, gallbladder, and hypoglycemia adverse events in FAERS, with signal patterns detectable in both female and male reporters. Formal sex-difference testing identified a modest but statistically distinct group of sex-dominant and sex-specific signals warranting further clinical evaluation. All findings should be interpreted as hypothesis-generating disproportionality signals in spontaneous reports, not causal risk estimates. Consumer-heavy reporting composition and the marked volume surge beginning in 2023 are important limitations that may contribute to signal inflation and should be considered in any clinical interpretation.

**Word count:** ~390 words

---

*Keywords:* pharmacovigilance; GLP-1 receptor agonists; FAERS; disproportionality analysis; reporting odds ratio; sex-stratified analysis; adverse event signal detection
