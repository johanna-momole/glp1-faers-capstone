-- =============================================================================
-- FAERS GLP-1: FDA-Aligned Deduplication
-- =============================================================================
-- Strategy:  For each CASEID, retain the single PRIMARYID corresponding to
--            the latest FDA receipt date (fda_dt).  Ties are broken by the
--            highest caseversion, then by the numerically largest primaryid.
--
-- Reference: FDA FAERS technical documentation, CASEID deduplication guidance.
--
-- Inputs:    demo_harmonized  (must be populated first)
-- Outputs:   dedup_audit      (audit trail)
--            A view `demo_deduped` exposing only retained rows.
-- =============================================================================

-- Step 1: Identify the kept primaryid per caseid
WITH version_ranked AS (
    SELECT
        caseid,
        primaryid,
        fda_dt,
        caseversion,
        ROW_NUMBER() OVER (
            PARTITION BY caseid
            ORDER BY
                fda_dt       DESC NULLS LAST,
                caseversion  DESC NULLS LAST,
                primaryid    DESC
        ) AS rn,
        COUNT(*) OVER (PARTITION BY caseid) AS n_versions
    FROM demo_harmonized
),
kept AS (
    SELECT caseid, primaryid AS primaryid_kept, fda_dt AS fda_dt_kept, n_versions
    FROM version_ranked
    WHERE rn = 1
),
dropped AS (
    SELECT
        vr.caseid,
        STRING_AGG(vr.primaryid::TEXT, '|' ORDER BY vr.primaryid) AS primaryids_dropped
    FROM version_ranked vr
    JOIN kept k ON vr.caseid = k.caseid
    WHERE vr.primaryid <> k.primaryid_kept
    GROUP BY vr.caseid
)
-- Step 2: Populate audit table
INSERT INTO dedup_audit (caseid, n_versions, primaryid_kept, fda_dt_kept, primaryids_dropped)
SELECT
    k.caseid,
    k.n_versions,
    k.primaryid_kept,
    k.fda_dt_kept,
    d.primaryids_dropped
FROM kept k
LEFT JOIN dropped d ON k.caseid = d.caseid
ON CONFLICT DO NOTHING;

-- Step 3: Create a reusable view of deduplicated demo rows
CREATE OR REPLACE VIEW demo_deduped AS
SELECT dh.*
FROM demo_harmonized dh
JOIN dedup_audit da ON dh.primaryid = da.primaryid_kept;

-- Step 4: QA summary (print to log — capture in qa/ via psql \o)
SELECT
    COUNT(DISTINCT caseid)   AS unique_cases_before_dedup,
    COUNT(DISTINCT primaryid_kept) AS unique_cases_after_dedup,
    SUM(n_versions - 1)      AS duplicate_versions_removed,
    SUM(CASE WHEN n_versions > 1 THEN 1 ELSE 0 END) AS cases_with_multiple_versions
FROM dedup_audit;
