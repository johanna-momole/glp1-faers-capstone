# Manuscript Results and Discussion Outline
## Sex-Stratified Pharmacovigilance Signal Detection for GLP-1 Therapies Using FAERS

*This outline uses locked results from `docs/results_locked_master.md`.*  
*All findings are disproportionality signals only — not incidence, risk, or causal estimates.*

---

# RESULTS SECTION

## 3.1 Study Population and Data Characteristics

**What to report:**
- 6,034,068 unique cases after FDA CASEID-aligned deduplication (from 6,981,085 total; 947,017 duplicate versions removed)
- 158,638 unique GLP-1 cases (1.31% of 31,414,468 drug rows matched to GLP-1 dictionary)
- 5,875,427 non-GLP-1 comparator cases
- Molecule breakdown: tirzepatide (58,689), semaglutide (44,829), dulaglutide (41,494), liraglutide (8,407), exenatide (7,888)
- Sex distribution among GLP-1 cases: 60.1% female, 29.2% male, 10.7% unknown (excluded from sex-stratified analyses)
- Age: 42% missing; among those with known age — <45: 17,953; 45–64: 43,516; ≥65: 30,350

**Classification (what is strongly supported):** Population description — factual, no interpretation needed.

---

## 3.2 Stimulated Reporting and Reporter Composition

**What to report:**
- GLP-1 report volume increased 2.2-fold: average 6,124 cases/quarter (2021–2022) vs 13,706 (2023–2024)
- Consumer reporters constituted 74.9% of GLP-1 reports (2021–2022), rising to 80.0% (2023–2024)
- Volume surge concurrent with Zepbound approval (November 2023) and peak media coverage
- Quarterly breakdown by reporter type provided in Table X (from `qa/stimulated_reporting_quarterly.csv`)

**Classification:** *Strongly supported* — factual counts; pattern consistent with known stimulated reporting.  
**Note:** This section must appear before primary results to frame interpretive caution. Do not bury it in limitations.

---

## 3.3 Primary Signal Detection — Broad PT Scan

**What to report:**
- 665 BH-adjusted signals identified overall (3,789 PTs evaluated); 509 female; 495 male
- [Optional: brief characterization of top-signal domains by PT count — e.g., GI terms dominate]
- Molecule-level results: semaglutide (714 signals), liraglutide (411), dulaglutide (335), exenatide (190), tirzepatide (244)
- Note PT-level results in supplementary table; focus prose on pre-specified groups

**Classification:** *Strongly supported* — methodologically sound, BH-corrected, reproducible.  
**Caution in text:** "These findings represent disproportionate reporting, not elevated incidence, and should be interpreted in the context of the stimulated reporting patterns described above."

---

## 3.4 Pre-Specified Clinical Group Analysis

**What to report (for each group, female and male ROR side by side):**

| Group | Signal? | Text emphasis |
|---|---|---|
| Gastrointestinal | Both sexes | Expected class effect; largest case counts; consistent with mechanism |
| Pancreatitis | Both sexes | Strongest ROR; FDA class labeling; SMQ-aligned; most defensible clinical finding |
| Gallbladder/Biliary | Both sexes | Consistent with rapid-weight-loss mechanism; SMQ-aligned |
| Hypoglycemia | Both sexes | Expected with concomitant insulin/sulfonylurea; note broad PT definition |
| Renal | Neither (ROR < 1) | Protective-appearing; likely healthy-user / channeling artifact; not a true protective signal |
| Psychiatric (composite) | Neither (ROR < 1) | Project-defined; see suicidality sub-domain below |
| Cardiovascular (exploratory) | Neither (ROR < 1) | Heterogeneous group; likely reflects CV benefit in RCTs via channeling; exploratory only |

**Suicidality sub-domain (within psychiatric section):**
- Cluster ROR 0.67 (overall), 0.63 (female), 0.67 (male) — no elevated signal
- SUICIDAL IDEATION: ROR 1.45 (BH-signal); SUICIDE ATTEMPT: 0.28; COMPLETED SUICIDE: 0.16
- Mixed pattern best attributed to reporting behavior (media-awareness-driven ideation reports) rather than pharmacological effect
- Consistent with FDA 2024 class-level conclusion

