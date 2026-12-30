from __future__ import annotations

import argparse
import subprocess
import sys

from .config import DB_PATH, ROOT, load_config


def main(argv=None) -> None:
    p = argparse.ArgumentParser(prog="run.py", description="Bank Risk Monitor")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("refresh", help="download new FDIC data and rebuild everything the app reads")
    r.add_argument("--force", action="store_true", help="re-download quarters already cached")
    sub.add_parser("build", help="rebuild from data already downloaded")
    b = sub.add_parser("backtest", help="run the development and holdout backtests")
    b.add_argument("--development-only", action="store_true")
    sub.add_parser("freeze", help="record the method hash that unlocks the holdout (one time)")
    sub.add_parser("report", help="rewrite the numbers in the docs from outputs/")
    sub.add_parser("app", help="open the app")
    a = p.parse_args(argv)
    config = load_config()

    if a.cmd == "refresh":
        from .fdic import download
        download(config, force=a.force)
    if a.cmd in ("refresh", "build"):
        from .build import build
        build(config)
        from .appdata import export
        export()
    if a.cmd == "backtest":
        if not DB_PATH.exists():
            raise SystemExit("No database yet. Run `python run.py refresh` first (a few minutes).")
        from .development import run_development
        run_development(config)
        if not a.development_only:
            from .holdout import run_holdout
            run_holdout(config)
            from .explore import run_exploration
            run_exploration(config)
            from .site import build_game
            build_game()
            from .report import render
            render()
        from .build import compact
        compact()
    if a.cmd == "freeze":
        from .freeze import freeze
        print(freeze(config))
    if a.cmd == "report":
        from .report import render
        render()
    if a.cmd == "app":
        # localhost only: the app should not be reachable from other devices on the network.
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(ROOT / "app" / "app.py"),
                        "--server.address", "localhost"], check=False)
