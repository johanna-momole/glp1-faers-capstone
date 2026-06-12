# Results Locked — Master Reference Document
## Sex-Stratified Pharmacovigilance Signal Detection for GLP-1 Therapies Using FAERS
### Johanna Momole | MBMI Capstone | University of Pennsylvania

**Date locked:** 2026-04-10  
**Primary data:** FAERS ASCII Q1 2021 – Q4 2024  
**Database:** faers_glp1 (PostgreSQL 15)  
**Analysis unit:** Reporting Odds Ratio (ROR) with 95% CI, BH-adjusted  
**Checkpoint backup:** `outputs/full_run_2021Q1_2024Q4_checkpoint/`

---

## 1. Study Population

| Metric | Value |
|---|---|
| Quarters included | Q1 2021 – Q4 2024 (16 quarters) |
| Total raw FAERS cases loaded | 6,981,085 |
| Unique cases after FDA CASEID deduplication | 6,034,068 |
| Duplicate versions removed | 947,017 (703,924 cases had ≥2 versions) |
| GLP-1 cases (primary exposed) | 158,638 distinct primaryids |
| Non-GLP-1 comparator cases | 5,875,427 distinct primaryids |
| GLP-1 case sex: Female | 95,307 (60.1% of sex-known GLP-1 cases) |
| GLP-1 case sex: Male | 46,406 (29.2%) |
| GLP-1 case sex: Unknown/missing | 16,925 (10.7%) |
| GLP-1 drug rows matched | 410,857 of 31,414,468 drug rows (1.31%) |

**Molecules (GLP-1 cases):**

| Molecule | Cases |
|---|---|
| Tirzepatide | 58,689 |
| Semaglutide | 44,829 |
| Dulaglutide | 41,494 |
| Liraglutide | 8,407 |
| Exenatide | 7,888 |

---

## 2. Primary Signal Detection Results

**Method:** ROR 2×2, all MedDRA PTs with n_exposed ≥ 3, BH FDR adjustment  
**Comparator:** All non-GLP-1 FAERS cases in the same sex stratum (deduped)

| Stratum | PTs evaluated | BH-adjusted signals | Cases (exposed) |
|---|---|---|---|
| Overall | 3,789 | 665 | 158,638 |
| Female | 2,901 | 509 | 95,307 |
| Male | 2,186 | 495 | 46,406 |
| Semaglutide | 2,683 | 714 | 44,829 |
| Liraglutide | 1,375 | 411 | 8,407 |
| Dulaglutide | 1,803 | 335 | 41,494 |
| Exenatide | 752 | 190 | 7,888 |
| Tirzepatide | 1,421 | 244 | 58,689 |

---

## 3. Pre-Specified Clinical Group ROR (Group-Level, Case-Level Computation)

A case is counted as "having the event" if ANY of its PTs falls in the group.  
Comparator = non-GLP-1 cases in the same sex stratum.

| Group | SMQ alignment | Female ROR (95% CI) | n_F | Male ROR (95% CI) | n_M | Signal |
|---|---|---|---|---|---|---|
| Gastrointestinal | Project-defined (GLP-1 class effect) | 2.33 (2.29–2.37) | 20,381 | 3.11 (3.04–3.19) | 8,753 | Both ✓ |
| Pancreatitis | Aligned: SMQ "Acute pancreatitis" | 5.85 (5.52–6.20) | 1,375 | 7.94 (7.43–8.48) | 1,066 | Both ✓ |
| Gallbladder/Biliary | Aligned: SMQ "Cholecystitis and cholelithiasis" + biliary extensions | 2.94 (2.75–3.15) | 887 | 3.27 (2.97–3.59) | 459 | Both ✓ |
| Hypoglycemia | Partly aligned: SMQ "Hypoglycaemic conditions" + symptom extensions | 2.74 (2.64–2.84) | 3,349 | 3.28 (3.12–3.44) | 1,834 | Both ✓ |
| Renal | Project-defined (AKI + biomarkers) | 0.80 (0.76–0.85) | 1,340 | 0.92 (0.87–0.98) | 1,226 | Neither (ROR < 1) |
| Psychiatric (composite) | Project-defined; spans multiple SMQs | 0.80 (0.78–0.83) | 3,604 | 0.80 (0.76–0.85) | 1,462 | Neither (ROR < 1) |
| Cardiovascular (exploratory) | Project-defined; heterogeneous | 0.62 (0.59–0.64) | 2,567 | 0.87 (0.83–0.91) | 1,827 | Neither (ROR < 1) |

**Suicidality sub-domain** (SMQ "Suicide/self-injury" aligned, 8 PTs):

