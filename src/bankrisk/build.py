"""Build the DuckDB database: raw JSON -> staging -> ratios -> percentiles -> scores."""
from __future__ import annotations

import json
import os
from pathlib import Path

import duckdb

from .config import DB_PATH, OUTPUTS, RAW, ROOT, SQL, save

TEXT_FIELDS = {"REPDTE", "NAME", "CITY", "STALP", "BKCLASS", "FAILDATE", "RESTYPE", "RESTYPE1", "PSTALP"}
SQL_STEPS = ["01_staging.sql", "02_metrics.sql", "03_peer_groups.sql",
             "04_percentiles.sql", "05_scores.sql", "06_asof_labels.sql"]


def load_config_tables(con, config: dict) -> None:
    """Expose config.yaml to the SQL files as small tables, so the SQL has no templating."""
    m = config["method"]
    con.execute("CREATE OR REPLACE TABLE cfg_param (reporting_lag_days INT, min_peer_size INT, "
                "min_categories INT, score_from DATE)")
    con.execute("INSERT INTO cfg_param VALUES (?, ?, ?, ?)",
                [m["reporting_lag_days"], m["min_peer_size"], m["min_categories"],
                 config["data"]["score_from"]])
    con.execute("CREATE OR REPLACE TABLE cfg_peer_group (group_id INT, label VARCHAR, "
                "min_assets_k DOUBLE, max_assets_k DOUBLE)")
    con.executemany("INSERT INTO cfg_peer_group VALUES (?, ?, ?, ?)",
                    [[g["id"], g["label"], g["min"], g["max"]] for g in m["peer_groups"]])
    con.execute("CREATE OR REPLACE TABLE cfg_category (category VARCHAR, weight DOUBLE, min_metrics INT)")
    con.executemany("INSERT INTO cfg_category VALUES (?, ?, ?)",
                    [[k, c["weight"], c["min_metrics"]] for k, c in m["categories"].items()])
    con.execute("CREATE OR REPLACE TABLE cfg_metric (metric VARCHAR, category VARCHAR, riskier VARCHAR)")
    con.executemany("INSERT INTO cfg_metric VALUES (?, ?, ?)",
                    [[k, v["category"], v["riskier"]] for k, v in m["metrics"].items()])


def load_raw(con, name: str, folder: Path, fields: list[str]) -> None:
    """Read cached API pages with an explicit schema, so a changed type fails loudly."""
    columns = ", ".join(
        f'"{f}" {"VARCHAR" if f in TEXT_FIELDS or (name != "financials" and f == "ENDEFYMD") else "DOUBLE"}'
        for f in fields)
    pattern = (folder / "*.json.gz").as_posix()
    con.execute(f"""
        CREATE OR REPLACE TABLE raw_{name} AS
        SELECT unnest(rec.data) FROM (
            SELECT unnest(data) AS rec
            FROM read_json('{pattern}', maximum_object_size = 268435456,
                           columns = {{data: 'STRUCT(data STRUCT({columns}))[]'}}))""")


def run_sql(con, steps=SQL_STEPS) -> None:
    for step in steps:
        con.execute((SQL / step).read_text(encoding="utf-8"))


def check_integrity(con) -> None:
    """Fail the build rather than score bad joins."""
    checks = {
        "duplicate bank-quarters": "SELECT count(*) - count(DISTINCT (cert, report_date)) FROM bank_quarter",
        "duplicate failures": "SELECT count(*) - count(DISTINCT cert) FROM failures",
        "duplicate scores": "SELECT count(*) - count(DISTINCT (cert, report_date)) FROM scores",
        "metrics lost or multiplied in joins":
            "SELECT (SELECT count(*) FROM metrics) - (SELECT count(*) FROM bank_quarter)",
        "scores outside 0-100": "SELECT count(*) FROM scores WHERE score NOT BETWEEN 0 AND 100",
        "panel rows after the bank failed": "SELECT count(*) FROM panel WHERE fail_date <= as_of",
    }
    for label, q in checks.items():
        n = con.execute(q).fetchone()[0]
        if n:
            raise RuntimeError(f"Integrity check failed: {label} ({n})")


def source_info() -> dict:
    """Which FDIC index versions the cached data came from."""
    out = {}
    for name in ("financials", "failures", "institutions"):
        marks = [json.loads(p.read_text()) for p in sorted((RAW / name).glob("*.complete.json"))]
        out[name] = {
            "records": sum(m["records"] for m in marks),
            "index_created": max((m["index"].get("createTimestamp", "") for m in marks), default=""),
            "downloaded_at": max((m["downloaded_at"] for m in marks), default=""),
        }
    return out


