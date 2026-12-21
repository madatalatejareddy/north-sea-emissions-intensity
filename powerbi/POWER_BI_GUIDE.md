# Power BI build guide

These are the steps behind `North Sea Emissions Intensity.pbix`, the 5-page dashboard built from the CSVs in `outputs/powerbi/` in Power BI Desktop (Windows).

> Menu names vary slightly between Power BI Desktop versions.

## 1. Load the data (5 minutes)

1. Open Power BI Desktop. **Home > Get data > Text/CSV**.
2. Load these six files from `outputs/powerbi/` one at a time, choosing **Load** each time:
   `emissions_intensity.csv`, `annual_emissions.csv`, `region_production.csv`, `operator_ranking.csv`, `flaring_venting_trend.csv`, `field_annual.csv`
3. In **Data view**, for each table select the `year` column, then **Column tools > Summarization > Don't summarize**. Make sure the data type is **Whole number**.
4. Do not create relationships. Each page uses one table, which keeps the model simple and avoids filter surprises.

## 2. Create the measures

Select the `emissions_intensity` table, then **Home > New measure**. Add these one by one:

```DAX
Production (MMboe) = SUM ( emissions_intensity[production_mmboe] )

Upstream Emissions (MtCO2e) = SUM ( emissions_intensity[upstream_mtco2e] )

Emissions Intensity (kg per boe) =
DIVIDE ( [Upstream Emissions (MtCO2e)] * 1000, [Production (MMboe)] )

Latest Year = MAXX ( ALL ( emissions_intensity ), emissions_intensity[year] )

Production Latest (MMboe) =
VAR y = [Latest Year]
RETURN CALCULATE ( [Production (MMboe)], emissions_intensity[year] = y )

Emissions Latest (MtCO2e) =
VAR y = [Latest Year]
RETURN CALCULATE ( [Upstream Emissions (MtCO2e)], emissions_intensity[year] = y )

Intensity Latest (kg per boe) =
VAR y = [Latest Year]
RETURN CALCULATE ( [Emissions Intensity (kg per boe)], emissions_intensity[year] = y )

Production Change vs 1990 =
DIVIDE ( [Production Latest (MMboe)],
         CALCULATE ( [Production (MMboe)], emissions_intensity[year] = 1990 ) ) - 1

Emissions Change vs 1990 =
DIVIDE ( [Emissions Latest (MtCO2e)],
         CALCULATE ( [Upstream Emissions (MtCO2e)], emissions_intensity[year] = 1990 ) ) - 1

Intensity Change vs 1990 =
DIVIDE ( [Intensity Latest (kg per boe)],
         CALCULATE ( [Emissions Intensity (kg per boe)], emissions_intensity[year] = 1990 ) ) - 1
```

Then select the `annual_emissions` table and add three more:

```DAX
Flaring 2024 (Mt CO2e) = CALCULATE ( SUM ( annual_emissions[flaring_mt] ), annual_emissions[year] = 2024 )

Flaring vs 2000 =
DIVIDE ( [Flaring 2024 (Mt CO2e)],
         CALCULATE ( SUM ( annual_emissions[flaring_mt] ), annual_emissions[year] = 2000 ) ) - 1

Platforms Share 2024 =
DIVIDE ( CALCULATE ( SUM ( annual_emissions[platforms_mt] ), annual_emissions[year] = 2024 ),
         CALCULATE ( SUM ( annual_emissions[upstream_mtco2e] ), annual_emissions[year] = 2024 ) )
```

Format the "Change vs 1990" measures and `Flaring vs 2000` with the custom format `+0%;-0%;0%` so rises show a plus sign, and `Platforms Share 2024` as `0%`. Expected values: production about -58%, emissions about -42%, intensity about +38%, intensity latest about 31.6. If yours differ, something is wrong.

## 3. Build the pages

Colours (same as the README charts): blue `#257de0`, orange `#f47230`, aqua `#00b894`, yellow `#f2a600`. They are saved in `north_sea_theme.json` in this folder: **Design > Themes > Import theme**.

The page size is 1920 x 1080. Every page has a title text box across the top (x 32, y 10, width 1856) with a one-line headline and a short summary that names the source.

### Page 1: Overview ("Output is falling faster than emissions")
- **Card (one card visual, six values):** Production Latest, Production Change vs 1990, Emissions Latest, Emissions Change vs 1990, Intensity Latest, Intensity Change vs 1990. Rename each value in the visual (for example "Per barrel vs 1990").
- **Line chart:** X-axis `emissions_intensity[year]`. Y-axis: `production_index_1990`, `emissions_index_1990`, `intensity_index_1990`. These index columns are already scaled so 1990 = 100, so all three share one axis. Do not use a secondary axis.
- **Title text box:** "Is the UK North Sea getting cleaner per barrel?" with the 58% / 42% / 38% summary underneath.
- **Scope note** under the chart: the NSTA publishes its own intensity figure on a different basis, so the two are not directly comparable (see the README).

### Page 2: Emissions by source
- **Stacked column chart** from `annual_emissions`: X-axis `year`; Y-axis `platforms_mt`, `flaring_mt`, `terminals_mt`, `venting_mt`, `drilling_mt`.
- **Card (three values):** Platforms Share 2024, Flaring 2024 (Mt CO2e), Flaring vs 2000.

### Page 3: Production by region
- **Stacked area chart** from `region_production`: X-axis `year`; Y-axis `production_mmboe`; Legend `field_region`.
- Second visual: same fields as a **100% stacked column chart** to show shares.
- Add a text box: CNS = Central North Sea, NNS = Northern, SNS = Southern, IS = Irish Sea, WoS = West of Shetland, LAND = onshore.
- **Filter both visuals to year 1990 or later** (Filters pane > year > Advanced filtering > is greater than or equal to 1990). Southern North Sea gas only appears in the data from 1983, so earlier years understate output.

### Page 4: Operators
- **Bar chart** from `operator_ranking`: Y-axis `operator`, X-axis `production_mmboe`, sorted descending.
- **Table:** `operator`, `production_mmboe`, `fields`, `flared_ksm3_per_kboe` (thousand sm3 flared per thousand boe, which is the same as sm3 per boe). Turn **Totals** off: adding up the ratios gives a meaningless number.
- **Text box (required):** "Not a league table: gas-field operators flare very little by nature, so these figures compare portfolios as much as performance."

### Page 5: Flaring check
- **Line chart** from `flaring_venting_trend`: X-axis `year`; Y-axis `flared_index_2017` and `desnz_flaring_index_2017` (both start at 100 in 2017, so no second axis is needed).
- Text box: "Field-reported flared gas and government flaring emissions move together (r = 0.996, 2017 to 2024). This is a consistency check, not independent proof."

### Optional: field detail
- Table from `field_annual` with slicers for `year`, `field_region` and `operator`.

## 4. Polish and save
1. Optional: add a **year slicer** (Between style) on page 2 using `annual_emissions[year]`. The cards on page 1 always show 2024, so a slicer there would only move the chart.
2. Keep titles short and plain, with one idea per page.
3. Name the pages as above. **File > Save as** `North Sea Emissions Intensity.pbix`.
4. **File > Export > Export to PDF** for a shareable copy (saved in `outputs/dashboard/`, with a PNG of each page).
5. Do not use "Publish to web" unless you are happy for the report to be public.
