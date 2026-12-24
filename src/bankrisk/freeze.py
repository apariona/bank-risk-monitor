"""The method freeze. `freeze` records a hash of everything that defines the method.
The holdout refuses to run if the method on disk no longer matches that hash."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from .config import ROOT, SQL

FREEZE_FILE = ROOT / "docs" / "method_freeze.json"
METHOD_CODE = ["backtest.py", "challenger.py", "signals.py", "holdout.py"]


def method_hash(config: dict) -> str:
    h = hashlib.sha256(json.dumps(config["method"], sort_keys=True, default=str).encode())
    files = sorted(SQL.glob("*.sql")) + [ROOT / "src" / "bankrisk" / f for f in METHOD_CODE]
    for f in files:
        h.update(f.name.encode())
        h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def freeze(config: dict) -> dict:
    if FREEZE_FILE.exists():
        raise SystemExit("The method is already frozen. If you must fix a genuine bug, log it in "
                         "docs/DECISIONS.md, keep the old outputs, and delete docs/method_freeze.json by hand.")
    record = {"method_sha256": method_hash(config),
              "frozen_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    FREEZE_FILE.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    return record


def require_frozen(config: dict) -> dict:
    if not FREEZE_FILE.exists():
        raise RuntimeError("Holdout is locked: the method has not been frozen (docs/method_freeze.json).")
    record = json.loads(FREEZE_FILE.read_text(encoding="utf-8"))
    if record["method_sha256"] != method_hash(config):
        raise RuntimeError("Holdout is locked: the method differs from the frozen version.")
    return record
