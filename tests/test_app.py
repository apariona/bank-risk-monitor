"""Open every page with Streamlit's test runner and exercise the awkward cases."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app"


@pytest.fixture(autouse=True)
def app_on_path(monkeypatch):
    monkeypatch.syspath_prepend(str(APP))


def page(name):
    return AppTest.from_file(str(APP / "views" / f"{name}.py"), default_timeout=60).run()


def text(at):
    parts = [*at.markdown, *at.caption, *at.info, *at.warning, *at.header, *at.subheader, *at.title]
    return " ".join(str(e.value) for e in parts)


@pytest.mark.parametrize("name", ["lookup", "compare", "industry", "backtest", "methodology"])
def test_page_opens(name):
    assert not page(name).exception


def test_full_app_opens_with_disclaimer():
    at = AppTest.from_file(str(APP / "app.py"), default_timeout=60).run()
    assert not at.exception and "not a failure prediction" in text(at)


@pytest.mark.parametrize("query,expect", [
    ("24735", "failed on March 10, 2023"),             # failed bank by certificate
    ("silicon valley bank", "Silicon Valley Bank"),
    ("republic first bank", "Republic"),                # former name
    ("washington mutual bank", "Washington Mutual"),    # gone since 2008
    ("zzz no such bank", "No bank matches"),
    ("999999999", "No bank matches"),
    ("   ", "Enter a bank name"),
    ("(bank[", "No bank matches"),                      # regex characters
])
def test_search(query, expect):
    at = page("lookup")
    at.text_input[0].set_value(query).run()
    assert not at.exception and expect.lower() in text(at).lower()


@pytest.mark.parametrize("query,cert", [("JPMorgan Chase Bank", 628), ("signature bank", 57053), ("wells fargo", 3511),
                                        ("first republic", 59017), ("bank of america", 3510)])
def test_the_bank_people_mean_comes_first(query, cert):
    import common
    assert common.search(query).iloc[0]["cert"] == cert


def test_app_opens_on_the_large_jpmorgan_charter():
    assert "certificate 628 " in text(page("lookup"))


def test_every_quarter_and_ratio_of_a_failed_thrift_renders():
    import common
    b = common.query("""SELECT cert FROM bank_quarters JOIN banks USING (cert)
                        WHERE status = 'failed' AND isinf(cre_capital) AND unrealized_loss_eq IS NULL LIMIT 1""")
    at = page("lookup")
    at.text_input[0].set_value(str(b["cert"][0])).run()
    assert "not available: interest rate risk" in text(at).lower()
    at.selectbox[-1].set_value("cre_capital").run()
    assert not at.exception and "no positive capital" in text(at).lower()
    at.selectbox[-1].set_value("unrealized_loss_eq").run()
    assert not at.exception


def test_unscored_quarter_is_explained():
    import common
    q = common.query("SELECT cert, report_date FROM bank_quarters WHERE score IS NULL ORDER BY cert LIMIT 1")
    at = page("lookup")
    at.text_input[0].set_value(str(q["cert"][0])).run()
    at.selectbox[1].set_value(q["report_date"][0]).run()
    assert not at.exception and "no score for this quarter" in text(at)


def test_compare_handles_too_few_and_never_overlapping_banks():
    import common
    b = common.banks()
    at = page("compare")
    at.multiselect[0].set_value([]).run()
    assert "at least two" in text(at)
    at.toggle[0].set_value(True).run()
    first = common.query("SELECT cert FROM banks WHERE last_report < DATE '2008-01-01' LIMIT 1")["cert"][0]
    late = common.query("SELECT cert FROM bank_quarters GROUP BY cert HAVING min(report_date) > DATE '2015-01-01' LIMIT 1")["cert"][0]
    at.multiselect[0].set_value([b.index[b["cert"] == c][0] for c in (first, late)]).run()
    assert not at.exception and "never filed a report for the same quarter" in text(at)


@pytest.mark.parametrize("h,r", [(4, .05), (4, .10), (8, .05), (8, .10)])
def test_backtest_settings(h, r):
    at = page("backtest")
    at.radio[0].set_value(h).run()
    at.radio[1].set_value(r).run()
    assert not at.exception


def test_industry_works_for_every_ratio_and_size():
    at = page("industry")
    for metric in ("unrealized_loss_eq", "cre_capital", "roa"):
        for group in (0, 1, 5):
            at.selectbox[0].set_value(metric)
            at.selectbox[1].set_value(group).run()
            assert not at.exception


def test_wording_stays_neutral():
    for f in [*APP.rglob("*.py")]:
        body = f.read_text(encoding="utf-8").lower()
        assert "unsafe" not in body.replace("unsafe_allow_html", "") and "about to fail" not in body
