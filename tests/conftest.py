"""
Shared setup for the tests: finds the raw files and the database, and loads each one once.

The raw files are not stored in the repo (see data/raw/README.md). If they are missing,
the tests are SKIPPED, not passed, so a machine without the data never shows a false pass.
"""
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "processed" / "north_sea.db"


def pytest_addoption(parser):
    parser.addoption("--production", type=Path, help="NSTA production CSV (default: look in data/raw)")
    parser.addoption("--emissions", type=Path, help="DESNZ emissions XLSX (default: look in data/raw)")


def find_raw_file(given, pattern):
    if given is not None:
        if not given.exists():
            pytest.fail(f"file not found: {given}")   # a path typed by hand must be right
        return given
    matches = sorted(RAW.glob(pattern))
    if not matches:
        pytest.skip(f"no {pattern} in data/raw, see data/raw/README.md")
    return matches[-1]


@pytest.fixture(scope="session")
def raw_production(request):
    path = find_raw_file(request.config.getoption("--production"), "UKCS*PPRS*.csv")
    return pd.read_csv(path, encoding="utf-8-sig", low_memory=False)


@pytest.fixture(scope="session")
def raw_emissions(request):
    path = find_raw_file(request.config.getoption("--emissions"), "final-greenhouse-gas-emissions-*.xlsx")
    return pd.read_excel(path, sheet_name="UK_by_source")


@pytest.fixture(scope="session")
def query():
    """Run a SQL query on the project database and return a DataFrame."""
    if not DB.exists():
        pytest.skip("database not built, run src/01_build_database.py and src/02_run_sql.py first")
    con = sqlite3.connect(DB)
    yield lambda sql: pd.read_sql_query(sql, con)
    con.close()
