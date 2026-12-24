"""Ratio arithmetic, units, joins and missing data, checked against hand calculations."""
import math

import pytest
from helpers import make_db, one, row

STAGES = ["01_staging.sql", "02_metrics.sql"]


def metric(name, q=4, cert=1, **over):
    rows = [row(cert, i) for i in range(4)] + [row(cert, 4, **over)]
    return one(make_db(rows, steps=STAGES), f"SELECT {name} FROM metrics WHERE quarter_index = 2006*4+1+{q}")[0]


@pytest.mark.parametrize("name,expected", [
    ("equity_assets", 10.0),            # 5,000 / 50,000
    ("leverage_ratio", 9.0),            # 4,500 / 50,000
    ("uninsured_share", 20.0),          # 8,000 / 40,000
    ("cash_sec_assets", 30.0),          # (5,000 + 10,000) / 50,000
    ("loans_deposits", 75.0),           # 30,000 / 40,000
    ("noncurrent_loans", 1.0),          # 305 / 30,500
    ("net_chargeoffs", 100 * 40 / 30_500),   # four quarters of 10 over average loans
    ("cre_capital", 200.0),             # 10,000 / (4,500 + 500)
    ("roa", 1.0),                       # four quarters of 125 over 50,000
    ("asset_growth", 0.0),
    ("deposit_growth", 0.0),
    ("unrealized_loss_eq", 0.0),
])
def test_ratio_by_hand(name, expected):
    assert metric(name) == pytest.approx(expected)


def test_dollar_amounts_stay_in_thousands():
    con = make_db([row(1, 0, ASSET=209_026_000)], steps=STAGES)
    assert one(con, "SELECT assets_k FROM metrics")[0] == 209_026_000     # $209 billion


def test_growth_compares_with_the_same_quarter_last_year():
    assert metric("asset_growth", ASSET=60_000) == pytest.approx(20.0)
    assert metric("deposit_growth", DEP=30_000) == pytest.approx(-25.0)


def test_unrealized_losses_count_once():
    # HTM loss 1,000 (not in equity) and AFS loss 600 (already in equity of 5,000).
    v = metric("unrealized_loss_eq", SCHF=3_000, SCAF=5_400)
    assert v == pytest.approx(100 * 1_600 / 5_600)


def test_same_loss_gives_same_ratio_whether_htm_or_afs():
    # Two banks with identical economics: equity before marks 5,000 and a 1,000 loss.
    htm = metric("unrealized_loss_eq", SCHF=3_000, EQ=5_000)
    afs = metric("unrealized_loss_eq", SCAF=5_000, EQ=4_000)
    assert htm == pytest.approx(20.0) and afs == pytest.approx(20.0)


def test_unrealized_gains_are_zero_not_negative():
    assert metric("unrealized_loss_eq", SCHF=4_500) == 0


def test_missing_fair_value_stays_missing():
    assert metric("unrealized_loss_eq", SCHF=None) is None     # thrifts before 2012
    assert metric("unrealized_loss_eq", SCAA=None) is None


def test_negative_capital_is_worst_not_missing():
    assert metric("cre_capital", RBCT1=-900) == math.inf
    assert metric("unrealized_loss_eq", EQ=-3_000, SCHF=3_000) == math.inf
    assert metric("equity_assets", EQ=-500) == pytest.approx(-1.0)


def test_no_loans_means_no_credit_quality_ratio():
    assert metric("noncurrent_loans", LNLSGR=0) is None


def test_impossible_uninsured_share_is_missing():
    assert metric("uninsured_share", DEPUNINS=80_000) is None
    assert metric("uninsured_share", DEPUNINS=-5) is None
    assert metric("uninsured_share", DEPUNINS=40_100) == pytest.approx(100.25)


def test_gap_in_filings_gives_missing_not_older_quarters():
    con = make_db([row(1, i) for i in (0, 1, 3, 4)], steps=STAGES)      # quarter 2 never filed
    roa, nco, growth = one(con, "SELECT roa, net_chargeoffs, asset_growth FROM metrics "
                                "ORDER BY report_date DESC LIMIT 1")
    assert roa is None and nco is None
    assert growth == 0                                                    # year-ago quarter exists


def test_new_bank_has_no_growth():
    con = make_db([row(1, 0)], steps=STAGES)
    assert one(con, "SELECT asset_growth, roa FROM metrics") == (None, None)


def test_join_keeps_one_row_per_bank_quarter_and_banks_apart():
    con = make_db([row(c, q, ASSET=10_000 * c * (q + 1)) for c in (1, 2, 3) for q in range(5)], steps=STAGES)
    assert one(con, "SELECT count(*), count(DISTINCT (cert, report_date)) FROM metrics") == (15, 15)
    got = con.execute("SELECT cert, asset_growth FROM metrics WHERE asset_growth IS NOT NULL ORDER BY cert").fetchall()
    assert got == [(1, 400.0), (2, 400.0), (3, 400.0)]


def test_universe_filters():
    rows = [row(1, 0), row(2, 0, INSFDIC=0), row(3, 0, BKCLASS="OI"), row(4, 0, DEP=0)]
    assert make_db(rows, steps=STAGES).execute("SELECT cert FROM metrics").fetchall() == [(1,)]


def test_assistance_is_not_a_failure():
    con = make_db([row(1, 0)], failures=[(1, "3/10/2007", "ASSISTANCE"), (2, "3/12/2007", "FAILURE")], steps=STAGES)
    assert con.execute("SELECT cert, CAST(fail_date AS VARCHAR) FROM failures").fetchall() == [(2, "2007-03-12")]
