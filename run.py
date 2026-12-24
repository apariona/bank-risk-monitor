"""One entry point for everything.

    python run.py refresh     download new FDIC data and rebuild the app's data file
    python run.py backtest    rerun the development and holdout backtests
    python run.py app         open the app

Less common: build (no download), freeze, report. See README.md.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from bankrisk.cli import main  # noqa: E402

if __name__ == "__main__":
    main()
