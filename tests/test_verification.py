"""
Independent checks on the headline numbers. Production and emissions are recomputed from the raw
files with plain pandas, not with the project's SQL, so a mistake in the pipeline shows up here.
"""
import numpy as np
import pandas as pd
import pytest

# Written out again on purpose instead of imported from src/, so the checks stay independent
M3_TO_BBL = 6.28981
KSM3_GAS_TO_BOE = 1000 * 35.3147 / 6000

UPSTREAM_CATEGORIES = [
    "Oil platforms", "Gas platforms", "Oil - flaring", "Gas - flaring", "Oil - venting", "Gas - venting",
    "Oil terminals", "Gas terminals", "Oil processing terminals", "Gas processing terminals",
    "Oil - exploration drilling", "Gas - exploration drilling",
]


@pytest.fixture(scope="module")
def offshore(raw_production):
    return raw_production[raw_production["Onshore, offshore flag"] == "Offshore"]


@pytest.fixture(scope="module")
def production(query):
    """Production in million boe, by year."""
    return query("SELECT year, production_mmboe FROM annual_production").set_index("year")["production_mmboe"]


@pytest.fixture(scope="module")
def emissions(query):
    """Upstream emissions in MtCO2e, by year."""
    return query("SELECT year, upstream_mtco2e FROM annual_emissions").set_index("year")["upstream_mtco2e"]


@pytest.fixture(scope="module")
def intensity(query):
    return query("SELECT * FROM emissions_intensity ORDER BY year")


# ---- Production ---------------------------------------------------------------

def test_every_raw_production_row_is_loaded(raw_production, query):
    loaded = query("SELECT COUNT(*) AS n FROM production_monthly")["n"][0]
    assert loaded == len(raw_production)


def test_annual_production_matches_raw_files(offshore, production):
    liquids_m3 = offshore["Oil production - volume (m3)"].fillna(0) + offshore["Gas condensate - volume (m3)"].fillna(0)
    gas_ksm3 = (offshore["Associated gas production - volume (ksm3)"].fillna(0)
                + offshore["Dry gas production - volume (ksm3)"].fillna(0))
    boe = liquids_m3 * M3_TO_BBL + gas_ksm3 * KSM3_GAS_TO_BOE
    expected = boe.groupby(offshore["Reporting period year"]).sum() / 1e6
    assert list(production.index) == list(expected.index)
    assert production.values == pytest.approx(expected.values, abs=0.011)


def test_2024_production_matches_hand_calculation(offshore, production):
    y = offshore[offshore["Reporting period year"] == 2024]
    liquids = (y["Oil production - volume (m3)"].sum() + y["Gas condensate - volume (m3)"].sum()) * 6.28981
    gas = (y["Associated gas production - volume (ksm3)"].sum() + y["Dry gas production - volume (ksm3)"].sum()) * 5.8858
    assert production[2024] == pytest.approx((liquids + gas) / 1e6, rel=0.001)


# ---- Emissions ----------------------------------------------------------------

def test_annual_emissions_match_raw_files(raw_emissions, emissions):
    keep = (raw_emissions["Territorial Emissions Statistics category"].isin(UPSTREAM_CATEGORIES)
            & (raw_emissions["Included in UK territorial total"] == "Yes"))
    expected = raw_emissions[keep].groupby("Year")["Emissions (MtCO2e)"].sum()
    assert list(emissions.index) == list(expected.index)
    assert emissions.values == pytest.approx(expected.values, abs=0.001)


def test_only_upstream_categories_are_counted(query):
    # Looks at what the database really counts, so refineries or gas distribution slipping in would fail
    counted = query("SELECT DISTINCT category FROM emissions_source WHERE in_upstream_scope = 1")["category"]
    assert set(counted) == set(UPSTREAM_CATEGORIES)


def test_2024_emissions_match_hand_added_total(emissions):
    # 12.628 was added up by hand from the DESNZ category values for 2024
    assert emissions[2024] == pytest.approx(12.628, abs=0.01)


# ---- Emissions per barrel -----------------------------------------------------

def test_intensity_formula(intensity):
    # kg CO2e per boe = MtCO2e x 1000 / million boe
    expected = intensity["upstream_mtco2e"] * 1000 / intensity["production_mmboe"]
    assert intensity["kg_co2e_per_boe"].values == pytest.approx(expected.values, abs=0.011)


def test_intensity_covers_every_year_once(intensity):
    assert list(intensity["year"]) == list(range(1990, 2025))


def test_intensity_has_no_missing_values(intensity):
    # The first year has no year before it, so its year-on-year columns are blank by design
    yoy = ["intensity_yoy_pct", "production_yoy_pct", "emissions_yoy_pct"]
    assert intensity.drop(columns=yoy).notna().all().all()
    assert intensity[yoy].iloc[1:].notna().all().all()


def test_partial_year_is_left_out(query, intensity):
    partial = query("SELECT DISTINCT year FROM production_monthly WHERE is_complete_year = 0")["year"]
    assert 2026 in set(partial)
    assert set(partial).isdisjoint(intensity["year"])


def test_year_on_year_changes_match_pandas(intensity):
    expected = (intensity["kg_co2e_per_boe"].pct_change() * 100).iloc[1:]
    assert intensity["intensity_yoy_pct"].iloc[1:].values == pytest.approx(expected.values, abs=0.11)


# ---- Regions ------------------------------------------------------------------

def test_regional_shares_add_up_to_100(query):
    totals = query("SELECT year, SUM(share_of_year_pct) AS pct FROM region_production GROUP BY year")["pct"]
    assert totals.between(99.5, 100.5).all()


def test_regions_add_up_to_total_production(query):
    regions = query("SELECT SUM(production_mmboe) AS v FROM region_production")["v"][0]
    total = query("SELECT SUM(boe) / 1e6 AS v FROM production_monthly WHERE is_complete_year = 1")["v"][0]
    assert regions == pytest.approx(total, rel=0.001)


# ---- Sanity checks ------------------------------------------------------------

def test_field_flaring_tracks_government_flaring(query):
    f = query("SELECT flared_mm_sm3, desnz_flaring_mtco2e FROM flaring_venting_trend")
    assert np.corrcoef(f["flared_mm_sm3"], f["desnz_flaring_mtco2e"])[0, 1] > 0.95


def test_production_peaks_in_1999_or_2000(intensity):
    peak_year = intensity.loc[intensity["production_mmboe"].idxmax(), "year"]
    assert peak_year in (1999, 2000)


def test_peak_output_is_about_4_5_million_boe_a_day(intensity):
    peak = intensity.loc[intensity["production_mmboe"].idxmax()]
    days = 366 if pd.Timestamp(int(peak["year"]), 1, 1).is_leap_year else 365
    assert 4.0 < peak["production_mmboe"] / days < 5.0