| Stratum | ROR | 95% CI | n_exposed | Signal |
|---|---|---|---|---|
| Overall | 0.67 | 0.62–0.71 | 860 | No (ROR < 1) |
| Female | 0.63 | 0.58–0.69 | 533 | No |
| Male | 0.67 | 0.59–0.76 | 260 | No |

*Nuance:* SUICIDAL IDEATION alone shows ROR 1.45 (BH-signal overall), while SUICIDE ATTEMPT (ROR 0.28) and COMPLETED SUICIDE (ROR 0.16) are markedly below 1. This mixed pattern likely reflects reporting behavior rather than a true pharmacological signal. Consistent with FDA's 2024 class-level conclusion.

---

## 4. Sex-Differential Signal Classification

**Method:** Z-test on log(ROR_F) vs log(ROR_M), BH-corrected, min n_exposed ≥ 3 in both strata  
**Jointly testable PTs:** 1,829

| Classification | n PTs | Definition |
|---|---|---|
| **Shared** | 210 | BH-signal in both; no significant sex difference (BH p ≥ 0.05) |
| **Female-dominant** | 10 | BH-signal in both; BH p < 0.05; ROR_F > ROR_M |
| **Male-dominant** | 56 | BH-signal in both; BH p < 0.05; ROR_M > ROR_F |
| **Female-only-tested** | 83 | Tested in both; signal in female stratum only |
| **Male-only-tested** | 103 | Tested in both; signal in male stratum only |
| **Female-only-not-evaluable** | 150 | Female signal; male stratum below count threshold |
| **Male-only-not-evaluable** | 116 | Male signal; female stratum below count threshold |
| Neither (tested, no signal) | 1,367 | Not a BH-signal in either tested stratum |

**Important caveat:** Male ROR numerically exceeds female ROR across all pre-specified clinical groups. Most plausible explanation: lower male case volume (46,406 vs 95,307) and indication channeling (semaglutide/liraglutide heavily used by women for weight management). Not a simple biological sex effect.

**Notable examples:**
- Female-dominant: Incorrect dose administered, counterfeit product administered, increased appetite
- Male-dominant: Diarrhoea, abdominal discomfort, device technique errors, needle issues
- Female-only-tested: Off-label use, panic attack, chronic kidney disease, hyperhidrosis
- Male-only-tested: Pulmonary fibrosis, vasculitis, specific sleep disorder subtypes

---

## 5. Stimulated Reporting Findings

**Source:** FAERS occp_cod (occupation code), quarterly aggregation

| Period | Avg GLP-1 cases/quarter | Avg % consumer reporters |
|---|---|---|
| 2021–2022 (8 quarters) | 6,124 | 74.9% |
| 2023–2024 (8 quarters) | 13,706 | 80.0% |
| **Surge factor** | **2.2×** | **+5.1 percentage points** |

- Consumer reporters constitute ≥70% of GLP-1 reports throughout the entire study period
- Surge coincides with Zepbound approval (Nov 2023) and peak social/media attention
- Pattern is consistent with both genuine prescribing uptake and notoriety-driven reporting
- Consumer-heavy composition means event diagnoses are frequently patient-reported without clinical confirmation

---

## 6. Sensitivity Analysis Stability

**BH-adjusted signal counts by stratum across specifications:**

| Stratum | Primary (PS+SS, n≥3) | PS-only | min-n≥5 | Age <45 | Age 45–64 | Age ≥65 |
|---|---|---|---|---|---|---|
| Overall | **665** | 460 | 590 | 324 | 421 | 394 |
| Female | **509** | 380 | 459 | 280 | 358 | 300 |
| Male | **495** | 322 | 415 | 181 | 314 | 304 |
| Semaglutide | **714** | 499 | 614 | 291 | 436 | 317 |
| Liraglutide | **411** | 220 | 323 | 147 | 242 | 146 |
| Dulaglutide | **335** | 226 | 303 | 133 | 215 | 220 |
| Exenatide | **190** | 139 | 155 | 54 | 118 | 109 |
| Tirzepatide | **244** | 227 | 212 | 115 | 152 | 121 |

**Stability assessment:**
- GI, pancreatitis, gallbladder, hypoglycemia signals are **robust** — present across all sensitivity specifications including PS-only and all age strata
- PS-only reduces signal count ~30% (expected; 132,851 PS cases vs 158,638 total); signals surviving PS-only are most reliable
- min-n≥5 reduces count ~11% — primary results are not driven by sparse 3–4-case cells
- Age strata: 45–64 is the richest stratum; <45 has lowest power (17,953 GLP-1 cases); ≥65 preserves GI/pancreatitis signals
- **42% of GLP-1 cases have missing age** — age-stratified results cover 58% of total and cannot be treated as representative

