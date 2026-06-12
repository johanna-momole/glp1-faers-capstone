# Detailed Project Memory: Johanna Momole MBMI Capstone

## Project Identity

Project title:
Sex-Stratified Pharmacovigilance Signal Detection for GLP-1 Therapies Using FAERS

Student:
Johanna Momole

Program:
Master of Biomedical Informatics, University of Pennsylvania

Advisor:
Charles E. Leonard, PharmD, MSCE

Project type:
Methods-forward, hypothesis-generating pharmacovigilance capstone

Primary analytic framing:
This project is focused on adverse event signal detection using spontaneous reporting data from FAERS. It is not designed to estimate incidence, absolute risk, comparative effectiveness, or causal effects.

## Core Research Objective

The project aims to identify and characterize potential adverse event safety signals associated with GLP-1 therapies in FAERS, with particular emphasis on whether disproportionality patterns differ by sex.

The main goal is not to prove that one sex has higher true risk, but to:
- detect signals within female and male strata,
- compare patterns of disproportionality across strata,
- classify signals as shared vs sex-differential,
- generate clinically meaningful hypotheses for further study.

## High-Level Scientific Questions

Primary question:
What adverse event signals are disproportionately reported for GLP-1 therapies in FAERS, and how do these signals differ between female and male reporters?

Supporting questions:
1. Which adverse event preferred terms generate signals overall for GLP-1 therapies?
2. Which signals appear in female-only analyses?
3. Which signals appear in male-only analyses?
4. Which signals are shared across sexes versus potentially sex-differential?
5. How stable are findings under different role-code, time-window, exposure-definition, and event-grouping sensitivity analyses?
6. Can clinically coherent grouped outcomes, including validated or coherent SMQ-style groupings when available, support interpretation of important organ-system patterns?

## Exposure Definition

Target exposure class:
GLP-1 receptor agonists and related incretin therapies of interest.

Target molecules include:
- semaglutide
- liraglutide
- dulaglutide
- exenatide
- tirzepatide

Important note:
Tirzepatide is a dual GIP/GLP-1 agonist but is included in the project scope.

Exposure dictionary requirements:
- Build an uppercase drug dictionary
- Include generic names, brand names, spelling variants, likely formatting variants, and common FAERS naming inconsistencies
- Use fuzzy matching plus manual review
- Preserve an auditable mapping table
- Keep final exposure inclusion logic reproducible and reviewable

Potential exposure analysis modes:
1. Molecule-level analysis
2. Class-level pooled analysis
3. Sensitivity analyses comparing class vs molecule

Role-code sensitivity:
- primary analysis may prioritize PS or clearly defined role settings depending on final workflow
- sensitivity analyses should include PS-only vs PS+SS or other justified role-code combinations

## Data Source

Primary data source:
Public FAERS ASCII quarterly files

Primary time window:
Q1 2021 through Q4 2024

Potential sensitivity/extended window:
2019 through 2024

Expected FAERS tables:
- DEMO
- DRUG
- REAC

Optional supporting tables:
- INDI
- OUTC
- THER

## Inclusion Criteria

Include records/cases where:
- the target drug is present according to the curated drug dictionary
- a valid case identifier structure is available
- an event date is available for the relevant analysis dataset
- sex is recorded as F or M for sex-stratified analyses
- case versioning can be resolved for deduplication using the selected FDA-aligned approach

Primary sex-stratified population:
- female
- male

Important:
Unknown, missing, or non-binary/unmapped sex categories should not be forced into primary sex-stratified analyses. They should be excluded from the primary sex-stratified analysis but quantified and reported descriptively.

## Deduplication Requirements

Deduplication must align with FDA case-version logic.

Advisor feedback explicitly says:
Revise the deduplication approach to align with FDA’s CASEID rule.

Operational implication:
- Deduplicate at the case level using CASEID-based logic
- Retain the most recent version of a case
- Use FDA receipt date, commonly represented as fda_dt or equivalent, to select the most recent case version
- Preserve a reproducible audit trail documenting how duplicate versions were identified and resolved

Deduplication outputs should include:
- counts before and after deduplication
- number of duplicate versions removed
- examples or QA tables demonstrating retained latest versions
- case-level validation summaries

## Outcome Definition

Primary adverse event unit:
MedDRA Preferred Term (PT)

Discovery layer:
A broad scan across PTs with a minimum count threshold and multiple-testing adjustment.

Pre-specified clinical layer:
Grouped outcomes for clinically important adverse event domains, expected to include:
- gastrointestinal
- pancreatitis
- gallbladder/biliary
- hypoglycemia
- renal
- psychiatric
- optional cardiovascular

Advisor preference:
Where possible, use validated, clinically coherent SMQs or SMQ-like groupings, especially for:
- pancreatitis
- gallbladder
- psychiatric

