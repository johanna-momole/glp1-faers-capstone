# Capstone Slide Deck Outline
## Sex-Stratified Pharmacovigilance Signal Detection for GLP-1 Therapies Using FAERS

**Format:** 10–12 slides | Estimated time: 20–25 min  
**Audience:** MBMI faculty, advisor, capstone committee

---

## Slide 1 — Title Slide

**Title:** Sex-Stratified Pharmacovigilance Signal Detection for GLP-1 Therapies Using FAERS

**Bullets:**
- Johanna Momole | Master of Biomedical Informatics
- University of Pennsylvania
- Advisor: Charles E. Leonard, PharmD, MSCE
- April 2026

**Figure/Table:** None  
**Speaker note:** Brief framing sentence: "This project uses pharmacovigilance methods to ask whether adverse event signals for GLP-1 therapies look different in women vs men in spontaneous reporting data — and how to interpret that honestly given the limitations of these data."

---

## Slide 2 — Motivation and Research Question

**Title:** Why Sex-Stratified Signal Detection for GLP-1 Therapies?

**Bullets:**
- GLP-1 agonists are among the fastest-growing drug classes: obesity, T2DM, now broader cardiovascular indications
- Female patients represent the majority of GLP-1 users — yet most pivotal trials were not powered for sex-stratified safety analyses
- FAERS provides large-scale, real-world safety signal data but with well-known limitations
- Primary question: *What adverse event signals are disproportionately reported for GLP-1 therapies, and do patterns differ between female and male reporters?*
- Explicitly a hypothesis-generating, signal detection study — not a causal or incidence analysis

**Figure/Table:** None  
**Speaker note:** "I want to be clear from slide 2 that this is pharmacovigilance signal detection. We detect reporting disproportionality — we do not estimate risk, and we do not make causal claims."

---

## Slide 3 — Data and Methods

**Title:** FAERS Data Pipeline and Analytic Approach

**Bullets:**
- **Source:** FAERS ASCII Q1 2021 – Q4 2024 (16 quarters)
- **Deduplication:** FDA CASEID-aligned logic; 947,017 duplicate versions removed from 6,981,085 total records → 6,034,068 unique cases
- **Exposure:** 5 GLP-1 molecules via curated drug dictionary (semaglutide, liraglutide, dulaglutide, exenatide, tirzepatide)
- **Outcome:** MedDRA Preferred Terms; 7 pre-specified clinical groups
- **Measure:** Reporting Odds Ratio (ROR), 95% CI, Benjamini-Hochberg FDR
- **Sex strata:** Female (F) / Male (M) analyzed separately; formal Z-test for sex-difference significance
- **Infrastructure:** PostgreSQL 15, Python, fully reproducible pipeline

**Figure/Table:** Pipeline flow diagram from `docs/pipeline_overview.md` (or simple text diagram on slide)  
**Speaker note:** "I want to highlight two methodological choices my advisor specifically asked about: deduplication aligned with the FDA CASEID rule, and formal testing of sex differences rather than just comparing ROR magnitudes visually."

---

## Slide 4 — Context: The Reporting Surge (Figure 2)

**Title:** A 2.2× Surge in GLP-1 Reports — and What It Means for Interpretation

**Bullets:**
- GLP-1 quarterly reports grew from ~6,100/quarter (2021–2022) to ~13,700/quarter (2023–2024)
- Consumer reporters consistently ≥70%; rising from 74.9% → 80.0% after 2023
- Surge coincides with Zepbound approval (Nov 2023) and intense media/social media coverage
- This pattern is consistent with **stimulated/notoriety-driven reporting** — a recognized FAERS limitation
- Consumer-heavy composition: most diagnoses are patient-reported, not clinician-confirmed
- **All signal findings that follow must be interpreted in this context**

**Figure/Table:** Figure 2 (`figure2_quarterly_trend.png`) — full slide  
**Speaker note:** "I'm putting this slide early, before the main findings, because it's the most important interpretive frame. When you see elevated ROR values later, keep in mind that we're looking at a reporting system with a 2.2× volume surge driven partly by media attention, and where 80% of reporters are consumers without clinical confirmation."

---

## Slide 5 — Primary Findings: Pre-Specified Clinical Groups (Figure 3)

**Title:** Pre-Specified Clinical Group Signals — Female and Male Strata

**Bullets:**
- Four of seven pre-specified groups show robust elevated ROR in both sexes:
  - **Pancreatitis:** ROR 5.85 (F), 7.94 (M) — strongest signal; SMQ-aligned
  - **Hypoglycemia:** ROR 2.74 (F), 3.28 (M)
  - **Gallbladder/Biliary:** ROR 2.94 (F), 3.27 (M) — SMQ-aligned
  - **Gastrointestinal:** ROR 2.33 (F), 3.11 (M) — expected class effect
