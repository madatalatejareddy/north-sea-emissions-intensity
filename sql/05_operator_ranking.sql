-- Operators ranked by production in the latest complete year, with flaring and venting
-- per thousand boe. Flaring/venting reporting is complete from 2017, so 2025 is valid.
SELECT
    RANK() OVER (ORDER BY SUM(boe) DESC)                          AS production_rank,
    operator,
    COUNT(DISTINCT field_name)                                     AS fields,
    ROUND(SUM(boe) / 1e6, 2)                                       AS production_mmboe,
    ROUND(SUM(flared_ksm3), 0)                                     AS flared_ksm3,
    ROUND(SUM(vented_ksm3), 0)                                     AS vented_ksm3,
    ROUND(SUM(flared_ksm3) / (SUM(boe) / 1e3), 3)                  AS flared_ksm3_per_kboe,
    ROUND(SUM(vented_ksm3) / (SUM(boe) / 1e3), 4)                  AS vented_ksm3_per_kboe
FROM production_monthly
WHERE year = (SELECT MAX(year) FROM production_monthly WHERE is_complete_year = 1)
  AND onshore_offshore = 'Offshore'
GROUP BY operator
HAVING SUM(boe) > 0
ORDER BY production_mmboe DESC
LIMIT 20;
