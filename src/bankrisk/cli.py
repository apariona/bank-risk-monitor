from __future__ import annotations

import argparse

from .config import load_config


def main(argv=None) -> None:
    p = argparse.ArgumentParser(prog="run.py", description="Bank Risk Monitor")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("download", help="download raw data only")
    d.add_argument("--force", action="store_true", help="re-download quarters already cached")
    a = p.parse_args(argv)
    if a.cmd == "download":
        from .fdic import download
        download(load_config(), force=a.force)
