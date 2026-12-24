"""Development backtest, holdout backtest and case studies. Writes outputs/*.json and *.csv."""
from __future__ import annotations

import json

import duckdb
import numpy as np
import pandas as pd

from . import backtest as bt
from . import challenger as ch
from .build import load_config_tables, run_sql, source_info
from .config import DB_PATH, OUTPUTS

CASES = {24735: "Silicon Valley Bank", 57053: "Signature Bank", 59017: "First Republic Bank"}
EXPECTED_FAIL_DATES = {24735: "2023-03-10", 57053: "2023-03-12", 59017: "2023-05-01"}


def save(name: str, obj) -> None:
    OUTPUTS.mkdir(exist_ok=True)
    (OUTPUTS / name).write_text(json.dumps(obj, indent=2, default=str) + "\n", encoding="utf-8")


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


def recall_gain(flags: pd.DataFrame, a: str, b: str, horizon: int, rate: float,
                asof_from, asof_through, draws: int, seed: int, level: float) -> dict:
    """Bank-quarter recall of method a minus method b, with a bootstrap over failed banks."""
    f = flags[(flags["as_of"] >= pd.Timestamp(asof_from)) & (flags["as_of"] <= pd.Timestamp(asof_through))]
    f = f[f["fail_date"].notna() & (bt.add_quarters(f["as_of"], horizon) >= f["fail_date"])]
    f = f.assign(hit=bt.is_flagged(f, rate).astype(int))
    per_bank = f.pivot_table(index="cert", columns="method", values="hit", aggfunc="sum", fill_value=0)
    n = f[f["method"] == a].groupby("cert").size().reindex(per_bank.index).fillna(0).to_numpy()
    d = (per_bank[a] - per_bank[b]).to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(draws, len(d)))
    boot = d[idx].sum(axis=1) / n[idx].sum(axis=1)
    tail = (1 - level) / 2
    return {"horizon_quarters": horizon, "flag_rate": rate, "failed_banks": len(d),
            f"recall_{a}": per_bank[a].sum() / n.sum(), f"recall_{b}": per_bank[b].sum() / n.sum(),
            "gain": d.sum() / n.sum(), "ci": [float(np.quantile(boot, tail)), float(np.quantile(boot, 1 - tail))]}


def choose_growth(config: dict, con) -> dict:
    """D-011: compare the two growth definitions on development data. Leaves tables as configured."""
    m = config["method"]
    dev_end = pd.Timestamp(m["backtest"]["development_end"])
    results = {}
    configured = {k: m["metrics"][k]["riskier"] for k in ("asset_growth", "deposit_growth")}
    for option in ("high", "two_sided"):
        con.execute("UPDATE cfg_metric SET riskier = ? WHERE metric IN ('asset_growth','deposit_growth')", [option])
        run_sql(con, ["04_percentiles.sql", "05_scores.sql", "06_asof_labels.sql"])
        set_signals(con)
        f = hide_after(read_flags(con, f"method = 'score' AND as_of <= DATE '{dev_end.date()}'"), dev_end)
        fails = read_failures(con, "2005-01-01", dev_end.date())
        recalls = [bt.evaluate(f, fails, h, 0.05, "2005-01-01", dev_end - pd.DateOffset(months=3 * h))["bank_quarter_recall"]
                   for h in m["backtest"]["horizons_quarters"]]
        results[option] = {"bank_quarter_recall_at_5pct": recalls, "average": float(np.mean(recalls))}
    for k, v in configured.items():
        con.execute("UPDATE cfg_metric SET riskier = ? WHERE metric = ?", [v, k])
    run_sql(con, ["04_percentiles.sql", "05_scores.sql", "06_asof_labels.sql"])
    return {"options": results, "chosen": max(results, key=lambda k: results[k]["average"]),
            "configured": configured["asset_growth"]}


def run_development(config: dict, db_path=DB_PATH, log=print) -> dict:
    m = config["method"]
    b, c = m["backtest"], m["challenger"]
    dev_end = pd.Timestamp(b["development_end"])
    metrics = list(m["metrics"])
    con = duckdb.connect(str(db_path))
    try:
        load_config_tables(con, config)
        growth = choose_growth(config, con)
        x = hide_after(ch.feature_frame(con, metrics), dev_end)
        x = x[x["as_of"] <= dev_end]
        signals = [
            ch.walk_forward(x, metrics, h, c["l2_C"], c["first_validation_asof"],
                            dev_end - pd.DateOffset(months=3 * h)).assign(method=f"logistic_{h}q")
            for h in b["horizons_quarters"]]
        set_signals(con, pd.concat(signals))
        flags = hide_after(read_flags(con, f"as_of <= DATE '{dev_end.date()}'"), dev_end)
        fails = read_failures(con, "2005-01-01", dev_end.date())
        main = flags[flags["method"].isin(["score", "equity_assets"])]
        full = bt.evaluate_all(main, fails, m, "2005-01-01", dev_end)

        # Same as-of dates for every method, so the comparison with the challenger is fair.
        first_val = pd.Timestamp(c["first_validation_asof"])
        validation, gains = [], []
        for h in b["horizons_quarters"]:
            through = dev_end - pd.DateOffset(months=3 * h)
            v = flags[(flags["as_of"] >= first_val) & (flags["as_of"] <= through)]
            seen = v[v["fail_date"].notna() & (bt.add_quarters(v["as_of"], h) >= v["fail_date"])]
            vf = fails[fails["cert"].isin(seen["cert"])]
            for method in ("score", "equity_assets", f"logistic_{h}q"):
                for r in b["flag_rates"]:
                    validation.append({"method": method, **bt.evaluate(
                        v[v["method"] == method], vf, h, r, first_val, through)})
            gains.append(recall_gain(v, f"logistic_{h}q", "score", h, 0.05, first_val, through,
                                     c["bootstrap_draws"], c["seed"], c["adopt_ci_level"]))
        adopted = all(g["gain"] >= c["adopt_min_recall_gain"] and g["ci"][0] > 0 for g in gains)
        out = {"period": {"failures_from": "2005-01-01", "failures_through": str(dev_end.date())},
               "sources": source_info(), "growth_choice": growth, "results": full,
               "challenger": {"validation": validation, "gain_over_score": gains, "adopted": adopted}}
        save("backtest_development.json", out)
        log(f"Development backtest: {len(fails)} failures. Challenger adopted: {adopted}")
        return out
    finally:
        con.close()
