"""
Run the whole pipeline with one command: build the database, run the SQL, verify, make charts.
Stops at the first step that fails, so charts are never made from numbers that did not pass.

  python run_all.py --production data/raw/<production csv> --emissions data/raw/<emissions xlsx>
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> int:
    ap = argparse.ArgumentParser(description="Run steps 01 to 04 in order.")
    ap.add_argument("--production", required=True, type=Path, help="NSTA production CSV")
    ap.add_argument("--emissions", required=True, type=Path, help="DESNZ emissions XLSX")
    a = ap.parse_args()
    for path in (a.production, a.emissions):
        if not path.is_file():
            ap.error(f"file not found: {path}")

    # Full paths, because the steps run from the project folder wherever this is started from
    raw_files = ["--production", str(a.production.resolve()), "--emissions", str(a.emissions.resolve())]
    steps = [
        ("01_build_database.py", raw_files),
        ("02_run_sql.py", []),
        ("03_verify.py", raw_files),
        ("04_make_charts.py", []),
    ]
    for number, (script, args) in enumerate(steps, start=1):
        print(f"\n=== Step {number} of {len(steps)}: {script} ===", flush=True)
        result = subprocess.run([sys.executable, str(ROOT / "src" / script), *args], cwd=ROOT, check=False)
        if result.returncode != 0:
            print(f"\nStopped: {script} failed, so the later steps were not run.")
            return result.returncode
    print("\nAll steps finished. Results are in the outputs folder.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