**Analyses not run (and why):**
- *2019–2020 extension:* Data not loaded; requires full pipeline re-run (~1–2 hours). Primary window (2021–2024) captures peak prescribing period for Wegovy, Mounjaro, Zepbound. Deferred.
- *Indication restriction (diabetes vs obesity):* Only 32% of GLP-1 cases have a diabetes indication coded; 11% obesity/weight-related. 57% have no coded indication. Restriction would introduce severe selection bias and is not feasible as a reliable sensitivity analysis. Noted as a named limitation.

---

## 7. Main Limitations and Cautions

1. **FAERS is a spontaneous reporting system.** All findings are disproportionality signals, not incidence or risk estimates. Weber effect, channeling bias, and indication confounding cannot be eliminated.

2. **Stimulated/notoriety reporting.** The 2.2× volume surge and rising consumer % from 2023 onward suggest at least partial stimulated reporting, potentially inflating signal counts for certain PTs.

3. **Consumer-heavy composition (≥70% throughout).** Most GLP-1 reports come from patients. Diagnoses are often self-reported and unconfirmed, increasing misclassification risk for complex PTs (pancreatitis, renal failure, psychiatric events).

4. **Sex-volume asymmetry.** 95,307 female vs 46,406 male GLP-1 cases. Lower male statistical power means male-only signals are less reliable; male ROR exceeding female ROR may partly reflect power asymmetry, not biology.

5. **Missing age (42%).** Age-stratified analyses cover only 58% of GLP-1 cases. Not representative; present only as sensitivity.

6. **Indication restriction not feasible.** Indication coding is voluntary and incomplete (57% no coded indication). Cannot reliably restrict to diabetes vs obesity.

7. **2019–2020 not included.** Pre-2021 data not loaded. Main impact: underrepresentation of early liraglutide/exenatide history.

8. **Psychiatric grouping is project-defined.** Spans multiple SMQ domains. The suicidality sub-domain (SMQ "Suicide/self-injury" aligned) is the strongest regulatory anchor. Broader psychiatric composite should be labeled exploratory.

9. **No causal inference.** Disproportionality analysis cannot distinguish true adverse drug reactions from confounding by indication, channeling, or reporter behavior. All results are hypothesis-generating.

10. **SMQ license not held.** Group definitions are SMQ-*inspired* approximations, not exact SMQ replications.

---

## 8. Output File Registry

| File | Location | Contents |
|---|---|---|
| Primary ROR (all strata) | `outputs/tables/ror_*.csv` | PT-level ROR, CI, BH p, signal flag |
| Signal summary | `outputs/tables/signal_summary.csv` | PT count, signal count per stratum |
| Sex difference test | `outputs/tables/sex_difference_test.csv` | Z-test on log-ROR, all 1,829 jointly testable PTs |
| Signal classification | `outputs/tables/signal_classification.csv` | 728 signal-bearing PTs classified |
| Group-level ROR | `qa/group_level_ror.csv` | 7 clinical groups × F/M |
| Stimulated reporting | `qa/stimulated_reporting_quarterly.csv` | 16 quarters × reporter type |
| Suicidality PT-level | `outputs/sensitivity/suicidality_subdomain/pt_level_suicidality.csv` | 8 suicidality PTs × 3 strata |
| Suicidality cluster ROR | `outputs/sensitivity/suicidality_subdomain/cluster_ror_suicidality.csv` | Cluster ROR overall/F/M |
| Sensitivity: PS-only | `outputs/sensitivity/ps_only/` | 9 ROR CSVs |
| Sensitivity: min-n≥5 | `outputs/sensitivity/min_n5/` | 9 ROR CSVs |
| Sensitivity: age <45 | `outputs/sensitivity/age_lt45/` | 9 ROR CSVs |
| Sensitivity: age 45–64 | `outputs/sensitivity/age_45_64/` | 9 ROR CSVs |
| Sensitivity: age ≥65 | `outputs/sensitivity/age_ge65/` | 9 ROR CSVs |
| Figure 1 | `outputs/figures/figure1_sex_scatter.*` | Female vs male ROR scatter |
| Figure 2 | `outputs/figures/figure2_quarterly_trend.*` | Quarterly volume + consumer % |
| Figure 3 | `outputs/figures/figure3_clinical_groups_forest.*` | Pre-specified group forest plot |
| QA summary | `qa/QA_SUMMARY.md` | 15-check pipeline QA |
| Checkpoint backup | `outputs/full_run_2021Q1_2024Q4_checkpoint/` | Locked primary outputs |
