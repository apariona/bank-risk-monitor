"""Exploratory analysis: why does one ratio do so well, and when does the score help?

Everything here was written AFTER the holdout had been opened. It explains the results; it
was not used to change the method, and nothing in the frozen files depends on it.
"""
from __future__ import annotations

from math import comb

import duckdb
import pandas as pd

from . import backtest as bt
from .build import load_config_tables, run_sql
from .config import DB_PATH, save
from .development import recall_gain
from .signals import read_failures, read_flags, set_signals

SHARED = ("metrics", "peers", "metric_percentiles", "category_scores", "scores", "failures", "panel")


def workspace(config: dict, db_path=DB_PATH):
    """An in-memory database that reads the real one through views, so experiments cannot alter it."""
    con = duckdb.connect()
    con.execute(f"ATTACH '{db_path.as_posix()}' AS src (READ_ONLY)")
    for t in SHARED:
        con.execute(f"CREATE VIEW {t} AS SELECT * FROM src.{t}")
    load_config_tables(con, config)
    return con


def own_table(con, name: str) -> None:
    con.execute(f"DROP VIEW IF EXISTS {name}")


def sign_test(a_only: int, b_only: int) -> float:
    """Exact two-sided McNemar test on the failures that only one of two methods caught."""
    n, k = a_only + b_only, min(a_only, b_only)
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def by_lead_time(score: pd.DataFrame, ratio: pd.DataFrame, fails: pd.DataFrame, rate: float,
                 quarters: int = 8) -> list[dict]:
    """Failed banks flagged by each method, by how long before the failure the ranking was made.
    Quarter 1 is the ranking in the last three months. Unscored banks count as not flagged."""
    out = []
    for q in range(1, quarters + 1):
        hits = []
        for flags in (score, ratio):
            f = flags[flags["cert"].isin(fails["cert"])]
            f = f[(bt.add_quarters(f["as_of"], q) >= f["fail_date"]) & (bt.add_quarters(f["as_of"], q - 1) < f["fail_date"])]
            hits.append(set(f.loc[bt.is_flagged(f, rate), "cert"]))
        s, e = hits
        out.append({"quarters_before": q, "failures": len(fails), "score": len(s), "equity_assets": len(e),
                    "score_only": len(s - e), "equity_assets_only": len(e - s),
                    "p_value": sign_test(len(s - e), len(e - s))})
    return out


def recall(flags, fails, h, r, start, through) -> dict:
    x = bt.evaluate(flags, fails, h, r, start, through)
    return {k: x[k] for k in ("horizon_quarters", "flag_rate", "failures", "caught", "caught_share",
                              "bank_quarter_recall", "precision")}


def single_ratios(con, metrics: dict, windows: dict) -> list[dict]:
    """Rank banks on each ratio's peer percentile alone, using the same banks and flag counts as the score."""
    con.execute("""CREATE OR REPLACE TABLE signals AS
        SELECT p.cert, p.report_date, 'r_' || q.metric AS method, q.percentile AS risk
        FROM panel p JOIN metric_percentiles q USING (cert, report_date)""")
    # A bank with the ratio missing gets no flag from it but still counts among the banks ranked.
    con.execute("""INSERT INTO signals
        SELECT p.cert, p.report_date, 'r_' || c.metric, -1 FROM panel p CROSS JOIN cfg_metric c
        ANTI JOIN metric_percentiles q ON q.cert = p.cert AND q.report_date = p.report_date AND q.metric = c.metric""")
    run_sql(con, ["07_flags.sql"])
    rows = []
    for m in metrics:
        f = read_flags(con, f"method = 'r_{m}'")
        for name, (fails, start, through) in windows.items():
            rows.append({"metric": m, "period": name, **recall(f, fails, 4, 0.05, start, through)})
    return rows


def leave_one_out(con, config: dict, fails, dev_end) -> list[dict]:
    """Development period only: rebuild the total score without each category in turn (None = the full score)."""
    rows = []
    for t in ("scores", "panel"):
        own_table(con, t)
    for drop in (None, *config["method"]["categories"]):
        load = {k: v["weight"] for k, v in config["method"]["categories"].items() if k != drop}
        con.execute("DELETE FROM cfg_category")
        con.executemany("INSERT INTO cfg_category VALUES (?, ?, 1)", [[k, w] for k, w in load.items()])
        con.execute("""CREATE OR REPLACE TABLE scores AS
            SELECT s.cert, s.report_date, round(sum(c.weight * s.category_score) / sum(c.weight), 6) AS score,
                   any_value(p.peer_group) AS peer_group
            FROM category_scores s JOIN cfg_category c USING (category) JOIN peers p USING (cert, report_date)
            JOIN (SELECT cert, report_date FROM src.scores) k USING (cert, report_date)
            GROUP BY s.cert, s.report_date""")
        run_sql(con, ["06_asof_labels.sql"])
        set_signals(con)
        f = read_flags(con, f"method = 'score' AND as_of <= DATE '{dev_end.date()}'")
        rows.append({"dropped": drop, **recall(f, fails, 4, 0.05, "2005-01-01", dev_end - pd.DateOffset(months=12))})
    return rows


