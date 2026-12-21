-- Annual upstream oil and gas emissions (MtCO2e), split by source group.
-- Refineries and gas distribution sit in the same DESNZ subsector but are downstream, so they are excluded.
SELECT
    year,
    ROUND(SUM(CASE WHEN source_group = 'Platforms'                THEN mtco2e END), 4) AS platforms_mt,
    ROUND(SUM(CASE WHEN source_group = 'Flaring'                  THEN mtco2e END), 4) AS flaring_mt,
    ROUND(SUM(CASE WHEN source_group = 'Venting'                  THEN mtco2e END), 4) AS venting_mt,
    ROUND(SUM(CASE WHEN source_group = 'Terminals and processing' THEN mtco2e END), 4) AS terminals_mt,
    ROUND(SUM(CASE WHEN source_group = 'Exploration drilling'     THEN mtco2e END), 4) AS drilling_mt,
    ROUND(SUM(mtco2e), 4)                                                              AS upstream_mtco2e
FROM emissions_source
WHERE in_upstream_scope = 1
GROUP BY year
ORDER BY year;
