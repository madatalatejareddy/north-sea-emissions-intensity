"""
Step 3 - Independent checks. Recomputes the key numbers straight from the raw files with
plain pandas (not the SQL) and fails loudly if anything disagrees.
"""
import argparse
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--production", required=True, type=Path)
ap.add_argument("--emissions", required=True, type=Path)
a = ap.parse_args()

fails = []
def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + (f"  [{detail}]" if detail else ""))
    if not ok:
        fails.append(name)

raw = pd.read_csv(a.production, encoding="utf-8-sig", low_memory=False)
con = sqlite3.connect("data/processed/north_sea.db")
q = lambda s: pd.read_sql_query(s, con)

# 1. Row counts
check("production rows loaded = raw rows", q("SELECT COUNT(*) n FROM production_monthly").n[0] == len(raw), f"{len(raw):,}")

# 2. Offshore annual boe recomputed from raw columns
off = raw[raw["Onshore, offshore flag"] == "Offshore"].copy()
liq = (off["Oil production - volume (m3)"].fillna(0) + off["Gas condensate - volume (m3)"].fillna(0)) * 6.28981
gas = (off["Associated gas production - volume (ksm3)"].fillna(0) + off["Dry gas production - volume (ksm3)"].fillna(0)) * (1000 * 35.3147 / 6000)
off["boe"] = liq + gas
exp = (off.groupby("Reporting period year")["boe"].sum() / 1e6).round(2)
got = q("SELECT year, production_mmboe FROM annual_production").set_index("year")["production_mmboe"]
check("annual offshore boe matches raw recompute (all years)", np.allclose(exp.sort_index().values, got.sort_index().values, atol=0.011), f"{len(got)} years")

# 3. Hand-check one year against raw numbers
y24 = off[off["Reporting period year"] == 2024]
oil_m3 = y24["Oil production - volume (m3)"].sum(); cond = y24["Gas condensate - volume (m3)"].sum()
gas24 = y24["Associated gas production - volume (ksm3)"].sum() + y24["Dry gas production - volume (ksm3)"].sum()
hand = (oil_m3 + cond) * 6.28981 / 1e6 + gas24 * 5.8858 / 1e6
check("2024 hand calculation within 0.1% of table", abs(hand / got[2024] - 1) < 0.001, f"{hand:.2f} vs {got[2024]:.2f} MMboe")

# 4. Emissions recomputed with an explicit category list
em = pd.read_excel(a.emissions, sheet_name="UK_by_source")
cats = ["Oil platforms","Gas platforms","Oil - flaring","Gas - flaring","Oil - venting","Gas - venting",
        "Oil terminals","Gas terminals","Oil processing terminals","Gas processing terminals",
        "Oil - exploration drilling","Gas - exploration drilling"]
e2 = em[em["Territorial Emissions Statistics category"].isin(cats) & (em["Included in UK territorial total"] == "Yes")]
exp_e = e2.groupby("Year")["Emissions (MtCO2e)"].sum().round(4)
got_e = q("SELECT year, upstream_mtco2e FROM annual_emissions").set_index("year")["upstream_mtco2e"]
check("annual upstream emissions match raw recompute (all years)", np.allclose(exp_e.sort_index().values, got_e.sort_index().values, atol=1e-3), f"{len(got_e)} years")
check("refineries and gas distribution excluded", not e2["Territorial Emissions Statistics category"].str.contains("refiner|distribution", case=False).any())
check("2024 upstream = 12.63 MtCO2e (hand-added from category values)", abs(got_e[2024] - 12.628) < 0.01, f"{got_e[2024]:.4f}")

# 5. Intensity
ii = q("SELECT * FROM emissions_intensity")
re_int = (ii["upstream_mtco2e"] * 1000 / ii["production_mmboe"]).round(2)
check("intensity = MtCO2e*1000 / MMboe for every year", np.allclose(re_int, ii["kg_co2e_per_boe"], atol=0.011))
check("intensity years contiguous 1990-2024, no duplicates", list(ii.year) == list(range(1990, 2025)))
check("no missing values in intensity table (except first-year YoY)", ii.drop(columns=["intensity_yoy_pct","production_yoy_pct","emissions_yoy_pct"]).notna().all().all())
check("partial year 2026 excluded from intensity", 2026 not in set(ii.year))
yoy = ((ii["kg_co2e_per_boe"] / ii["kg_co2e_per_boe"].shift(1) - 1) * 100).round(1)
check("YoY % from SQL LAG matches pandas", np.allclose(yoy.dropna(), ii["intensity_yoy_pct"].dropna(), atol=0.11))

# 6. Regions and sums
rs = q("SELECT year, SUM(share_of_year_pct) s FROM region_production GROUP BY year")
check("regional shares sum to ~100% each year", rs.s.between(99.5, 100.5).all())
tot = q("SELECT SUM(boe)/1e6 v FROM production_monthly WHERE is_complete_year=1").v[0]
reg = q("SELECT SUM(production_mmboe) v FROM region_production").v[0]
check("region table total = all complete-year production", abs(tot / reg - 1) < 1e-3, f"{reg:,.0f} MMboe")

# 7. Flaring consistency (field-reported volume vs DESNZ emissions)
f = q("SELECT * FROM flaring_venting_trend")
r = np.corrcoef(f["flared_mm_sm3"], f["desnz_flaring_mtco2e"])[0, 1]
check("field-reported flaring tracks DESNZ flaring emissions (r > 0.95)", r > 0.95, f"r = {r:.3f}, {len(f)} years 2017-2024")

# 8. Sanity ranges against widely known facts
peak_year = ii.loc[ii.production_mmboe.idxmax(), "year"]
check("production peaks in 1999 or 2000", peak_year in (1999, 2000), f"peak year {peak_year}")
check("peak output about 4.5 million boe/day (4.0-5.0)", 4.0 < ii.production_mmboe.max() / 366 < 5.0, f"{ii.production_mmboe.max()/366:.2f} MMboe/d")

print("\nALL CHECKS PASSED" if not fails else f"\n{len(fails)} CHECK(S) FAILED: {fails}")
sys.exit(1 if fails else 0)