Implication:
Grouped outcome logic should be clinically interpretable and transparently documented.
Maintain mapping tables from PT to grouped categories or SMQ-derived concepts.

## Analysis Framework

### Primary measure

Reporting Odds Ratio (ROR) with 95% confidence interval

### Core signal criteria

A signal may be considered present when all relevant criteria are met, such as:
- lower bound of 95% CI > 1
- minimum adverse event count threshold met
- discovery-adjusted significance threshold met where applicable

Count threshold guidance:
- minimum n >= 3 in core specification
- explore n >= 5 as a stricter threshold in sensitivity analyses

Multiple testing:
Use Benjamini-Hochberg FDR control for the broad PT discovery layer.

### Planned analysis layers

Layer A: Discovery scan
- scan MedDRA PTs broadly
- apply minimum count threshold
- compute disproportionality metrics
- apply BH FDR adjustment
- identify significant signal candidates

Layer B: Pre-specified clinical groups
- evaluate grouped outcomes in targeted organ-system domains
- support cleaner interpretation of clinically meaningful patterns
- use clinically coherent mappings

### Sex-stratified structure

At minimum, report:
- pooled or overall signal detection, if included
- female-only results
- male-only results

Then classify findings as:
- shared signals
- female-only signals
- male-only signals
- potentially sex-differential signals

Recommended descriptive comparison metric:
female-to-male ROR ratio or similarly transparent descriptive comparison

Important:
A descriptive difference in RORs is not automatically a formal statistical test of sex interaction.

## Advisor Feedback That Must Be Incorporated

This advisor feedback is a standing project requirement and should shape analysis design, code, slides, manuscript wording, and QA.

1. Formally test sex differences
Question from advisor:
Should you formally test sex differences rather than just comparing reporting OR magnitudes?

Operational implication:
- consider an explicit formal test for sex differences in signal strength
- distinguish clearly between descriptive female vs male comparisons and formal inference about interaction or heterogeneity
- if a formal test is added, document exact method and assumptions
- if not added in a given stage, note it as pending or under consideration, not ignored

2. Revise deduplication
- align deduplication with FDA CASEID rule
- latest version retained by FDA receipt date logic

3. Check for stimulated reporting
Suggested checks:
- quarterly reporting trends
- consumer vs healthcare professional reporters

Operational implication:
- create descriptive diagnostics for reporting volume over time
- examine reporter-type composition if variable availability supports it
- discuss possible notoriety or stimulated reporting as a limitation

4. Use validated or clinically coherent grouped outcomes where possible
Especially:
- pancreatitis
- gallbladder
- psychiatric

5. Keep interpretation strictly within signal/disproportionality language
Avoid:
- increasing risk
- decreasing risk
- incidence
- causal claims
- real-world event rates inferred from FAERS alone

6. Optional but valuable
- add a shrinkage method such as EBGM as a stability check if feasible

## Sensitivity Analyses

Planned or candidate sensitivity analyses include:
1. PS-only versus PS+SS role-code definitions
2. Class-level exposure versus molecule-level exposure
3. Time-window variation, including expanded years
4. Count threshold variation, such as n >= 3 vs n >= 5
5. Age-stratified analyses, including:
   - <45
   - 45 to 64
   - >=65
6. Possible indication restriction:
   - diabetes vs obesity
   - with strong caveats because indication coding in spontaneous reports can be incomplete or inconsistent
7. Optional shrinkage analysis:
   - EBGM or similar method as a stability check

For each sensitivity analysis:
- specify rationale
- define exact subset logic
- compare headline signal stability
- document departures from the primary specification

## Data Engineering and Database Expectations

Primary database:
PostgreSQL 15

Proposed database name:
faers_glp1

Expected engineering steps:
1. Download and store raw FAERS quarterly ASCII files
2. Organize data in clear quarter-specific folders
3. Load tables into PostgreSQL
4. Harmonize column names and data types across quarters
5. Standardize dates, sex coding, and variable names
6. Build cleaned intermediate tables
7. Join DEMO, DRUG, and REAC into analysis-ready structures
8. Optionally incorporate INDI, OUTC, THER for sensitivity or descriptive analyses
9. Create final analysis dataset(s) with one row per relevant analysis unit
10. Export QA tables and summary files

Suggested raw-data folder convention:
data/raw/YYYYQX/

Recommended reproducibility principles:
- raw files are never edited directly
- all transformations are scripted
- cleaned data layers are versioned logically
- outputs are reproducible from repo scripts

## Suggested Analysis Dataset Structure

At a minimum, support variables such as:
- primaryid
- caseid
- sex
- age
- age unit if available
- event date
- FDA receipt date
- drug name as reported
- standardized drug name
- molecule/class assignment
- role code
- MedDRA PT
- optional SOC / grouped outcome labels
- reporter type if available
- quarter / calendar period indicators

Potential final analysis table concept:
one row per case-drug-event combination after deduplication and harmonization

