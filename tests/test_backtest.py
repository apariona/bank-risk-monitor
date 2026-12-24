"""Flag counts, warning windows and the evaluation arithmetic."""
import pandas as pd
import pytest
from helpers import make_db, one, row

from bankrisk import backtest as bt


def toy_flags():
    """100 banks, 6 quarterly as-of dates. Bank 1 is always riskiest, bank 50 is mid-table.
    Bank 1 fails 2011-01-15, bank 50 fails 2011-02-15."""
    rows = []
    for d in pd.date_range("2010-01-01", periods=6, freq="QS"):
        for c in range(1, 101):
            fail = {1: "2011-01-15", 50: "2011-02-15"}.get(c)
            if fail and pd.Timestamp(fail) <= d:
                continue
            rows.append((c, d, pd.Timestamp(fail) if fail else pd.NaT, c, 100))
    return pd.DataFrame(rows, columns=["cert", "as_of", "fail_date", "position", "n_banks"])


FAILS = pd.DataFrame({"cert": [1, 50, 999], "name": ["A", "B", "C"], "assets_at_failure_k": [1, 1, 1],
                      "fail_date": pd.to_datetime(["2011-01-15", "2011-02-15", "2011-03-01"])})


def test_flag_count_is_exact():
    f = pd.DataFrame({"position": range(1, 101), "n_banks": 100})
    assert bt.is_flagged(f, 0.05).sum() == 5
    f = pd.DataFrame({"position": range(1, 102), "n_banks": 101})
    assert bt.is_flagged(f, 0.05).sum() == 6      # rounds up


def test_evaluation_by_hand():
    r = bt.evaluate(toy_flags(), FAILS, 4, 0.05, "2010-01-01", "2010-07-01")
    # Failures: bank 1 caught, bank 50 missed, bank 999 never scored and still counted.
    assert (r["failures"], r["failures_scored"], r["caught"]) == (3, 2, 1)
    assert r["caught_share"] == pytest.approx(1 / 3)
    # Three as-of dates (Jan, Apr, Jul 2010). Four quarters after 2010-01-01 is 2011-01-01,
    # before either failure, so only Apr and Jul are failing bank-quarters.
    assert r["flagged_bank_quarters"] == 15 and r["true_alarms"] == 2 and r["false_alarms"] == 13
    assert r["precision"] == pytest.approx(2 / 15)
    assert r["failing_bank_quarters"] == 4 and r["bank_quarter_recall"] == pytest.approx(0.5)


def test_warning_time_starts_at_first_flag_inside_the_window():
    t = bt.failure_table(toy_flags(), FAILS, 4, 0.05).set_index("cert")
    assert t.loc[1, "warning_months"] == pytest.approx((pd.Timestamp("2011-01-15") - pd.Timestamp("2010-04-01")).days / 30.4375)
    assert pd.isna(t.loc[50, "warning_months"]) and not t.loc[999, "caught"]


def test_wilson_matches_published_example():
    lo, hi = bt.wilson(8, 10)          # textbook value: 0.490 to 0.943
    assert lo == pytest.approx(0.490, abs=1e-3) and hi == pytest.approx(0.943, abs=1e-3)
    assert bt.wilson(0, 0) is None


def test_bank_that_failed_before_publication_is_not_in_the_panel():
    # Quarter-end 2007-03-31, public 2007-05-30. Failing on 05-30 is too late to warn; 05-31 is not.
    rows = [row(c, i) for c in range(1, 41) for i in range(5)]
    con = make_db(rows, failures=[(1, "5/30/2007", "FAILURE"), (2, "5/31/2007", "FAILURE")])
    got = {c for (c,) in con.execute("SELECT cert FROM panel WHERE report_date = DATE '2007-03-31'").fetchall()}
    assert 1 not in got and 2 in got
    assert one(con, "SELECT CAST(as_of AS VARCHAR) FROM panel WHERE report_date = DATE '2007-03-31'")[0] == "2007-05-30"