- Renal, psychiatric (composite), and cardiovascular: ROR < 1 (under-represented vs FAERS background)
- Male ROR consistently numerically higher — likely reflects indication channeling and lower male case volume, not biology
- All findings stable under PS-only and age-stratified sensitivity analyses

**Figure/Table:** Figure 3 (`figure3_clinical_groups_forest.png`) — full slide  
**Speaker note:** "These group-level signals are the clearest and most defensible finding of the project. Pancreatitis and gallbladder signals are consistent with existing pharmacology and labeled risks for the class. The consistently higher male ROR across groups reflects the 2:1 female:male case ratio more than a true biological difference — I'll come back to this."

---

## Slide 6 — Sex-Differential Analysis: Formal Testing (Figure 1)

**Title:** Formal Sex-Difference Testing — Z-Test on Log-ROR

**Bullets:**
- 1,829 PTs jointly evaluable in both female and male strata (n ≥ 3 each)
- Z-test on log(ROR_F) vs log(ROR_M), BH-corrected: 244 PTs with significant sex differences
- Signal classification:
  - **210 shared** (both sexes; no significant sex difference)
  - **66 sex-dominant** (10 female-dominant, 56 male-dominant)
  - **186 sex-specific** (signal in one stratum only, tested in both)
  - **266 not evaluable** in one stratum (count below threshold)
- Female-dominant examples: incorrect dosing, counterfeit product, increased appetite
- Male-dominant examples: diarrhoea, abdominal discomfort, injection device errors

**Figure/Table:** Figure 1 (`figure1_sex_scatter.png`) — full slide  
**Speaker note:** "This is the formal answer to my advisor's question about whether I'm just eyeballing ROR differences or actually testing them. The answer is I'm testing them — Z-test, BH-corrected. Most signals are shared. The sex-dominant and sex-specific signals are smaller in number but represent the hypothesis-generating core for clinical follow-up."

---

## Slide 7 — Sex Asymmetry and Its Interpretation

**Title:** Why Male ROR Is Systematically Higher — and Why That Matters

**Bullets:**
- GLP-1 cases: 95,307 female vs 46,406 male (2:1 ratio)
- Indication channeling: semaglutide and liraglutide are prescribed heavily for weight management in women
- Lower male statistical power → fewer male PTs reach evaluation threshold, wider CIs
- Male-dominant signals may partly reflect: (a) lower baseline reporting rates for those PTs in male comparator, (b) indication-specific AE profiles in the smaller male user population
- **This does not mean males truly experience higher event rates** — FAERS cannot establish this
- Appropriate manuscript language: "disproportionately reported" not "higher risk"

**Figure/Table:** Small summary table from `docs/results_locked_master.md` (Section 4)  
**Speaker note:** "This slide is important for the committee. The consistent male > female ROR pattern across all pre-specified groups is not a mysterious sex biology finding — it's a predictable consequence of study design and indication channeling. I need to say this clearly in the manuscript and I'm saying it clearly here."

---

## Slide 8 — Suicidality Sub-Domain Analysis

**Title:** Suicidality Sub-Domain — SMQ-Aligned Analysis in Context of FDA Evaluation

**Bullets:**
- FDA evaluated suicidality signal for GLP-1 class in 2023–2024 (class-level; no causal link confirmed)
- Broader psychiatric composite (22 PTs) is project-defined; spans multiple SMQ domains
- Suicidality sub-domain: 8 PTs aligned with MedDRA SMQ "Suicide/self-injury"
- Cluster-level ROR: **0.67 overall, 0.63 female, 0.67 male** — no elevated signal
- PT-level nuance: SUICIDAL IDEATION shows ROR 1.45 (BH-signal); SUICIDE ATTEMPT (0.28) and COMPLETED SUICIDE (0.16) strongly below 1
- Mixed PT pattern likely reflects **reporting behavior** (ideation over-reported via media awareness) rather than pharmacological signal
- Consistent with FDA's conclusion; illustrates how PT-level and cluster-level analyses can diverge

**Figure/Table:** Small table from `outputs/sensitivity/suicidality_subdomain/`  
**Speaker note:** "The suicidality analysis is a good example of responsible reporting. The PT 'suicidal ideation' looks elevated at face value, but when you look at the full cluster — and especially suicide attempts and completed suicides — the pattern reverses. That divergence is best explained by reporting behavior, not pharmacology. This is exactly the kind of nuance that distinguishes a methods-forward analysis from a headline-grabbing one."

---

## Slide 9 — Sensitivity Analysis Stability

**Title:** Primary Findings Are Stable Across Sensitivity Specifications

