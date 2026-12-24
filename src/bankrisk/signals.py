"""Risk signals (one row per method, bank and quarter) and reading ranked flags back out of SQL."""
from __future__ import annotations

import pandas as pd

from .build import run_sql


def set_signals(con, extra: pd.DataFrame | None = None) -> None:
    """Main score and baseline, plus any model signals with columns cert, report_date, method, risk."""
    con.execute("""CREATE OR REPLACE TABLE signals AS
        SELECT cert, report_date, 'score' AS method, score AS risk FROM panel
        UNION ALL
        SELECT cert, report_date, 'equity_assets', -equity_assets FROM panel""")
    if extra is not None and len(extra):
        con.register("extra_signals", extra)
        con.execute("INSERT INTO signals SELECT cert, CAST(report_date AS DATE), method, risk FROM extra_signals")
        con.unregister("extra_signals")
    run_sql(con, ["07_flags.sql"])


def read_flags(con, where: str = "TRUE") -> pd.DataFrame:
    f = con.execute(f"SELECT * FROM flags WHERE {where} ORDER BY method, report_date, position").df()
    for c in ("report_date", "as_of", "fail_date"):
        f[c] = pd.to_datetime(f[c])
    return f


def read_failures(con, start, end) -> pd.DataFrame:
    f = con.execute("SELECT cert, name, fail_date, assets_at_failure_k FROM failures "
                    "WHERE fail_date BETWEEN ? AND ? ORDER BY fail_date", [str(start), str(end)]).df()
    f["fail_date"] = pd.to_datetime(f["fail_date"])
    return f


def hide_after(df: pd.DataFrame, cutoff) -> pd.DataFrame:
    """Blank out failures after the cutoff, so development code cannot see holdout outcomes."""
    out = df.copy()
    out.loc[out["fail_date"] > pd.Timestamp(cutoff), "fail_date"] = pd.NaT
    return out
