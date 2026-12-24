"""Holdout backtest: failures from 2020 onward, run with the frozen method."""
from __future__ import annotations

import duckdb
import pandas as pd

from . import backtest as bt
from . import challenger as ch
from .build import load_config_tables, source_info
from .config import DB_PATH, OUTPUTS, save
from .freeze import require_frozen
from .signals import read_failures, read_flags, set_signals

# The three 2023 case studies, with the dates given in the project brief. The run stops
# if the FDIC failures data disagrees.
CASES = {24735: ("Silicon Valley Bank", "2023-03-10"),
         57053: ("Signature Bank", "2023-03-12"),
         59017: ("First Republic Bank", "2023-05-01")}


def holdout_logistic(x: pd.DataFrame, metrics: list[str], h: int, alpha: float, start) -> pd.DataFrame:
    """2018-2019 as-of dates: refitted each year on outcomes known by then. 2020 onward: one
    model fitted on development outcomes only, never updated."""
    early = ch.walk_forward(x, metrics, h, alpha, start - pd.DateOffset(years=2), start - pd.DateOffset(days=1))
    model = ch.fit(ch.training_rows(x, h, start - pd.DateOffset(days=1)), metrics, alpha)
    late = x[x["as_of"] >= start]
    late = late[["cert", "report_date"]].assign(risk=ch.predict(model, late, metrics))
    return pd.concat([early, late]).assign(method=f"logistic_{h}q")


def case_studies(con, flags: pd.DataFrame, failures: pd.DataFrame, rates) -> pd.DataFrame:
    rows = []
    for cert, (name, expected) in CASES.items():
        actual = failures.loc[failures["cert"] == cert, "fail_date"]
        if len(actual) != 1 or str(actual.iloc[0].date()) != expected:
            raise RuntimeError(f"{name}: failure date in FDIC data does not match {expected}")
        fail = actual.iloc[0]
        f = flags[(flags["cert"] == cert) & (flags["as_of"] < fail)
                  & (bt.add_quarters(flags["as_of"], 8) >= fail)]
        for method, g in f.groupby("method"):
            part = g[["report_date", "as_of", "position", "n_banks"]].assign(
                cert=cert, bank=name, fail_date=fail, method=method,
                riskier_than_pct=100 * (g["n_banks"] - g["position"]) / (g["n_banks"] - 1))
            for r in rates:
                part[f"flagged_{round(r * 100)}pct"] = bt.is_flagged(g, r)
            rows.append(part)
    cases = pd.concat(rows)
    detail = con.execute(f"""SELECT cert, report_date, score, peer_percentile, capital, liquidity, rate, credit,
                                    earnings FROM scores WHERE cert IN ({','.join(map(str, CASES))})""").df()
    detail["report_date"] = pd.to_datetime(detail["report_date"])
    return cases.merge(detail, on=["cert", "report_date"], how="left").sort_values(["fail_date", "method", "report_date"])


def run_holdout(config: dict, db_path=DB_PATH, log=print) -> dict:
    freeze = require_frozen(config)
    m = config["method"]
    b = m["backtest"]
    start = pd.Timestamp(b["holdout_start"])
    metrics = list(m["metrics"])
    con = duckdb.connect(str(db_path))
    try:
        load_config_tables(con, config)
        sources = source_info()
        outcomes_through = pd.Timestamp(sources["failures"]["index_created"][:10])
        x = ch.feature_frame(con, metrics)
        signals = pd.concat([holdout_logistic(x, metrics, h, m["challenger"]["l2_alpha"], start)
                             for h in b["horizons_quarters"]])
        set_signals(con, signals)
        flags = read_flags(con, f"as_of >= DATE '{(start - pd.DateOffset(years=2)).date()}'")
        fails = read_failures(con, start.date(), outcomes_through.date())

        def relevant(rows):   # each logistic model is only meaningful at its own horizon
            return [r for r in rows if not r["method"].startswith("logistic")
                    or r["method"] == f"logistic_{r['horizon_quarters']}q"]

        results = relevant(bt.evaluate_all(flags, fails, m, start, outcomes_through))
        without = relevant(bt.evaluate_all(flags, fails[~fails["cert"].isin(CASES)], m, start, outcomes_through))
        keep = ("method", "horizon_quarters", "flag_rate", "failures", "caught", "caught_share", "caught_ci95")
        detail = []
        for method, f in flags.groupby("method"):
            for h in b["horizons_quarters"]:
                if method.startswith("logistic") and method != f"logistic_{h}q":
                    continue
                for r in b["flag_rates"]:
                    detail.append(bt.failure_table(f, fails, h, r).assign(
                        method=method, horizon_quarters=h, flag_rate=r))
        pd.concat(detail).round(3).to_csv(OUTPUTS / "holdout_failures.csv", index=False, lineterminator="\n")
        case_studies(con, flags, fails, b["flag_rates"]).round(3).to_csv(
            OUTPUTS / "case_studies.csv", index=False, lineterminator="\n")
        out = {"period": {"failures_from": str(start.date()), "failures_through": str(outcomes_through.date())},
               "sources": sources, "freeze": freeze, "results": results,
               "recall_without_2023_case_studies": [{k: r[k] for k in keep} for r in without]}
        save("backtest_holdout.json", out)
        log(f"Holdout backtest: {len(fails)} failures from {start.date()} to {outcomes_through.date()}")
        return out
    finally:
        con.close()