**Classification:**  
- GI, pancreatitis, gallbladder, hypoglycemia: *Strongly supported*  
- Renal/psychiatric/cardiovascular ROR < 1: *Supported but interpretation requires channeling caveat*  
- Suicidality PT-level divergence: *Exploratory / explanatory* — requires careful framing

---

## 3.5 Sex-Stratified and Sex-Differential Analysis

**What to report:**
- 1,829 PTs jointly evaluable (n ≥ 3 in both F and M strata)
- 244 BH-significant sex differences
- Classification breakdown: 210 shared, 10 female-dominant, 56 male-dominant, 83 female-only-tested, 103 male-only-tested, 150/116 not evaluable
- Notable female-dominant PTs: incorrect dose administered (ROR_F 14.4 vs 9.2), counterfeit product
- Notable male-dominant PTs: abdominal discomfort, diarrhoea, device/needle technique errors
- Notable female-only-tested: off-label use, panic attack, CKD
- Notable male-only-tested: pulmonary fibrosis, vasculitis
- Across pre-specified clinical groups: male ROR consistently numerically exceeds female ROR
- Explain the male > female group-level pattern as power asymmetry + indication channeling (not biology)

**Classification:**  
- Shared signals: *Strongly supported*  
- Sex-dominant (tested in both): *Supported* — formal test, BH-corrected  
- Sex-only-tested: *Moderately supported* — other stratum evaluated and non-significant  
- Sex-only-not-evaluable: *Exploratory / hypothesis-generating only* — explicit caveat required  
- Male ROR > female ROR in groups: *Likely a methodological artifact* — state this clearly

---

## 3.6 Sensitivity Analyses

**What to report:**
- PS-only: ~30% reduction in signal count; GI/pancreatitis/gallbladder/hypoglycemia signals persist
- min-n ≥ 5: ~11% reduction; primary results not driven by sparse cells
- Age strata: GI, pancreatitis, gallbladder signals present in all three age groups; note 42% missing age caveat
- Analyses not run: 2019–2020 extension (feasibility deferred), indication restriction (not feasible, 57% missing indication)

**Classification:** *Strongly supported* — quantitative stability evidence across five specifications.

---

# DISCUSSION SECTION

## 4.1 Principal Findings (Paragraph 1)

*Lead with the strongest, most defensible result.*

This analysis of 158,638 GLP-1 receptor agonist cases from FAERS Q1 2021–Q4 2024 identified disproportionate reporting for gastrointestinal events, pancreatitis, gallbladder/biliary events, and hypoglycemia in both female and male reporters — findings that were stable across role-code, count-threshold, and age-based sensitivity analyses. These signals are consistent with existing pharmacological evidence and class labeling, and are the most robustly supported findings of this study.

*Keep this tight and conservative — no "we found that GLP-1 drugs cause…"*

---

## 4.2 Sex-Differential Findings (Paragraph 2)

Formal Z-test comparison of female and male ROR magnitudes identified a majority of signals as shared across sexes, with a focused subset classified as sex-dominant or sex-specific. The consistently higher male ROR observed across pre-specified clinical groups most plausibly reflects the 2:1 female-to-male case ratio and indication channeling — whereby semaglutide and liraglutide are preferentially prescribed to women for weight management — rather than true sex-specific biological susceptibility. Female-dominant signals related to incorrect dosing and counterfeit products may reflect reporting behavior differences. Male-dominant signals in GI and device-related PTs represent hypothesis-generating findings that warrant targeted pharmacoepidemiological investigation.

*Must include: "this analysis cannot establish whether these differences reflect true sex-specific pharmacology or systematic differences in reporting behavior, indication, or comparator composition."*

---

## 4.3 Stimulated Reporting and Reporting Composition (Paragraph 3)

