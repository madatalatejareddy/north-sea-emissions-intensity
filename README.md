# UK North Sea: oil and gas production vs upstream emissions

[![lint](https://github.com/madatalatejareddy/north-sea-emissions-intensity/actions/workflows/lint.yml/badge.svg)](https://github.com/madatalatejareddy/north-sea-emissions-intensity/actions/workflows/lint.yml)

**Is the UK North Sea getting cleaner per barrel as output falls?**
This project joins two public datasets, field-level production from the North Sea Transition Authority (NSTA) and the UK government's greenhouse gas inventory (DESNZ), and measures upstream emissions per barrel of oil equivalent (boe) from 1990 to 2024.

Built by Teja Reddy Madatala (MSc IT for the Energy Industry, Robert Gordon University), December 2026.
Tools: **Python** (pandas) for cleaning and loading, **SQL** (SQLite) for the analysis, **Power BI** for a 5-page dashboard (`powerbi/North Sea Emissions Intensity.pbix`, PDF and screenshots in `outputs/dashboard/`).

## What I found

| Measure | 1990 | Peak | 2024 | Change vs 1990 |
|---|---|---|---|---|
| Offshore production (million boe) | 945 | 1,660 (2000) | 400 | **-58%** |
| Upstream emissions (MtCO2e) | 21.7 | 29.0 (1998) | 12.6 | **-42%** |
| Emissions per barrel (kg CO2e per boe) | 22.9 | 34.4 (2013) | 31.6 | **+38%** |

- Output has fallen faster than emissions, so each barrel now carries about 38% more upstream emissions than in 1990. Intensity was lowest in 1999 (16.5), at the production peak (1999 to 2000), and highest in 2013 (34.4).
- Platforms are 54% to 66% of upstream emissions in every year. Flaring emissions are down 66% since 2000 (5.7 to 1.9 MtCO2e).
- Field-reported flared gas fell 53% between 2017 and 2024 and DESNZ flaring emissions fell 53% too (correlation 0.996 over those 8 years).
- The intensity finding holds if the gas conversion assumption is changed: with 5,000 to 7,000 scf per boe, 2024 intensity is 34% to 41% above 1990.

A likely explanation is the one usually given for mature basins: platforms, terminals and processing carry fixed energy needs, so emissions fall more slowly than output. This project shows the pattern but does **not** test that explanation.

**See the working:** the [walkthrough notebook](notebooks/walkthrough.ipynb) rebuilds the -58%, -42% and +38% step by step from the CSVs in this repo. GitHub shows it with its results, so there is nothing to install.

## How this compares with NSTA's published figures

The NSTA publishes its own emissions monitoring. The trends here line up with it closely; the intensity level does not.

| Measure | This project | NSTA |
|---|---|---|
| Upstream emissions, 2018 to 2024 | -32% | -34% [1] |
| Flaring, 2018 to 2024 | -53% | -51% [2] |
| Output in 2024 | about 1.09 million boe a day | about 1.1 million boe a day [3] |
| Emissions per boe in 2024 | 31.6 kg CO2e (29.9 in 2023) | about 24 kg CO2e, unchanged from 2023 [4] |

The two intensity figures are **not directly comparable**. NSTA's UK-wide average divides emissions from offshore fields and terminals by oil and *net* gas production, and its facility average divides installation emissions (EEMS) by sales production [5]. This project divides the DESNZ inventory total by *gross* field production, with gas converted at 6,000 scf per boe. Leaving terminals out of this project's figure gives 26.1 kg for 2024. I have not yet reconciled the remaining gap, so the +38% here is a long-run trend measured on one consistent basis, not a replacement for NSTA's published figure.

[1] [NSTA, Emissions Monitoring Report 2025](https://www.nstauthority.co.uk/news-publications/emissions-monitoring-report-2025/)
[2] [NSTA news release on the 2025 report](https://www.nstauthority.co.uk/news-publications/emissions-down-by-a-third-since-2018-but-bold-action-needed-to-secure-oil-and-gas-industry-s-leading-role-in-energy-transition/)
[3] NSTA UKCS Unit Operating Cost report, as reported by [Rigzone](https://www.rigzone.com/news/north_sea_production_emissions_fall_for_6th_straight_year-15-oct-2026-184854-article/)
[4] NSTA Emissions Monitoring Report 2025, as reported by [Argus Media](https://www.argusmedia.com/en/news-and-insights/latest-market-news/2727225-uk-oil-gas-industry-to-miss-2040-co2-target-regulator)
[5] [NSTA, Emissions Monitoring Report 2025 methodology](https://www.nstauthority.co.uk/media/xapbqieh/emr-2025-methodology.pdf)

## Power BI dashboard

![Dashboard overview](outputs/dashboard/01_overview.png)

| Page | What it shows |
|---|---|
| Overview | 2024 output, emissions and emissions per barrel, each against 1990, plus all three indexed to 1990 = 100, with a note on comparing with NSTA |
| Emissions by source | Upstream emissions by source since 1990, platforms' share and the fall in flaring since 2000 |
| Production by region | Output by UKCS region since 1990, in volume and as a share of each year |
| Operators | Top 20 offshore operators by 2025 output, with fields operated and flaring per thousand boe |
| Flaring check | Field-reported flared gas against DESNZ flaring emissions, indexed to 2017 = 100 |

The full report is in `outputs/dashboard/North Sea Emissions Intensity.pdf`. The `.pbix` file reads the CSVs in `outputs/powerbi/` (on another computer, repoint them under **Transform data > Data source settings**), and its theme is `powerbi/north_sea_theme.json`.

### Charts from the Python pipeline

![Output vs emissions](outputs/charts/01_output_vs_emissions_indexed.png)
![Emissions by source](outputs/charts/02_emissions_by_source.png)
![Flaring consistency](outputs/charts/03_flaring_consistency.png)

## Data

| Dataset | Publisher | Coverage |
|---|---|---|
| UKCS hydrocarbon field production reports (PPRS) | NSTA Open Data | 136,516 monthly field records, Jan 1975 to Sep 2026 |
| Final UK greenhouse gas emissions 2024, datasets by source | DESNZ | 1990 to 2024, by source |

Download links and file names are in `data/raw/README.md`. Raw files are not stored in this repo.

**Licences and attribution.** Production data: contains information provided by the North Sea Transition Authority, used under the [NSTA Open User Licence](https://www.nstauthority.co.uk/data-and-insights/about-nsta-data/documentation/). Emissions data: contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Neither publisher has reviewed or endorsed this project.

## Method

1. **Clean (Python, `src/01_build_database.py`).** Load both files, rename columns, convert units, and write a SQLite database. Blank production columns for unit types they do not apply to are treated as zero output. Flaring and venting stay blank (NULL) where not reported, never zero.
2. **Scope the emissions.** From the DESNZ "Oil and gas supply" subsector I keep platforms, flaring, venting, exploration drilling, terminals and processing terminals. **Refineries and gas distribution are excluded** because they are downstream. The script stops if it meets a category it has not been told how to classify.
3. **Convert production to barrels of oil equivalent.** Oil plus gas condensate: 1 m3 = 6.28981 barrels. Gas: 6,000 scf = 1 boe (industry convention), which is 5.886 boe per thousand standard m3.
4. **Analyse (SQL, `sql/`).** Seven queries using joins, CTEs and window functions (`LAG`, `FIRST_VALUE`, `RANK`, `SUM() OVER`). Each result is exported as a CSV for Power BI in `outputs/powerbi/`.
5. **Verify (`pytest`, `tests/`).** 16 tests recompute the key numbers with plain pandas instead of the project's SQL, starting from the raw files for production and emissions, and fail on any mismatch (annual production, annual emissions, intensity, year-on-year changes, regional shares, sanity ranges such as the production peak). `src/03_verify.py` runs the same tests as step 3 of the pipeline.

Intensity in kg CO2e per boe = MtCO2e x 1000 / million boe.

## Limitations

- **Emissions are national totals.** The intensity figure is UK-wide. It cannot be split by field or operator with these datasets.
- **Offshore production only** is used as the denominator. Onshore output is about 2% of oil volume.
- **Production is gross output**, not sales. The boe conversion is an assumption (tested above).
- **2026 is a partial year** (January to September), so it is excluded from annual comparisons. A year counts as complete only when all 12 months are reported.
- **Southern North Sea gas appears in the production data only from 1983**, so totals before then understate gas. The analysis and the dashboard's regional charts start in 1990.
- **The intensity level is not directly comparable with NSTA's published figure** (see the comparison above).
- **Flaring and venting are only reported at field level from 2016, completely from 2017**, so those comparisons start in 2017.
- **The flaring agreement is a consistency check, not independent proof.** The government inventory is likely built partly from the same operator reports.
- **The operator table is not a league table.** Gas-field operators flare very little by nature, so flaring per barrel compares portfolios as much as performance.
- DESNZ revises its whole time series each year, so figures can change in later releases.

## Run it yourself

You need Python 3.12 or newer and the two raw files (see `data/raw/README.md`).

```bash
pip install -r requirements.txt
python run_all.py --production data/raw/<production csv> --emissions data/raw/final-greenhouse-gas-emissions-2024-by-source-datasets.xlsx
```

`run_all.py` runs the four steps in order and stops at the first one that fails. To run them one at a time:

```bash
python src/01_build_database.py --production data/raw/<production csv> --emissions data/raw/final-greenhouse-gas-emissions-2024-by-source-datasets.xlsx
python src/02_run_sql.py
python src/03_verify.py --production data/raw/<production csv> --emissions data/raw/final-greenhouse-gas-emissions-2024-by-source-datasets.xlsx
python src/04_make_charts.py
```

`03_verify.py` prints PASSED or FAILED for each test. To keep a record, run it with `> outputs/verification_log.txt` on the end.

With both files in `data/raw/` and steps 1 and 2 done, `pytest` on its own runs the same tests. Without the raw files the tests are skipped, not passed.

To run the walkthrough notebook yourself you don't need the raw files, only Jupyter:

```bash
pip install -r requirements.txt notebook
jupyter notebook notebooks/walkthrough.ipynb
```

## Repository layout

```
run_all.py  runs the whole pipeline with one command
src/        Python: build database, run SQL, verify, charts
tests/      16 pytest tests that recompute and check the results
notebooks/  walkthrough of the headline numbers, runs without the raw data
sql/        the seven analysis queries
outputs/    powerbi/ (CSVs for the dashboard), charts/ (PNG previews) and dashboard/ (PDF and page screenshots)
powerbi/    the Power BI report (.pbix), its theme, and the build guide with DAX measures
data/raw/   download instructions (raw files not stored)
LICENSE     MIT licence for the code
.github/    workflow that lints the code on every push
```

## What I would do next

- Add installation-level emissions from the UK Emissions Trading Scheme to compare operators.
- Model intensity against production decline to test the mature-basin explanation.
- Reconcile this intensity figure with NSTA's published one, using NSTA's emissions monitoring data.
- Re-run when DESNZ publishes the 2025 figures.

## Licence

The code is released under the MIT licence (see `LICENSE`). The data belongs to its publishers and is used under the licences listed above.
