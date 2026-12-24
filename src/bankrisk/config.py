"""Load config.yaml and define project paths."""
from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
WORK = ROOT / "data" / "work"
APP_DATA = ROOT / "data" / "app"
OUTPUTS = ROOT / "outputs"
SQL = ROOT / "sql"
DB_PATH = WORK / "bankrisk.duckdb"


def load_config(path: Path | None = None) -> dict:
    with open(path or ROOT / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def save(name: str, obj) -> None:
    OUTPUTS.mkdir(exist_ok=True)
    (OUTPUTS / name).write_text(json.dumps(obj, indent=2, default=str) + "\n", encoding="utf-8", newline="\n")
