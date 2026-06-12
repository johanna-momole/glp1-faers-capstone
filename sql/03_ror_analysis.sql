-- =============================================================================
-- FAERS GLP-1: Reporting Odds Ratio (ROR) Signal Detection
-- =============================================================================
-- Method:
--   ROR = (a/b) / (c/d)  where the 2×2 table is:
--     a = reports with target drug AND PT of interest
--     b = reports with target drug AND other PTs
--     c = reports without target drug AND PT of interest
--     d = reports without target drug AND other PTs
--
--   95% CI:  exp( ln(ROR) ± 1.96 * SE )
--   SE of ln(ROR) = sqrt(1/a + 1/b + 1/c + 1/d)
--
--   Signal definition (primary):
--     ci_lower_95 > 1  AND  n_exposed (a) >= 3
--
-- Strata executed:
--   1. overall    – all sex values
--   2. female     – sex = 'F'
--   3. male       – sex = 'M'
--   4. Per-molecule (semaglutide, liraglutide, dulaglutide, exenatide, tirzepatide)
--
-- Denominator / comparator:
--   All other reports in the analysis dataset (same strata) that do NOT
--   involve the exposure class of interest.  Role-code filter applied
--   upstream in analysis_dataset construction.
--
-- Outputs:  ror_results table (truncated+repopulated per run)
-- =============================================================================

TRUNCATE TABLE ror_results;

-- ---------------------------------------------------------------------------
-- Helper: build 2×2 counts for a given stratum
-- Parameters are injected by the caller (psql \set or application layer).
-- This block uses a parameterized CTE pattern.
-- ---------------------------------------------------------------------------

-- OVERALL stratum
WITH
exposed_cases AS (
    SELECT DISTINCT primaryid FROM analysis_dataset
    WHERE is_glp1 = TRUE          -- set upstream; class-level
),
all_pts AS (
    SELECT
        ad.primaryid,
        ad.pt,
        CASE WHEN ec.primaryid IS NOT NULL THEN 1 ELSE 0 END AS is_exposed
    FROM analysis_dataset ad
    LEFT JOIN exposed_cases ec ON ad.primaryid = ec.primaryid
),
counts AS (
    SELECT
        pt,
        SUM(CASE WHEN is_exposed = 1 THEN 1 ELSE 0 END)::BIGINT AS a,  -- exposed + PT
        SUM(CASE WHEN is_exposed = 0 THEN 1 ELSE 0 END)::BIGINT AS c   -- unexposed + PT
    FROM all_pts
    GROUP BY pt
),
totals AS (
    SELECT
        SUM(CASE WHEN is_exposed = 1 THEN 1 ELSE 0 END)::BIGINT AS total_exposed,
        SUM(CASE WHEN is_exposed = 0 THEN 1 ELSE 0 END)::BIGINT AS total_unexposed
    FROM all_pts
),
ror_calc AS (
    SELECT
        'overall'::TEXT AS analysis_label,
        c.pt,
        c.a                                    AS n_exposed,
        (t.total_unexposed - c.c)              AS n_unexposed_other,  -- d
        (t.total_exposed   - c.a)              AS n_exposed_other,    -- b
        c.c                                    AS n_unexposed_pt,
        t.total_exposed,
        t.total_unexposed,
        -- ROR
        CASE
            WHEN c.a = 0 OR (t.total_exposed - c.a) = 0
              OR c.c = 0 OR (t.total_unexposed - c.c) = 0
            THEN NULL
            ELSE (c.a::NUMERIC / NULLIF(t.total_exposed - c.a, 0))
               / (c.c::NUMERIC / NULLIF(t.total_unexposed - c.c, 0))
        END AS ror,
        -- SE of ln(ROR)
        CASE
            WHEN c.a = 0 OR (t.total_exposed - c.a) = 0
              OR c.c = 0 OR (t.total_unexposed - c.c) = 0
            THEN NULL
            ELSE SQRT(
                1.0/c.a
                + 1.0/NULLIF(t.total_exposed - c.a, 0)
                + 1.0/c.c
                + 1.0/NULLIF(t.total_unexposed - c.c, 0)
            )
        END AS se_ln_ror
    FROM counts c, totals t
    WHERE c.a >= 3   -- minimum count threshold (primary spec)
)
INSERT INTO ror_results
    (analysis_label, pt, n_exposed, n_unexposed_pt, n_exposed_other, n_unexposed_other,
     ror, ci_lower, ci_upper, signal)
