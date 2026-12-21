-- Flaring and venting of gas (field-reported volumes) against the DESNZ flaring emissions.
-- Used as a consistency check: if both series fall together the two datasets agree.
-- 2017 onwards only: field-level flaring/venting reporting is complete from 2017.
-- Index columns (2017 = 100) let Power BI draw both series on ONE axis (no dual axis).
WITH yearly AS (
    SELECT
        p.year,
        SUM(p.flared_ksm3) / 1e3                               AS flared_mm_sm3,
        SUM(p.vented_ksm3) / 1e3                               AS vented_mm_sm3,
        SUM(p.flared_ksm3) / (SUM(p.boe) / 1e3)                AS flared_ksm3_per_kboe,
        MAX(e.flaring_mt)                                      AS desnz_flaring_mtco2e,
        MAX(e.venting_mt)                                      AS desnz_venting_mtco2e
    FROM production_monthly p
    JOIN annual_emissions e ON e.year = p.year
    WHERE p.onshore_offshore = 'Offshore'
      AND p.is_complete_year = 1
      AND p.year >= 2017
    GROUP BY p.year
)
SELECT
    year,
    ROUND(flared_mm_sm3, 1)                                                          AS flared_mm_sm3,
    ROUND(vented_mm_sm3, 1)                                                          AS vented_mm_sm3,
    ROUND(flared_ksm3_per_kboe, 3)                                                   AS flared_ksm3_per_kboe,
    ROUND(desnz_flaring_mtco2e, 3)                                                   AS desnz_flaring_mtco2e,
    ROUND(desnz_venting_mtco2e, 3)                                                   AS desnz_venting_mtco2e,
    ROUND(100.0 * flared_mm_sm3        / FIRST_VALUE(flared_mm_sm3)        OVER (ORDER BY year), 1) AS flared_index_2017,
    ROUND(100.0 * desnz_flaring_mtco2e / FIRST_VALUE(desnz_flaring_mtco2e) OVER (ORDER BY year), 1) AS desnz_flaring_index_2017
FROM yearly
ORDER BY year;
