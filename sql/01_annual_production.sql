-- Annual offshore production, converted to barrels of oil equivalent (boe).
-- Offshore only: platform and terminal emissions in the DESNZ inventory relate to offshore activity.
SELECT
    year,
    COUNT(DISTINCT period_yyyymm)                       AS months_reported,
    MAX(is_complete_year)                               AS is_complete_year,
    ROUND(SUM(oil_tonnes) / 1e6, 3)                     AS oil_mt,
    ROUND(SUM(liquids_bbl) / 1e6, 2)                    AS liquids_mmbbl,
    ROUND(SUM(gas_boe) / 1e6, 2)                        AS gas_mmboe,
    ROUND(SUM(boe) / 1e6, 2)                            AS production_mmboe
FROM production_monthly
WHERE onshore_offshore = 'Offshore'
GROUP BY year
ORDER BY year;
