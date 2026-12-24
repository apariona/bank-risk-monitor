"""Small synthetic banks for tests. Nothing here is real data."""
import datetime as dt

import duckdb
import pandas as pd

from bankrisk.build import load_config_tables, run_sql
from bankrisk.config import load_config

DEFAULT = dict(NAME="TEST BANK", CITY="X", STALP="FL", BKCLASS="NM", INSFDIC=1, CALLFORM=41,
               ENDEFYMD=99991231, ASSET=50_000, DEP=40_000, DEPDOM=40_000, EQ=5_000, RBCT1=4_500,
               AVASSETJ=50_000, RBC1AAJ=9.0, DEPUNINS=8_000, CHBAL=5_000, SC=10_000, LNLSNET=30_000,
               LNLSGR=30_500, SCHA=4_000, SCHF=4_000, SCAA=6_000, SCAF=6_000, NCLNLS=305, NCLNLSR=1.0,
               NTLNLSQ=10, LNRECONS=1_000, LNREMULT=2_000, LNRENRES=7_000, LNATRES=500, NETINCQ=125, ROA=1.0)


def quarter(i: int) -> str:
    """Quarter-end i quarters after 2006-03-31, as YYYYMMDD."""
    y, q = divmod(i, 4)
    return f"{2006 + y}{['0331', '0630', '0930', '1231'][q]}"


def row(cert, q, **over):
    return {"CERT": cert, "REPDTE": quarter(q), **DEFAULT, **over}


def make_db(rows, failures=(), config=None, steps=None):
    config = config or load_config()
    con = duckdb.connect()
    load_config_tables(con, config)
    fin = pd.DataFrame(rows)
    text = {"REPDTE", "NAME", "CITY", "STALP", "BKCLASS"}
    con.register("df", fin)
    cols = ", ".join(f'CAST("{c}" AS {"VARCHAR" if c in text else "DOUBLE"}) AS "{c}"' for c in fin.columns)
    con.execute(f"CREATE TABLE raw_financials AS SELECT {cols} FROM df")
    con.execute("CREATE TABLE raw_failures (CERT DOUBLE, NAME VARCHAR, FAILDATE VARCHAR, RESTYPE VARCHAR, "
                "RESTYPE1 VARCHAR, CITY VARCHAR, PSTALP VARCHAR, QBFASSET DOUBLE, QBFDEP DOUBLE, COST DOUBLE)")
    for cert, date, kind in failures:
        con.execute("INSERT INTO raw_failures VALUES (?, 'F', ?, ?, 'PA', 'X', 'FL', 1, 1, 0)", [cert, date, kind])
    con.execute("CREATE TABLE raw_institutions (CERT DOUBLE, NAME VARCHAR, CITY VARCHAR, STALP VARCHAR, "
                "ACTIVE DOUBLE, ENDEFYMD VARCHAR)")
    run_sql(con, *([steps] if steps else []))
    return con


def one(con, sql):
    return con.execute(sql).fetchone()


def date(s):
    return dt.date.fromisoformat(s)