Important:
Be explicit about the denominator/comparator definition used for each disproportionality analysis.

## QA and Validation Expectations

Every major pipeline step should produce QA outputs.

Examples:
- row counts by quarter and table after import
- missingness summaries
- drug dictionary match rates
- unmatched or ambiguously matched drug names for manual review
- deduplication before/after counts
- sex distribution before and after exclusions
- event-date completeness summaries
- counts by role code
- top PT frequencies overall and by sex
- quarter-by-quarter volume trends
- reporter type summaries if available
- spot-check tables for selected cases

Preferred QA outputs:
- CSV files in a dedicated QA folder
- simple plots where useful
- human-readable markdown summaries when appropriate

## Statistical Interpretation Rules

Always communicate results as:
- disproportionality signals
- reporting patterns
- signal detection findings
- hypothesis-generating observations

Do not communicate findings as:
- incidence
- prevalence
- absolute risk
- causal effects
- true sex-specific biological risk without external validation

Preferred phrasing examples:
- “disproportionately reported”
- “signal detected”
- “elevated reporting odds”
- “requires further evaluation”
- “hypothesis-generating finding”

## Ethics and Governance

This project uses public, de-identified FAERS data.

Expected ethics posture:
- no IRB required for public de-identified data, unless local guidance says otherwise
- report only aggregate findings
- suppress or aggregate very small cells when appropriate, especially counts <3
- avoid any unnecessary presentation that could risk re-identification

## Deliverables

Expected final deliverables include:
1. Manuscript
2. Supplementary materials
   - drug dictionary
   - PT/group mapping logic
   - sensitivity analysis details
3. Slide deck
   - approximately 10 to 12 slides
4. One-page abstract
5. Public reproducible GitHub repository

## Milestones

Key milestone timeline:
- PR1: February 13, 2026 at 10:00 AM
- PR2: March 13, 2026 at 10:00 AM
- PR3: April 10, 2026 at 10:00 AM
- Abstract: April 27, 2026
- Presentation: May 8, 2026 at 2:00 PM
- Final paper: May 11, 2026

Use these deadlines when planning implementation order and writing schedules.

## Tools and Environment

Expected tool stack:
- PostgreSQL 15
- Python
- R
- VS Code
- Jupyter and/or RStudio
- GitHub
- Docker / Docker Compose
- Quarto
- draw.io
- Zotero / Better BibTeX
- Excel or Google Sheets for QA review

Claude should support all of the following work modes:
- engineering
- statistics support
- manuscript drafting
- slide drafting
- figure design
- QA review
- project planning
- repo organization

## Suggested Repository Areas

Claude should help organize the repo around a structure similar to:
- data/raw/
- data/intermediate/
- data/derived/
- sql/
- src/
- notebooks/
- outputs/tables/
- outputs/figures/
- qa/
- docs/
- manuscript/
- slides/
- config/

This structure can be adjusted to the actual repo state.

## Expected Claude Behavior on This Project

When helping on this project, Claude should:
- remember that the project is methods-forward and hypothesis-generating
- preserve advisor feedback as active requirements
- prefer auditable and reproducible workflows
- think like both a data engineer and an epidemiologically cautious analyst
- distinguish pooled, female-only, male-only, and sensitivity outputs clearly
- avoid overstating interpretation
- generate clean project documentation alongside code
- recommend QA artifacts as first-class outputs, not afterthoughts

## Session Startup Template

At the start of each session, Claude should internally orient to:
1. What stage is the capstone currently in?
2. What files already exist?
3. What is the most immediate deliverable?
4. What blocker can be removed today?
5. What implementation step creates the most downstream leverage?

Then Claude should respond with:
- a short understanding of the current project state
- a prioritized plan
- the concrete next action

## First Build Priorities

Unless Johanna specifies otherwise, early build priorities should usually be:
1. establish or audit repo structure
2. define raw-data ingestion workflow
3. create database schema and load scripts
4. implement FDA-aligned deduplication
5. build curated GLP-1 drug dictionary
6. create harmonized analysis dataset
7. produce initial descriptive summaries
8. implement primary ROR pipeline
9. add sex-stratified outputs
10. add sensitivity analyses
11. generate tables/figures for slides and manuscript
12. harden QA and documentation

## Writing Style Preferences for Project Outputs

Use:
- precise academic language
- conservative interpretation
- explicit assumptions
- clean sectioning
- reproducible terminology

Avoid:
- hype language
- hand-wavy phrasing
- causal overreach
- vague claims like “proves” or “demonstrates risk” in relation to FAERS signal analyses

## Final Reminder

This capstone is strongest when it is:
- reproducible
- transparent
- conservative in interpretation
- clinically organized
- statistically careful
- clearly sex-stratified
- aligned with advisor feedback
- easy to defend in a progress presentation, manuscript, and public repo