The 2.2-fold increase in GLP-1 report volume from 2021–2022 to 2023–2024, combined with a persistent consumer-reporter majority (≥70%) and modest increase in consumer proportion following the Zepbound approval, is consistent with notoriety-driven stimulated reporting. This pattern does not invalidate the pre-specified clinical group signals, which were reproducible under PS-only restriction and are anchored in pharmacological plausibility. However, it does mean that the broad PT-level scan includes signals that may reflect awareness of specific adverse event narratives rather than pharmacological causation. All findings should be interpreted accordingly.

---

## 4.4 Suicidality and the Psychiatric Composite (Paragraph 4)

The suicidality sub-domain analysis, using 8 PTs aligned with MedDRA SMQ "Suicide/self-injury," yielded cluster-level ROR of 0.67 across all strata — no elevated disproportionality. This is consistent with FDA's 2024 GLP-1 class evaluation, which found insufficient evidence for a causal relationship with suicidality at the population level. The observation of elevated ROR for SUICIDAL IDEATION (1.45, BH-signal) alongside markedly depressed ROR for SUICIDE ATTEMPT (0.28) and COMPLETED SUICIDE (0.16) illustrates how PT-level results in a high-visibility reporting environment may be driven by asymmetric reporting behavior rather than pharmacological effect. The broader psychiatric composite used in this analysis is a project-defined grouping spanning multiple SMQ domains and should not be interpreted as a validated regulatory endpoint.

---

## 4.5 Comparison with Prior Literature (Paragraph 5)

*Brief, focused — place findings in context of existing pharmacovigilance literature.*

- Compare pancreatitis signal to published GLP-1 literature and FDA class labeling
- Gallbladder finding: consistent with rapid-weight-loss mechanism; cite supporting evidence
- Suicidality: align with FDA's published evaluation
- If any prior FAERS studies on GLP-1s exist, compare signal patterns
- Note: this study adds (1) 2021–2024 window covering tirzepatide/Wegovy era, (2) formal sex stratification, (3) formal sex-difference testing

*Do not overstate novelty.*

---

## 4.6 Limitations (Paragraph 6 — Dedicated Limitations Section)

Required elements (in this order):
1. Spontaneous reporting — disproportionality, not incidence/causality
2. Stimulated reporting — quantify with your findings (2.2×, 80% consumer)
3. Consumer-heavy composition — unconfirmed diagnoses
4. Sex-volume asymmetry — 2:1 F:M; implications for male findings
5. Missing age (42%) — age strata not representative
6. Indication restriction not feasible — 57% missing indication
7. Weber effect — newer drugs generate more reports
8. Healthy user / channeling bias — particularly for renal, psychiatric, cardiovascular ROR < 1
9. Psychiatric grouping is project-defined
10. SMQ license not held

*This section should be substantive, not perfunctory. Your methodological credibility depends on transparent acknowledgment of these constraints.*

---

## 4.7 Conclusions (Final Paragraph)

GLP-1 receptor agonists demonstrate robust adverse event disproportionality for gastrointestinal, pancreatic, gallbladder, and hypoglycemic events in FAERS. Formal sex-difference testing identifies shared signals as the predominant pattern, with a focused subset of sex-dominant and sex-specific signals warranting further clinical investigation. Suicidality signals at the cluster level are not elevated, consistent with current regulatory evidence. These findings are hypothesis-generating and should not be interpreted as causal or incidence-based evidence. They establish a reproducible, sex-stratified pharmacovigilance platform for continued signal monitoring as GLP-1 prescribing continues to expand.

---

## Appendix Items (for supplementary)

- Full drug dictionary (`config/glp1_drug_dictionary.yaml`)
- Full outcome group definitions (`config/outcome_groups.yaml`)
- Deduplication audit summary (`qa/05_dedup_stats.csv`)
- Full PT-level ROR tables for all strata (supplementary tables)
- Sensitivity analysis signal summary table
- Suicidality sub-domain full results
- QA pipeline summary (`qa/QA_SUMMARY.md`)
- Stimulated reporting quarterly table (`qa/stimulated_reporting_quarterly.csv`)