SELECT
    analysis_label,
    pt,
    n_exposed,
    n_unexposed_pt,
    n_exposed_other,
    n_unexposed_other,
    ror,
    CASE WHEN ror IS NOT NULL AND se_ln_ror IS NOT NULL
         THEN ror * EXP(-1.96 * se_ln_ror) ELSE NULL END AS ci_lower,
    CASE WHEN ror IS NOT NULL AND se_ln_ror IS NOT NULL
         THEN ror * EXP( 1.96 * se_ln_ror) ELSE NULL END AS ci_upper,
    CASE WHEN ror IS NOT NULL AND se_ln_ror IS NOT NULL
         AND ror * EXP(-1.96 * se_ln_ror) > 1.0
         THEN TRUE ELSE FALSE END AS signal
FROM ror_calc;

-- ---------------------------------------------------------------------------
-- FEMALE stratum
-- ---------------------------------------------------------------------------
WITH
exposed_cases AS (
    SELECT DISTINCT primaryid FROM analysis_dataset
    WHERE is_glp1 = TRUE AND sex = 'F'
),
all_pts AS (
    SELECT
        ad.primaryid,
        ad.pt,
        CASE WHEN ec.primaryid IS NOT NULL THEN 1 ELSE 0 END AS is_exposed
    FROM analysis_dataset ad
    LEFT JOIN exposed_cases ec ON ad.primaryid = ec.primaryid
    WHERE ad.sex = 'F'
),
counts AS (
    SELECT
        pt,
        SUM(CASE WHEN is_exposed = 1 THEN 1 ELSE 0 END)::BIGINT AS a,
        SUM(CASE WHEN is_exposed = 0 THEN 1 ELSE 0 END)::BIGINT AS c
    FROM all_pts GROUP BY pt
),
totals AS (
    SELECT
        SUM(CASE WHEN is_exposed = 1 THEN 1 ELSE 0 END)::BIGINT AS total_exposed,
        SUM(CASE WHEN is_exposed = 0 THEN 1 ELSE 0 END)::BIGINT AS total_unexposed
    FROM all_pts
),
ror_calc AS (
    SELECT
        'female'::TEXT AS analysis_label,
        c.pt,
        c.a AS n_exposed,
        (t.total_unexposed - c.c) AS n_unexposed_other,
        (t.total_exposed   - c.a) AS n_exposed_other,
        c.c AS n_unexposed_pt,
        CASE
            WHEN c.a = 0 OR (t.total_exposed - c.a) = 0
              OR c.c = 0 OR (t.total_unexposed - c.c) = 0 THEN NULL
            ELSE (c.a::NUMERIC / NULLIF(t.total_exposed - c.a, 0))
               / (c.c::NUMERIC / NULLIF(t.total_unexposed - c.c, 0))
        END AS ror,
        CASE
            WHEN c.a = 0 OR (t.total_exposed - c.a) = 0
              OR c.c = 0 OR (t.total_unexposed - c.c) = 0 THEN NULL
            ELSE SQRT(1.0/c.a + 1.0/NULLIF(t.total_exposed - c.a,0)
                    + 1.0/c.c + 1.0/NULLIF(t.total_unexposed - c.c,0))
        END AS se_ln_ror
    FROM counts c, totals t WHERE c.a >= 3
)
INSERT INTO ror_results
    (analysis_label, pt, n_exposed, n_unexposed_pt, n_exposed_other, n_unexposed_other,
     ror, ci_lower, ci_upper, signal)
