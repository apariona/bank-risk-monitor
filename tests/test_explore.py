"""The after-the-fact analysis: arithmetic, and agreement with the main backtest."""
import pandas as pd
import pytest

from bankrisk import explore as ex
from bankrisk.report import load


def test_sign_test_by_hand():
    assert ex.sign_test(4, 1) == pytest.approx(0.375)      # 2 * (1 + 5) / 32
    assert ex.sign_test(0, 0) == 1 and ex.sign_test(3, 3) == 1


def test_lead_time_by_hand():
    """One bank fails 2011-01-15. The score flags it on every date, the ratio only on the last."""
    dates = pd.to_datetime(["2010-03-01", "2010-05-30", "2010-08-29", "2010-11-29"])
    base = pd.DataFrame({"cert": 1, "as_of": dates, "fail_date": pd.Timestamp("2011-01-15"), "n_banks": 100})
    fails = pd.DataFrame({"cert": [1, 2]})                  # bank 2 was never scored and still counts
    got = ex.by_lead_time(base.assign(position=1), base.assign(position=[50, 50, 50, 1]), fails, 0.05, quarters=5)
    assert [x["score"] for x in got] == [1, 1, 1, 1, 0]
    assert [x["equity_assets"] for x in got] == [1, 0, 0, 0, 0]
    assert all(x["failures"] == 2 for x in got)


@pytest.mark.parametrize("period,file", [("development", "backtest_development.json"), ("holdout", "backtest_holdout.json")])
def test_curve_agrees_with_the_main_backtest(period, file):
    main = {(r["method"], r["flag_rate"]): r["caught"] for r in load(file)["results"] if r["horizon_quarters"] == 4}
    for x in load("exploration.json")["by_flag_rate"]:
        if x["period"] == period and x["flag_rate"] in (0.05, 0.10):
            assert x["caught"] == main[(x["method"], x["flag_rate"])]


def test_sixty_day_delay_agrees_with_the_main_backtest():
    main = {r["method"]: r["caught"] for r in load("backtest_development.json")["results"]
            if r["horizon_quarters"] == 4 and r["flag_rate"] == 0.05}
    for x in load("exploration.json")["publication_lag"]:
        if x["lag_days"] == 60:
            assert x["caught"] == main[x["method"]]


def test_full_score_agrees_with_the_main_backtest():
    main = next(r for r in load("backtest_development.json")["results"]
                if (r["method"], r["horizon_quarters"], r["flag_rate"]) == ("score", 4, 0.05))
    full = next(x for x in load("exploration.json")["leave_one_category_out"] if x["dropped"] is None)
    assert (full["caught"], full["failures"]) == (main["caught"], main["failures"])
    assert full["bank_quarter_recall"] == pytest.approx(main["bank_quarter_recall"])


def test_analysis_is_labelled_as_after_the_fact():
    assert "after the holdout was opened" in load("exploration.json")["note"]
