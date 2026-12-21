-- Production by UKCS region and year, with each region's share of that year's total.
WITH by_region AS (
    SELECT
        year,
        field_region,
        SUM(boe) / 1e6 AS production_mmboe
    FROM production_monthly
    WHERE is_complete_year = 1
    GROUP BY year, field_region
)
SELECT
    year,
    field_region,
    ROUND(production_mmboe, 2) AS production_mmboe,
    ROUND(100.0 * production_mmboe / SUM(production_mmboe) OVER (PARTITION BY year), 1) AS share_of_year_pct
FROM by_region
ORDER BY year, field_region;
