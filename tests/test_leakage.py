"""The future must not be able to change the past."""
import pandas as pd
import pytest
from helpers import make_db, row

from bankrisk import challenger as ch
from bankrisk import freeze as fz
from bankrisk.config import load_config
from bankrisk.signals import hide_after, set_signals


def banks(last_q):
    return [row(c, i, EQ=3_000 + 50 * c + 10 * i, NCLNLS=10 * c + i, DEP=40_000 + 100 * c * i)
            for c in range(1, 41) for i in range(last_q + 1)]


def early_scores(con):
    return con.execute("SELECT * FROM scores WHERE report_date <= DATE '2007-06-30' ORDER BY cert, report_date").fetchall()


def test_later_quarters_do_not_change_earlier_scores():
    assert early_scores(make_db(banks(5))) == early_scores(make_db(banks(12)))


def test_later_failures_do_not_change_scores_or_ranks():
    a, b = make_db(banks(8)), make_db(banks(8), failures=[(3, "12/1/2009", "FAILURE")])
    set_signals(a), set_signals(b)
    q = "SELECT cert, report_date, method, position FROM flags ORDER BY ALL"
    assert a.execute(q).fetchall() == b.execute(q).fetchall()


def test_training_uses_only_closed_windows():
    df = pd.DataFrame({"cert": [1, 2, 3], "as_of": pd.to_datetime(["2008-03-01", "2008-12-31", "2009-03-01"]),
                       "fail_date": pd.to_datetime(["2009-01-10", None, "2009-04-01"])})
    t = ch.training_rows(df, 4, "2010-01-01")
    assert list(t["cert"]) == [1, 2]            # bank 3's window ends 2010-03-01
    assert list(t["y"]) == [1, 0]


def test_development_cannot_see_holdout_failures():
    df = pd.DataFrame({"fail_date": pd.to_datetime(["2019-12-31", "2020-01-01", "2023-03-10"])})
    assert list(hide_after(df, "2019-12-31")["fail_date"].notna()) == [True, False, False]


def test_holdout_is_locked_without_a_freeze(tmp_path, monkeypatch):
    monkeypatch.setattr(fz, "FREEZE_FILE", tmp_path / "freeze.json")
    with pytest.raises(RuntimeError, match="not been frozen"):
        fz.require_frozen(load_config())


def test_holdout_is_locked_after_any_method_change(tmp_path, monkeypatch):
    monkeypatch.setattr(fz, "FREEZE_FILE", tmp_path / "freeze.json")
    cfg = load_config()
    fz.freeze(cfg)
    fz.require_frozen(cfg)
    cfg["method"]["categories"]["capital"]["weight"] = 0.3
    with pytest.raises(RuntimeError, match="differs"):
        fz.require_frozen(cfg)
