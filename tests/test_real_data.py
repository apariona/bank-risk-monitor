"""Checks on the full database. Skipped where it has not been built (for example in CI)."""
import duckdb
import numpy as np
import pandas as pd
import pytest

from bankrisk.config import DB_PATH

pytestmark = pytest.mark.skipif(not DB_PATH.exists(), reason="run `python run.py refresh` first")


@pytest.fixture(scope="module")
def con():
    c = duckdb.connect(str(DB_PATH), read_only=True)
    yield c
    c.close()


def test_ratios_match_an_independent_pandas_calculation(con):
    """Recompute all twelve ratios in pandas for 300 banks, without using the SQL logic."""
    certs = "SELECT cert FROM (SELECT DISTINCT cert FROM bank_quarter) ORDER BY hash(cert) LIMIT 300"
    b = con.execute(f"SELECT * FROM bank_quarter WHERE cert IN ({certs})").df()
    m = con.execute(f"SELECT * FROM metrics WHERE cert IN ({certs})").df()
    b["report_date"] = pd.to_datetime(b["report_date"])
    parts = []
    for cert, g in b.groupby("cert"):
        g = g.set_index("report_date").asfreq("QE-DEC")            # gaps become empty rows
        e = pd.DataFrame(index=g.index)
        e["equity_assets"] = g.EQ / g.ASSET * 100
        e["leverage_ratio"] = (g.RBCT1 / g.AVASSETJ * 100).where(g.AVASSETJ > 0)
        u = (g.DEPUNINS / g.DEPDOM).where(g.DEPDOM > 0)
        e["uninsured_share"] = u.where((u >= 0) & (u <= 1.05)) * 100
        e["cash_sec_assets"] = (g.CHBAL + g.SC) / g.ASSET * 100
        e["loans_deposits"] = g.LNLSNET / g.DEP * 100
        loss, before = g.SCHA - g.SCHF + g.SCAA - g.SCAF, g.EQ + g.SCAA - g.SCAF
        e["unrealized_loss_eq"] = np.where(loss.isna(), np.nan, np.where(
            loss <= 0, 0, np.where(before <= 0, np.inf, loss / before.replace(0, np.nan) * 100)))
        e["noncurrent_loans"] = (g.NCLNLS / g.LNLSGR.replace(0, np.nan)) * 100
        avg_loans = g.LNLSGR.rolling(5).mean()
        e["net_chargeoffs"] = (g.NTLNLSQ.rolling(4).sum() / avg_loans.where(avg_loans > 1e-6)) * 100
        cre, cap = g.LNRECONS + g.LNREMULT + g.LNRENRES, g.RBCT1 + g.LNATRES
        e["cre_capital"] = np.where(cre <= 0, 0, np.where(cap <= 0, np.inf, cre / cap.replace(0, np.nan) * 100))
        e["roa"] = g.NETINCQ.rolling(4).sum() / g.ASSET.rolling(5).mean() * 100
        e["asset_growth"] = (g.ASSET / g.ASSET.shift(4) - 1) * 100
        e["deposit_growth"] = (g.DEP / g.DEP.shift(4) - 1) * 100
        parts.append(e[g.cert.notna()].assign(cert=cert))
    exp = pd.concat(parts).reset_index()
    m["report_date"] = pd.to_datetime(m["report_date"])
    j = m.merge(exp, on=["cert", "report_date"], suffixes=("", "_x"), validate="one_to_one")
    assert len(j) == len(m) > 5_000
    for c in exp.columns.difference(["cert", "report_date"]):
        np.testing.assert_allclose(j[c].astype(float), j[c + "_x"].astype(float), rtol=1e-6, atol=1e-6, err_msg=c)


def test_agrees_with_ratios_the_fdic_publishes(con):
    lev, npl = con.execute("""
        SELECT avg((abs(m.leverage_ratio - b.RBC1AAJ) < 0.01)::INT), avg((abs(m.noncurrent_loans - b.NCLNLSR) < 0.01)::INT)
        FROM metrics m JOIN bank_quarter b USING (cert, report_date)""").fetchone()
    assert lev > 0.999 and npl > 0.999
    # Fourth-quarter trailing ROA covers the same year as the FDIC's year-to-date ROA.
    roa = con.execute("""SELECT avg((abs(m.roa - b.ROA) < 0.02)::INT) FROM metrics m
        JOIN bank_quarter b USING (cert, report_date) WHERE month(report_date) = 12 AND m.roa IS NOT NULL""").fetchone()[0]
    assert roa > 0.98


def test_every_failure_has_filings_and_none_after_failing(con):
    assert con.execute("SELECT count(*) FROM failures f WHERE NOT EXISTS "
                       "(SELECT 1 FROM bank_quarter b WHERE b.cert = f.cert)").fetchone()[0] == 0
    assert con.execute("SELECT count(*) FROM bank_quarter b JOIN failures f USING (cert) "
                       "WHERE b.report_date > f.fail_date").fetchone()[0] == 0


def test_no_quarter_is_missing_or_short(con):
    n = con.execute("SELECT report_date, count(*) AS n FROM bank_quarter GROUP BY 1 ORDER BY 1").df()
    assert len(n) == n["report_date"].nunique()
    change = n["n"].pct_change().dropna()
    assert change.between(-0.03, 0.01).all()      # the industry shrinks slowly; a bad download would jump