def lag_check(config: dict, fails, dev_end, days=(30, 45, 60, 90), db_path=DB_PATH) -> list[dict]:
    """Development period only: does the assumed publication delay drive the result?"""
    rows = []
    con = workspace(config, db_path)
    own_table(con, "panel")
    for d in days:
        con.execute("UPDATE cfg_param SET reporting_lag_days = ?", [d])
        run_sql(con, ["06_asof_labels.sql"])
        set_signals(con)
        for m in ("score", "equity_assets"):
            f = read_flags(con, f"method = '{m}' AND as_of <= DATE '{dev_end.date()}'")
            rows.append({"lag_days": d, "method": m,
                         **recall(f, fails, 4, 0.05, "2005-01-01", dev_end - pd.DateOffset(months=12))})
    con.close()
    return rows


def run_exploration(config: dict, db_path=DB_PATH, log=print) -> dict:
    b = config["method"]["backtest"]
    dev_end, start = pd.Timestamp(b["development_end"]), pd.Timestamp(b["holdout_start"])
    con = workspace(config, db_path)
    dev_f = read_failures(con, "2005-01-01", dev_end.date())
    hold_f = read_failures(con, start.date(), "2100-01-01")
    data_end = pd.Timestamp(hold_f["fail_date"].max())
    set_signals(con)
    flags = {m: read_flags(con, f"method = '{m}'") for m in ("score", "equity_assets")}

    rates = [.01, .02, .03, .05, .075, .10, .15, .20, .25]
    curve, lead = [], []
    for period, fails in (("development", dev_f), ("holdout", hold_f)):
        lead += [{"period": period, **x} for x in by_lead_time(flags["score"], flags["equity_assets"], fails, 0.05)]
        for m, f in flags.items():
            for r in rates:
                t = bt.failure_table(f, fails, 4, r)
                curve.append({"period": period, "method": m, "flag_rate": r, "failures": len(t),
                              "caught": int(t["caught"].sum()), "share": float(t["caught"].mean())})
    both = pd.concat(flags.values())
    c = config["method"]["challenger"]
    gap = [recall_gain(both, "score", "equity_assets", h, 0.05, "2005-01-01", dev_end - pd.DateOffset(months=3 * h),
                       c["bootstrap_draws"], c["seed"], 0.95) for h in b["horizons_quarters"]]

    # Which kind of capital position did failed banks have on their last public report?
    last = con.execute("""SELECT f.cert, f.fail_date, m.equity_assets, s.rate, s.capital, s.credit, s.liquidity, s.earnings
        FROM (SELECT cert, fail_date, max(report_date) AS report_date FROM panel WHERE fail_date IS NOT NULL GROUP BY ALL) f
        JOIN metrics m USING (cert, report_date) JOIN scores s USING (cert, report_date)""").df()
    last["fail_date"] = pd.to_datetime(last["fail_date"])
    profile = {}
    for name, x in (("development", last[last["fail_date"] <= dev_end]), ("holdout", last[last["fail_date"] >= start])):
        profile[name] = {"failures": len(x), "median_equity_assets": float(x["equity_assets"].median()),
                         "share_under_2pct_equity": float((x["equity_assets"] < 2).mean()),
                         "median_category_scores": {k: float(x[k].median()) for k in config["method"]["categories"]}}

    windows = {"development": (dev_f, "2005-01-01", dev_end - pd.DateOffset(months=12)),
               "holdout": (hold_f, start, data_end - pd.DateOffset(months=12))}
    out = {"note": "Exploratory. Written after the holdout was opened; not used to change the method.",
           "by_lead_time": lead, "by_flag_rate": curve, "score_minus_baseline_development": gap,
           "failed_bank_profile": profile, "single_ratios": single_ratios(con, config["method"]["metrics"], windows),
           "leave_one_category_out": leave_one_out(con, config, dev_f, dev_end)}
    con.close()
    out["publication_lag"] = lag_check(config, dev_f, dev_end, db_path=db_path)
    save("exploration.json", out)
    log("Exploratory analysis written to outputs/exploration.json")
    return out
