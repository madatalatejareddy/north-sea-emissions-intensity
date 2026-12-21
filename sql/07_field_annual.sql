-- Field-by-year detail table for Power BI drill-through (about 12k rows, far lighter than monthly data).
SELECT
    year,
    field_name,
    field_region,
    onshore_offshore,
    operator,
    unit_type,
    is_complete_year,
    ROUND(SUM(oil_tonnes) / 1e3, 1)            AS oil_kt,
    ROUND(SUM(boe) / 1e6, 4)                   AS production_mmboe,
    ROUND(SUM(flared_ksm3), 0)                 AS flared_ksm3,
    ROUND(SUM(vented_ksm3), 0)                 AS vented_ksm3
FROM production_monthly
GROUP BY year, field_name, field_region, onshore_offshore, operator, unit_type, is_complete_year
HAVING SUM(boe) > 0
ORDER BY year, field_name;