def data_quality(con) -> dict:
    q = lambda s: con.execute(s).fetchone()  # noqa: E731
    first, last, rows, banks = q("SELECT min(report_date), max(report_date), count(*), "
                                 "count(DISTINCT cert) FROM metrics "
                                 "WHERE report_date >= (SELECT score_from FROM cfg_param)")
    metrics = [r[0] for r in con.execute("SELECT metric FROM cfg_metric").fetchall()]
    missing = {}
    for m in metrics:
        a, b, c = q(f"""SELECT avg(({m} IS NULL)::INT) * 100,
                               avg(({m} IS NULL)::INT) FILTER (report_date < DATE '2012-03-31') * 100,
                               avg(({m} IS NULL)::INT) FILTER (report_date >= DATE '2012-03-31') * 100
                        FROM metrics WHERE report_date >= (SELECT score_from FROM cfg_param)""")
        missing[m] = {"all": round(a, 2), "before_2012": None if b is None else round(b, 2),
                      "since_2012": None if c is None else round(c, 2)}
    return {
        "first_quarter": str(first), "last_quarter": str(last),
        "bank_quarters": rows, "banks": banks,
        "scored_bank_quarters": q("SELECT count(*) FROM scores")[0],
        "invalid_uninsured_share_set_missing": q(
            "SELECT count(*) FROM bank_quarter WHERE DEPDOM > 0 "
            "AND DEPUNINS NOT BETWEEN 0 AND 1.05 * DEPDOM")[0],
        "missing_percent": missing,
        "sources": source_info(),
    }


def verify(con) -> tuple[int, int]:
    """Compare our figures with ones the FDIC and its Inspector General published in reports
    (docs/published_figures.csv). A match means equal at the precision the report prints."""
    OUTPUTS.mkdir(exist_ok=True)
    src = (ROOT / "docs" / "published_figures.csv").as_posix()
    df = con.execute(f"""
        WITH ours AS (
            SELECT m.cert, m.report_date, u.* FROM metrics m JOIN bank_quarter b USING (cert, report_date),
            LATERAL (VALUES ('assets_m', ASSET / 1e3), ('deposits_m', DEP / 1e3), ('uninsured_m', DEPUNINS / 1e3),
                ('uninsured_pct', uninsured_share), ('leverage_pct', leverage_ratio),
                ('htm_fair_value_m', SCHF / 1e3), ('afs_fair_value_m', SCAF / 1e3),
                ('htm_loss_m', (SCHA - SCHF) / 1e3), ('afs_loss_m', (SCAA - SCAF) / 1e3),
                ('securities_loss_m', (SCHA - SCHF + SCAA - SCAF) / 1e3)) u(item, ours)
            UNION ALL      -- certificate 0 stands for every bank in the universe added together
            SELECT 0, report_date, u.* FROM (
                SELECT report_date, sum(SCHA - SCHF) / 1e3 AS h, sum(SCAA - SCAF) / 1e3 AS a FROM bank_quarter GROUP BY 1),
            LATERAL (VALUES ('htm_loss_m', h), ('afs_loss_m', a), ('securities_loss_m', h + a)) u(item, ours))
        SELECT p.cert, p.bank, p.report_date, p.item, p.published, round(o.ours, 4) AS ours, p.decimals,
               round(100 * (o.ours / p.published - 1), 2) AS difference_pct,
               abs(o.ours - p.published) <= 0.5 * power(10, -p.decimals) + 1e-9 AS matches, p.source
        FROM read_csv('{src}') p LEFT JOIN ours o USING (cert, report_date, item)
        ORDER BY p.bank, p.report_date, p.item""").df()
    df.to_csv(OUTPUTS / "verification.csv", index=False, lineterminator="\n")
    return int(df["matches"].sum()), len(df)


def compact(db_path: Path = DB_PATH) -> None:
    """Rewrite the database without the free space left by replaced tables."""
    tmp = db_path.with_suffix(".compact")
    tmp.unlink(missing_ok=True)
    con = duckdb.connect()
    con.execute(f"ATTACH '{db_path.as_posix()}' AS old (READ_ONLY)")
    con.execute(f"ATTACH '{tmp.as_posix()}' AS new")
    con.execute("COPY FROM DATABASE old TO new")
    con.close()
    os.replace(tmp, db_path)


def build(config: dict, db_path: Path = DB_PATH, log=print) -> dict:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    try:
        load_config_tables(con, config)
        d = config["data"]
        load_raw(con, "financials", RAW / "financials", d["financial_fields"])
        load_raw(con, "failures", RAW / "failures", d["failure_fields"])
        load_raw(con, "institutions", RAW / "institutions", d["institution_fields"])
        run_sql(con)
        check_integrity(con)
        for name in ("financials", "failures", "institutions"):
            con.execute(f"DROP TABLE raw_{name}")      # still in data/raw
        dq = data_quality(con)
        save("data_quality.json", dq)
        n_ok, n_all = verify(con)
        log(f"Published FDIC figures matched: {n_ok} of {n_all} (outputs/verification.csv)")
        log(f"Built {dq['bank_quarters']:,} bank-quarters for {dq['banks']:,} banks, "
            f"{dq['first_quarter']} to {dq['last_quarter']}")
    finally:
        con.close()
    compact(db_path)
    return dq