SELECT analysis_label, pt, n_exposed, n_unexposed_pt, n_exposed_other, n_unexposed_other,
    ror,
    CASE WHEN ror IS NOT NULL AND se_ln_ror IS NOT NULL THEN ror * EXP(-1.96 * se_ln_ror) END,
    CASE WHEN ror IS NOT NULL AND se_ln_ror IS NOT NULL THEN ror * EXP( 1.96 * se_ln_ror) END,
    CASE WHEN ror IS NOT NULL AND se_ln_ror IS NOT NULL
         AND ror * EXP(-1.96 * se_ln_ror) > 1.0 THEN TRUE ELSE FALSE END
FROM ror_calc;

-- ---------------------------------------------------------------------------
-- MALE stratum
-- ---------------------------------------------------------------------------
WITH
exposed_cases AS (
    SELECT DISTINCT primaryid FROM analysis_dataset
    WHERE is_glp1 = TRUE AND sex = 'M'
),
all_pts AS (
    SELECT
        ad.primaryid,
        ad.pt,
        CASE WHEN ec.primaryid IS NOT NULL THEN 1 ELSE 0 END AS is_exposed
    FROM analysis_dataset ad
    LEFT JOIN exposed_cases ec ON ad.primaryid = ec.primaryid
    WHERE ad.sex = 'M'
),
counts AS (
    SELECT
        pt,
        SUM(CASE WHEN is_exposed = 1 THEN 1 ELSE 0 END)::BIGINT AS a,
        SUM(CASE WHEN is_exposed = 0 THEN 1 ELSE 0 END)::BIGINT AS c
    FROM all_pts GROUP BY pt
),
totals AS (
    SELECT
        SUM(CASE WHEN is_exposed = 1 THEN 1 ELSE 0 END)::BIGINT AS total_exposed,
        SUM(CASE WHEN is_exposed = 0 THEN 1 ELSE 0 END)::BIGINT AS total_unexposed
    FROM all_pts
),
ror_calc AS (
    SELECT
        'male'::TEXT AS analysis_label,
        c.pt,
        c.a AS n_exposed,
        (t.total_unexposed - c.c) AS n_unexposed_other,
        (t.total_exposed   - c.a) AS n_exposed_other,
        c.c AS n_unexposed_pt,
        CASE
            WHEN c.a = 0 OR (t.total_exposed - c.a) = 0
              OR c.c = 0 OR (t.total_unexposed - c.c) = 0 THEN NULL
            ELSE (c.a::NUMERIC / NULLIF(t.total_exposed - c.a, 0))
               / (c.c::NUMERIC / NULLIF(t.total_unexposed - c.c, 0))
        END AS ror,
        CASE
            WHEN c.a = 0 OR (t.total_exposed - c.a) = 0
              OR c.c = 0 OR (t.total_unexposed - c.c) = 0 THEN NULL
            ELSE SQRT(1.0/c.a + 1.0/NULLIF(t.total_exposed - c.a,0)
                    + 1.0/c.c + 1.0/NULLIF(t.total_unexposed - c.c,0))
        END AS se_ln_ror
    FROM counts c, totals t WHERE c.a >= 3
)
INSERT INTO ror_results
    (analysis_label, pt, n_exposed, n_unexposed_pt, n_exposed_other, n_unexposed_other,
     ror, ci_lower, ci_upper, signal)
SELECT analysis_label, pt, n_exposed, n_unexposed_pt, n_exposed_other, n_unexposed_other,
    ror,
    CASE WHEN ror IS NOT NULL AND se_ln_ror IS NOT NULL THEN ror * EXP(-1.96 * se_ln_ror) END,
    CASE WHEN ror IS NOT NULL AND se_ln_ror IS NOT NULL THEN ror * EXP( 1.96 * se_ln_ror) END,
    CASE WHEN ror IS NOT NULL AND se_ln_ror IS NOT NULL
         AND ror * EXP(-1.96 * se_ln_ror) > 1.0 THEN TRUE ELSE FALSE END
FROM ror_calc;

-- NOTE: Per-molecule strata follow the same pattern with
-- WHERE molecule = '<name>' added to the CTE filters.
-- Molecule-level strata are run from src/build_analysis_dataset.py
-- which iterates over each molecule and calls a parameterized version.
