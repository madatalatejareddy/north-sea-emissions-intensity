"""
Step 2 - Run the SQL files in order. Each file is one SELECT; its result is saved as a
table named after the file (01_annual_production.sql -> annual_production) and exported
as a CSV for Power BI.
"""
import re
import sqlite3
from pathlib import Path

import pandas as pd

DB = Path("data/processed/north_sea.db")
SQL_DIR = Path("sql")
OUT = Path("outputs/powerbi")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB) as con:
        for f in sorted(SQL_DIR.glob("*.sql")):
            name = re.sub(r"^\d+_", "", f.stem)
            con.execute(f"DROP TABLE IF EXISTS {name}")
            con.execute(f"CREATE TABLE {name} AS {f.read_text().strip().rstrip(';')}")
            df = pd.read_sql_query(f"SELECT * FROM {name}", con)
            df.to_csv(OUT / f"{name}.csv", index=False)
            print(f"{f.name:34s} -> {name}.csv  ({len(df):,} rows)")


if __name__ == "__main__":
    main()
