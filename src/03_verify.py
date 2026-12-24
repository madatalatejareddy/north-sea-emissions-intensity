"""
Step 3 - Independent checks. Runs the 16 tests in tests/, which recompute the key numbers
straight from the raw files with plain pandas (not the SQL) and fail if anything disagrees.

Same as running `pytest`, but it takes the file paths like the other steps do.
"""
import argparse
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--production", required=True, type=Path)
    ap.add_argument("--emissions", required=True, type=Path)
    a = ap.parse_args()
    # --no-header keeps local folder paths out of the saved log
    return pytest.main([str(ROOT / "tests"), "-v", "--no-header",
                        f"--production={a.production}", f"--emissions={a.emissions}"])


if __name__ == "__main__":
    sys.exit(main())
