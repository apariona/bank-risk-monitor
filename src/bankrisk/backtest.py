"""Backtest arithmetic. Everything here works on the `flags` table built in SQL:
one row per method, bank and as-of date, with its position in the risk ranking.

Definitions used throughout (also in docs/METHODOLOGY.md):
  window     as_of < fail_date <= as_of + h quarters
  caught     the bank was flagged on at least one as-of date in the h quarters before
             it failed. Failed banks that had no score count as missed.
  precision  share of flagged bank-quarters followed by a failure within h quarters
  warning    time from the first flag inside the window to the failure (at most h quarters)
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd


def add_quarters(dates, quarters: int):
    return pd.to_datetime(dates) + pd.DateOffset(months=3 * quarters)


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float] | None:
    """95% interval for a proportion; behaves sensibly for the small holdout sample."""
    if n == 0:
        return None
    p, d = k / n, 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def is_flagged(flags: pd.DataFrame, rate: float) -> pd.Series:
    # The small epsilon stops 0.05 * 100 = 5.000000000000001 from flagging a sixth bank.
    return flags["position"] <= np.ceil(rate * flags["n_banks"] - 1e-9)


def failure_table(flags: pd.DataFrame, failures: pd.DataFrame, horizon: int, rate: float) -> pd.DataFrame:
    """One row per failure: scored in the window? flagged? how early?"""
    f = flags.assign(flagged=is_flagged(flags, rate))
    f = f[f["fail_date"].notna()]
    in_window = (f["as_of"] < f["fail_date"]) & (add_quarters(f["as_of"], horizon) >= f["fail_date"])
    f = f[in_window]
    grouped = f.groupby("cert")
    out = failures.set_index("cert")[["name", "fail_date", "assets_at_failure_k"]].copy()
    out["quarters_scored"] = grouped.size().reindex(out.index).fillna(0).astype(int)
    out["quarters_flagged"] = grouped["flagged"].sum().reindex(out.index).fillna(0).astype(int)
    first_flag = f[f["flagged"]].groupby("cert")["as_of"].min().reindex(out.index)
    out["caught"] = out["quarters_flagged"] > 0
    out["warning_months"] = (out["fail_date"] - first_flag).dt.days / 30.4375
    last = f.sort_values("as_of").groupby("cert").tail(1).set_index("cert")
    out["flagged_at_last_report"] = last["flagged"].reindex(out.index).fillna(False).astype(bool)
    return out.reset_index()


def evaluate(flags: pd.DataFrame, failures: pd.DataFrame, horizon: int, rate: float,
             asof_from, asof_through) -> dict:
    """Score one method at one horizon and one flag rate.

    failures: the failures being evaluated (already restricted to the period).
    asof_from / asof_through: as-of dates used for precision and false alarms. The caller
    makes sure every window ends inside the period, so no outcome is still unknown.
    """
    ft = failure_table(flags, failures, horizon, rate)
    n, caught = len(ft), int(ft["caught"].sum())
    p = flags[(flags["as_of"] >= pd.Timestamp(asof_from)) & (flags["as_of"] <= pd.Timestamp(asof_through))]
    failed = p["fail_date"].notna() & (add_quarters(p["as_of"], horizon) >= p["fail_date"])
    flagged = is_flagged(p, rate)
    tp, n_flagged, n_failed = int((flagged & failed).sum()), int(flagged.sum()), int(failed.sum())
    flagged_banks = p.loc[flagged, "cert"].unique()
    failed_banks = set(p.loc[failed, "cert"])
    warn = ft.loc[ft["caught"], "warning_months"]
    ci = wilson(caught, n)
    div = lambda a, b: a / b if b else None  # noqa: E731
    return {
        "horizon_quarters": horizon, "flag_rate": rate,
        "failures": n, "failures_scored": int((ft["quarters_scored"] > 0).sum()),
        "caught": caught, "caught_share": div(caught, n),
        "caught_ci95": list(ci) if ci else None,
        "caught_at_last_report": int(ft["flagged_at_last_report"].sum()),
        "median_warning_months": float(warn.median()) if len(warn) else None,
        "asof_dates": int(p["as_of"].nunique()),
        "bank_quarters": len(p), "failing_bank_quarters": n_failed,
        "flagged_bank_quarters": n_flagged, "true_alarms": tp, "false_alarms": n_flagged - tp,
        "precision": div(tp, n_flagged), "base_rate": div(n_failed, len(p)),
        "bank_quarter_recall": div(tp, n_failed),
        "banks_flagged": len(flagged_banks),
        "banks_flagged_that_failed": len(failed_banks.intersection(flagged_banks)),
    }


def evaluate_all(flags: pd.DataFrame, failures: pd.DataFrame, method_cfg: dict,
                 asof_from, outcomes_through) -> list[dict]:
    rows = []
    for m, f in flags.groupby("method", sort=True):
        for h in method_cfg["backtest"]["horizons_quarters"]:
            through = pd.Timestamp(outcomes_through) - pd.DateOffset(months=3 * h)
            for r in method_cfg["backtest"]["flag_rates"]:
                rows.append({"method": m, **evaluate(f, failures, h, r, asof_from, through)})
    return rows
