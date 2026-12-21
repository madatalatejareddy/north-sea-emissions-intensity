"""
Step 1 - Clean the raw data and load it into a SQLite database.

Inputs (download links in README.md):
  --production  NSTA "UKCS hydrocarbon field production reports PPRS points (WGS84)" CSV
  --emissions   DESNZ "Final UK greenhouse gas emissions 2024, datasets by source" XLSX
Output:
  data/processed/north_sea.db  (tables: production_monthly, emissions_source)
"""
import argparse
import sqlite3
from pathlib import Path

import pandas as pd

# ---- Unit conversions (stated assumptions, see README "Method") -------------
M3_TO_BBL = 6.28981                      # 1 cubic metre of liquid = 6.28981 barrels
SCF_PER_SM3 = 35.3147                    # standard cubic feet in one standard cubic metre
SCF_PER_BOE = 6000                       # industry convention: 6,000 scf of gas = 1 boe
KSM3_GAS_TO_BOE = 1000 * SCF_PER_SM3 / SCF_PER_BOE   # = 5.886 boe per thousand sm3

# Which DESNZ "Territorial Emissions Statistics category" values count as upstream
SOURCE_GROUPS = {
    "Oil platforms": ("Platforms", 1),
    "Gas platforms": ("Platforms", 1),
    "Oil - flaring": ("Flaring", 1),
    "Gas - flaring": ("Flaring", 1),
    "Oil - venting": ("Venting", 1),
    "Gas - venting": ("Venting", 1),
    "Oil terminals": ("Terminals and processing", 1),
    "Gas terminals": ("Terminals and processing", 1),
    "Oil processing terminals": ("Terminals and processing", 1),
    "Gas processing terminals": ("Terminals and processing", 1),
    "Oil - exploration drilling": ("Exploration drilling", 1),
    "Gas - exploration drilling": ("Exploration drilling", 1),
    # downstream: in the same DESNZ subsector but NOT part of the upstream metric
    "Oil refineries": ("Refineries (excluded)", 0),
    "Gas distribution - combustion": ("Gas distribution (excluded)", 0),
    "Gas distribution - leakage": ("Gas distribution (excluded)", 0),
}


def load_production(path: Path) -> pd.DataFrame:
    raw = pd.read_csv(path, encoding="utf-8-sig", low_memory=False)
    out = pd.DataFrame({
        "field_name": raw["Field name"],
        "field_region": raw["Field region"],
        "onshore_offshore": raw["Onshore, offshore flag"],
        "operator": raw["Operator organisation group"].fillna("Unknown"),
        "unit_name": raw["Reporting unit name"],
        "unit_type": raw["Reporting unit type description"],
        "period_yyyymm": raw["Reporting period in yyyymm format"],
        "year": raw["Reporting period year"],
        "month": raw["Reporting period month"],
        "oil_tonnes": raw["Oil production - mass (tonnes)"],
        "oil_m3": raw["Oil production - volume (m3)"],
        "condensate_m3": raw["Gas condensate - volume (m3)"],
        "assoc_gas_ksm3": raw["Associated gas production - volume (ksm3)"],
        "dry_gas_ksm3": raw["Dry gas production - volume (ksm3)"],
        # Flaring/venting are left as NULL when not reported (NOT zero): reporting starts 2016
        "flared_ksm3": raw["Gas flared - volume (ksm3)"],
        "vented_ksm3": raw["Gas vented - volume (ksm3)"],
        "produced_water_m3": raw["Produced water - volume (m3)"],
    })
    # Production columns that do not apply to a unit type are blank in the source: treat as 0 output
    for c in ["oil_tonnes", "oil_m3", "condensate_m3", "assoc_gas_ksm3", "dry_gas_ksm3"]:
        out[c] = out[c].fillna(0.0)
    out["liquids_bbl"] = (out["oil_m3"] + out["condensate_m3"]) * M3_TO_BBL
    out["gas_boe"] = (out["assoc_gas_ksm3"] + out["dry_gas_ksm3"]) * KSM3_GAS_TO_BOE
    out["boe"] = out["liquids_bbl"] + out["gas_boe"]
    # A year counts as complete only when all 12 months are in the file. This works out the
    # partial latest year by itself (e.g. Jan-Sep 2026), so nothing needs editing on a re-run.
    months_per_year = out.groupby("year")["month"].nunique()
    complete_years = months_per_year[months_per_year == 12].index
    out["is_complete_year"] = out["year"].isin(complete_years).astype(int)
    return out


def load_emissions(path: Path) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name="UK_by_source")
    sub = raw[raw["Territorial Emissions Statistics subsector"] == "Oil and gas supply"].copy()
    sub = sub[sub["Included in UK territorial total"] == "Yes"]
    grp = (sub.groupby(["Year", "Territorial Emissions Statistics category", "GHG"], as_index=False)
              ["Emissions (MtCO2e)"].sum())
    grp.columns = ["year", "category", "ghg", "mtco2e"]
    unknown = set(grp["category"]) - set(SOURCE_GROUPS)
    if unknown:
        raise SystemExit(f"Unmapped DESNZ categories, decide scope before continuing: {sorted(unknown)}")
    grp["source_group"] = grp["category"].map(lambda c: SOURCE_GROUPS[c][0])
    grp["in_upstream_scope"] = grp["category"].map(lambda c: SOURCE_GROUPS[c][1])
    return grp


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--production", required=True, type=Path)
    ap.add_argument("--emissions", required=True, type=Path)
    ap.add_argument("--db", default=Path("data/processed/north_sea.db"), type=Path)
    a = ap.parse_args()

    prod = load_production(a.production)
    emis = load_emissions(a.emissions)

    a.db.parent.mkdir(parents=True, exist_ok=True)
    if a.db.exists():
        a.db.unlink()
    with sqlite3.connect(a.db) as con:
        prod.to_sql("production_monthly", con, index=False)
        emis.to_sql("emissions_source", con, index=False)
        con.execute("CREATE INDEX ix_prod_year ON production_monthly(year, onshore_offshore)")
        con.execute("CREATE INDEX ix_emis_year ON emissions_source(year, in_upstream_scope)")
    print(f"production_monthly: {len(prod):,} rows | emissions_source: {len(emis):,} rows")
    print(f"years: production {prod.year.min()}-{prod.year.max()}, emissions {emis.year.min()}-{emis.year.max()}")
    print(f"gas conversion used: 1 ksm3 = {KSM3_GAS_TO_BOE:.4f} boe")
    incomplete = sorted(int(y) for y in prod.loc[prod.is_complete_year == 0, "year"].unique())
    print(f"incomplete years (excluded from annual comparisons): {incomplete}")


if __name__ == "__main__":
    main()
