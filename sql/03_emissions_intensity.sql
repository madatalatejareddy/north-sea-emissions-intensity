-- Headline metric: upstream emissions per barrel of oil equivalent produced.
-- Complete years only, 1990 onwards (the overlap of both datasets).
-- kg CO2e per boe = (MtCO2e * 1e9 kg) / (MMboe * 1e6 boe) = MtCO2e * 1000 / MMboe
WITH joined AS (
    SELECT
        p.year,
        p.production_mmboe,
        e.upstream_mtco2e,
        ROUND(e.upstream_mtco2e * 1000.0 / p.production_mmboe, 2) AS kg_co2e_per_boe
    FROM annual_production p
    JOIN annual_emissions  e ON e.year = p.year
    WHERE p.is_complete_year = 1
      AND p.year >= 1990
),
with_change AS (
    SELECT
        *,
        LAG(kg_co2e_per_boe) OVER (ORDER BY year)    AS prev_intensity,
        LAG(production_mmboe) OVER (ORDER BY year)   AS prev_production,
        LAG(upstream_mtco2e)  OVER (ORDER BY year)   AS prev_emissions,
        FIRST_VALUE(kg_co2e_per_boe)   OVER (ORDER BY year) AS base_intensity,
        FIRST_VALUE(production_mmboe)  OVER (ORDER BY year) AS base_production,
        FIRST_VALUE(upstream_mtco2e)   OVER (ORDER BY year) AS base_emissions,
        MAX(production_mmboe) OVER ()                       AS peak_production
    FROM joined
)
SELECT
    year,
    production_mmboe,
    upstream_mtco2e,
    kg_co2e_per_boe,
    ROUND(100.0 * (kg_co2e_per_boe  / prev_intensity  - 1), 1) AS intensity_yoy_pct,
    ROUND(100.0 * (production_mmboe / prev_production - 1), 1) AS production_yoy_pct,
    ROUND(100.0 * (upstream_mtco2e  / prev_emissions  - 1), 1) AS emissions_yoy_pct,
    ROUND(100.0 * kg_co2e_per_boe   / base_intensity,  1)      AS intensity_index_1990,
    ROUND(100.0 * production_mmboe  / base_production, 1)      AS production_index_1990,
    ROUND(100.0 * upstream_mtco2e   / base_emissions,  1)      AS emissions_index_1990,
    ROUND(100.0 * production_mmboe  / peak_production, 1)      AS pct_of_peak_production
FROM with_change
ORDER BY year;
