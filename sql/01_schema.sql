-- =============================================================================
-- FAERS GLP-1 Signal Detection: Database Schema
-- =============================================================================
-- Purpose:  DDL for raw FAERS ASCII tables (DEMO, DRUG, REAC, INDI, OUTC, THER)
--           plus cleaned/harmonized intermediate tables and analysis datasets.
-- Database: faers_glp1 (PostgreSQL 15)
-- Notes:
--   - All raw tables use TEXT columns to accept heterogeneous quarterly formats.
--   - Harmonized tables enforce typed columns after cleaning.
--   - Schema version: 2026-03
-- =============================================================================

-- ---------------------------------------------------------------------------
-- RAW TABLES (one row per source row, no transformations)
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS raw_demo (
    quarter          TEXT,
    primaryid        TEXT,
    caseid           TEXT,
    caseversion      TEXT,
    i_f_code         TEXT,   -- initial/followup
    event_dt         TEXT,
    mfr_dt           TEXT,
    init_fda_dt      TEXT,
    fda_dt           TEXT,
    rept_cod         TEXT,
    auth_num         TEXT,
    mfr_num          TEXT,
    mfr_sndr         TEXT,
    lit_ref          TEXT,
    age              TEXT,
    age_cod          TEXT,
    age_grp          TEXT,
    sex              TEXT,
    e_sub            TEXT,
    wt               TEXT,
    wt_cod           TEXT,
    rept_dt          TEXT,
    to_mfr           TEXT,
    occp_cod         TEXT,
    reporter_country TEXT,
    occr_country     TEXT
);

CREATE TABLE IF NOT EXISTS raw_drug (
    quarter      TEXT,
    primaryid    TEXT,
    caseid       TEXT,
    drug_seq     TEXT,
    role_cod     TEXT,
    drugname     TEXT,
    prod_ai      TEXT,
    val_vbm      TEXT,
    route        TEXT,
    dose_vbm     TEXT,
    cum_dose_chr TEXT,
    cum_dose_unit TEXT,
    dechal       TEXT,
    rechal       TEXT,
    lot_num      TEXT,
    exp_dt       TEXT,
    nda_num      TEXT,
    dose_amt     TEXT,
    dose_unit    TEXT,
    dose_form    TEXT,
    dose_freq    TEXT
);

CREATE TABLE IF NOT EXISTS raw_reac (
    quarter   TEXT,
    primaryid TEXT,
    caseid    TEXT,
    pt        TEXT,
    drug_rec_act TEXT
);

CREATE TABLE IF NOT EXISTS raw_indi (
    quarter    TEXT,
    primaryid  TEXT,
    caseid     TEXT,
    indi_drug_seq TEXT,
    indi_pt    TEXT
);

CREATE TABLE IF NOT EXISTS raw_outc (
    quarter   TEXT,
    primaryid TEXT,
    caseid    TEXT,
    outc_cod  TEXT
);

CREATE TABLE IF NOT EXISTS raw_ther (
    quarter      TEXT,
    primaryid    TEXT,
    caseid       TEXT,
    dsg_drug_seq TEXT,
    start_dt     TEXT,
    end_dt       TEXT,
    dur          TEXT,
    dur_cod      TEXT
);

-- ---------------------------------------------------------------------------
-- HARMONIZED DEMO  (typed, cleaned)
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS demo_harmonized (
    primaryid        BIGINT,
    caseid           BIGINT,
    caseversion      INTEGER,
    quarter          TEXT,
    sex              CHAR(1),            -- 'F', 'M', or NULL
    age_years        NUMERIC(6,2),       -- normalized to years
    occp_cod         TEXT,               -- reporter occupation/type
    reporter_country TEXT,
    rept_cod         TEXT,               -- EXP, MFR, PER, etc.
    fda_dt           DATE,               -- FDA receipt date (used for dedup)
    event_dt         DATE,               -- adverse event date
    i_f_code         TEXT                -- I = initial, F = followup
);