**Bullets:**
- Five sensitivity analyses completed:
  - PS-only (primary suspect drugs only): ~30% fewer signals, core group signals preserved
  - min-n ≥ 5 (stricter threshold): ~11% fewer signals — results not driven by sparse cells
  - Age strata (<45, 45–64, ≥65): GI, pancreatitis, gallbladder signals present in all age groups
- **GI, pancreatitis, gallbladder, hypoglycemia signals are robust across all specifications**
- Caveat: 42% of GLP-1 cases have missing age — age strata cover 58% of cases; interpret cautiously
- Two planned analyses not run: 2019–2020 extension (data not loaded), indication restriction (not feasible — 57% of GLP-1 cases have no coded indication)

**Figure/Table:** Sensitivity comparison table from `docs/results_locked_master.md` (Section 6)  
**Speaker note:** "Stability across sensitivity analyses is what makes a pharmacovigilance finding credible. The four clinical group signals that show up in the primary analysis also show up when you restrict to primary-suspect drugs only, raise the count threshold, and break out by age group. That's the story."

---

## Slide 10 — Limitations

**Title:** Key Limitations — What These Findings Cannot Tell Us

**Bullets:**
1. **Spontaneous reporting system:** All results are disproportionality signals, not incidence or risk estimates
2. **Stimulated reporting:** 2.2× volume surge and rising consumer % from 2023 may inflate certain signals
3. **Consumer-heavy composition (≥70%):** Unconfirmed diagnoses; misclassification risk for complex PTs
4. **Sex-volume asymmetry:** 2:1 F:M case ratio; male-specific findings have lower power
5. **Missing age (42%):** Age strata not representative
6. **Indication restriction not feasible:** 57% of GLP-1 cases have no coded indication
7. **No causal inference:** Weber effect, channeling bias, and indication confounding cannot be excluded
8. **SMQ license not held:** Groups are SMQ-inspired, not exact SMQ replications
9. **Psychiatric group:** Project-defined composite; suicidality sub-domain is the strongest anchor

**Figure/Table:** None  
**Speaker note:** "I want to spend real time on this slide. In pharmacovigilance, the limitations section is not a formality — it's where you demonstrate methodological credibility. My most important sentence in the manuscript will be something like: 'These findings generate hypotheses for targeted pharmacoepidemiological study; they do not establish causality, incidence, or true sex-specific risk.'"

---

## Slide 11 — Conclusions and Next Steps

**Title:** Conclusions — What This Study Contributes

**Bullets:**
- **Robust pre-specified signals:** GI, pancreatitis, gallbladder, hypoglycemia detected in both sexes across 16 quarters and multiple sensitivity specifications
- **Formal sex-difference testing:** Most signals are shared; a focused subset shows significant sex-dominant or sex-specific disproportionality — warranting further clinical investigation
- **Suicidality:** Cluster-level ROR < 1 in both sexes; consistent with FDA's class evaluation; nuanced PT-level pattern illustrates reporting behavior effects
- **Stimulated reporting:** Consumer-heavy composition and 2.2× surge are important interpretive frames, not disqualifiers
- **Methodological contribution:** Reproducible pipeline, FDA-aligned deduplication, formal sex-difference test, SMQ-aligned groupings — ready for public GitHub

**Potential next steps:**
- Formal sex × exposure interaction test (Breslow-Day, if warranted)
- EBGM shrinkage analysis for stability check on borderline signals
- Extend to 2019–2020 for liraglutide/exenatide historical context
- Targeted pharmacoepidemiology studies for pancreatitis and gallbladder signals

**Figure/Table:** None  
**Speaker note:** "The main contribution is methodological rigor in a domain where it's easy to over-claim. A 'signal' in FAERS is the beginning of a scientific question, not the end of one. What I've built is a transparent, reproducible platform for asking those questions with appropriate caution."

---

## Slide 12 — Backup / Q&A Slide: Full Signal Count Table

**Title:** [Backup] Primary Signal Detection — Full Stratum Summary

**Content:** Full signal summary table (from `outputs/tables/signal_summary.csv`)

| Stratum | PTs evaluated | Signals (BH) |
|---|---|---|
| Overall | 3,789 | 665 |
| Female | 2,901 | 509 |
| Male | 2,186 | 495 |
| Semaglutide | 2,683 | 714 |
| Liraglutide | 1,375 | 411 |
| Dulaglutide | 1,803 | 335 |
| Exenatide | 752 | 190 |
| Tirzepatide | 1,421 | 244 |

**Speaker note:** Keep as backup for committee questions about molecule-level differences or signal volume. Tirzepatide's relatively lower signal count vs semaglutide despite higher case volume reflects its shorter time on market and different indication profile.