-- ---------------------------------------------------------------------------
-- DRUG (matched to GLP-1 dictionary)
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS drug_harmonized (
    primaryid         BIGINT,
    caseid            BIGINT,
    drug_seq          INTEGER,
    role_cod          TEXT,              -- PS, SS, C, I
    drugname_raw      TEXT,
    drugname_std      TEXT,              -- standardized uppercase
    molecule          TEXT,             -- semaglutide | liraglutide | etc.
    is_glp1           BOOLEAN,
    prod_ai           TEXT
);

-- ---------------------------------------------------------------------------
-- REACTION
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS reac_harmonized (
    primaryid BIGINT,
    caseid    BIGINT,
    pt        TEXT,                      -- MedDRA Preferred Term (as reported)
    pt_clean  TEXT                       -- uppercased, trimmed
);

-- ---------------------------------------------------------------------------
-- DEDUPLICATION AUDIT
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS dedup_audit (
    caseid           BIGINT,
    n_versions       INTEGER,            -- number of versions seen
    primaryid_kept   BIGINT,             -- primaryid of retained version
    fda_dt_kept      DATE,
    primaryids_dropped TEXT              -- pipe-separated list of dropped primaryids
);

-- ---------------------------------------------------------------------------
-- ANALYSIS DATASET  (one row per case × drug × event after dedup)
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS analysis_dataset (
    primaryid    BIGINT,
    caseid       BIGINT,
    sex          CHAR(1),
    age_years    NUMERIC(6,2),
    fda_dt       DATE,
    event_dt     DATE,
    quarter      TEXT,
    occp_cod     TEXT,
    molecule     TEXT,
    role_cod     TEXT,
    pt           TEXT,
    -- grouped outcome flags (populated by build_analysis_dataset.py)
    grp_gi            BOOLEAN DEFAULT FALSE,
    grp_pancreatitis  BOOLEAN DEFAULT FALSE,
    grp_gallbladder   BOOLEAN DEFAULT FALSE,
    grp_hypoglycemia  BOOLEAN DEFAULT FALSE,
    grp_renal         BOOLEAN DEFAULT FALSE,
    grp_psychiatric   BOOLEAN DEFAULT FALSE,
    grp_cardiovascular BOOLEAN DEFAULT FALSE
);

-- ---------------------------------------------------------------------------
-- ROR RESULTS (populated by ror_analysis.sql)
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS ror_results (
    analysis_label   TEXT,    -- 'overall' | 'female' | 'male' | molecule name
    pt               TEXT,
    n_exposed        INTEGER,
    n_unexposed_pt   INTEGER,
    n_exposed_other  INTEGER,
    n_unexposed_other INTEGER,
    ror              NUMERIC(12,4),
    ci_lower         NUMERIC(12,4),
    ci_upper         NUMERIC(12,4),
    p_value          NUMERIC(12,6),
    bh_adjusted_p    NUMERIC(12,6),
    signal           BOOLEAN,           -- TRUE if ci_lower > 1 AND n_exposed >= 3
    run_ts           TIMESTAMP DEFAULT NOW()
);

-- ---------------------------------------------------------------------------
-- INDEXES
-- ---------------------------------------------------------------------------

CREATE INDEX IF NOT EXISTS idx_raw_demo_caseid    ON raw_demo (caseid);
CREATE INDEX IF NOT EXISTS idx_raw_drug_primaryid ON raw_drug (primaryid);
CREATE INDEX IF NOT EXISTS idx_raw_reac_primaryid ON raw_reac (primaryid);

CREATE INDEX IF NOT EXISTS idx_demo_h_caseid      ON demo_harmonized (caseid);
CREATE INDEX IF NOT EXISTS idx_demo_h_primaryid   ON demo_harmonized (primaryid);
CREATE INDEX IF NOT EXISTS idx_drug_h_primaryid   ON drug_harmonized (primaryid);
CREATE INDEX IF NOT EXISTS idx_reac_h_primaryid   ON reac_harmonized (primaryid);
CREATE INDEX IF NOT EXISTS idx_analysis_sex        ON analysis_dataset (sex);
CREATE INDEX IF NOT EXISTS idx_analysis_pt         ON analysis_dataset (pt);
CREATE INDEX IF NOT EXISTS idx_analysis_molecule   ON analysis_dataset (molecule);
