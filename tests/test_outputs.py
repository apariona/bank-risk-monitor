"""Committed results, documents and app data must agree with each other."""
import re

import duckdb
import pandas as pd
import pytest

from bankrisk import report
from bankrisk.config import APP_DATA, OUTPUTS, ROOT, load_config
from bankrisk.freeze import require_frozen
from bankrisk.holdout import CASES
from bankrisk.labels import METRICS
from bankrisk.site import ROUNDS, pairs


@pytest.mark.parametrize("name", list(report.TARGETS))
def test_documents_match_saved_outputs(name):
    assert report.TARGETS[name].read_text(encoding="utf-8") == report.render_text(name)


def test_no_result_is_typed_by_hand_in_a_template():
    """Backtest-style figures ('15 of 20', '6.7%') may not appear in templates."""
    allowed = {"5%", "10%", "99%", "20%", "95%"}   # flag rates, a round claim, category weight, interval level
    for name in report.TARGETS:
        t = (ROOT / "docs" / "templates" / name).read_text(encoding="utf-8")
        assert not re.findall(r"\b\d+ of \d+\b", t), name
        assert set(re.findall(r"\b\d+(?:\.\d+)?%", t)) <= allowed, name


def test_method_is_still_the_frozen_one():
    record = require_frozen(load_config())
    assert report.load("backtest_holdout.json")["freeze"]["method_sha256"] == record["method_sha256"]


def test_holdout_summary_agrees_with_the_bank_level_file():
    d = pd.read_csv(OUTPUTS / "holdout_failures.csv")
    for r in report.load("backtest_holdout.json")["results"]:
        x = d[(d["method"] == r["method"]) & (d["horizon_quarters"] == r["horizon_quarters"]) & (d["flag_rate"] == r["flag_rate"])]
        assert (len(x), int(x["caught"].sum())) == (r["failures"], r["caught"])
        assert r["true_alarms"] + r["false_alarms"] == r["flagged_bank_quarters"]


def test_case_studies_are_complete_and_use_only_public_reports():
    c = pd.read_csv(OUTPUTS / "case_studies.csv", parse_dates=["as_of", "fail_date", "report_date"])
    assert set(c["cert"]) == set(CASES)
    assert (c.groupby(["cert", "method"]).size() == 8).all()
    assert (c["as_of"] < c["fail_date"]).all()
    assert ((c["as_of"] - c["report_date"]).dt.days == 60).all()


def test_app_data_matches_results():
    q = duckdb.sql(f"SELECT * FROM '{(APP_DATA / 'bank_quarters.parquet').as_posix()}'")
    assert duckdb.sql("SELECT count(*) - count(DISTINCT (cert, report_date)) FROM q").fetchall()[0][0] == 0
    c = pd.read_csv(OUTPUTS / "case_studies.csv")
    c = c[c["method"] == "score"]
    a = duckdb.sql(f"""SELECT cert, CAST(report_date AS VARCHAR) AS report_date, score AS app_score
                       FROM '{(APP_DATA / 'bank_quarters.parquet').as_posix()}'""").df()
    m = c.assign(report_date=c["report_date"].str[:10]).merge(a, on=["cert", "report_date"])
    assert len(m) == len(c) and (m["score"] - m["app_score"]).abs().max() < 0.051


def test_every_downloaded_field_is_documented():
    doc = (ROOT / "docs" / "data_dictionary.md").read_text(encoding="utf-8")
    d = load_config()["data"]
    for f in {*d["financial_fields"], *d["failure_fields"], *d["institution_fields"]}:
        assert re.search(rf"\b{f}\b", doc), f


def test_labels_cover_every_ratio():
    assert set(METRICS) == set(load_config()["method"]["metrics"])


def test_results_page_shows_the_failures_as_scored():
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    rows = re.findall(r'<div class="row">(.*?)</div>', html)
    main = {r["method"]: r for r in report.load("backtest_holdout.json")["results"]
            if r["horizon_quarters"] == 4 and r["flag_rate"] == 0.05}
    for method, row in zip(("score", "equity_assets"), rows):
        assert row.count("<i ") == main[method]["failures"]
        assert row.count('class="hit') == main[method]["caught"]
        assert row.count("known") == len(CASES)


def test_game_pairs_follow_the_stated_rule():
    """Recheck in pandas: the survivor is the open bank with the closest score in the same quarter and size group."""
    p = pairs()
    game = report.load("game.json")
    assert len(p) == game["pairs"] and int((p["f_equity_assets"] < p["o_equity_assets"]).sum()) == game["less_equity_was_right"]
    q = pd.read_parquet(APP_DATA / "bank_quarters.parquet", columns=["cert", "report_date", "peer_group", "score"])
    b = pd.read_parquet(APP_DATA / "banks.parquet", columns=["cert", "status"])
    for r in p.itertuples():
        same = q[pd.to_datetime(q["report_date"]) == pd.Timestamp(r.report_date)]
        me = same[same["cert"] == r.cert].iloc[0]
        rest = same[(same["peer_group"] == me["peer_group"]) & same["cert"].isin(b.loc[b["status"] == "active", "cert"])]
        gap = (rest["score"] - me["score"]).abs()
        assert r.other_cert in set(rest.loc[gap <= gap.min() + 1e-4, "cert"])
        assert pd.Timestamp(r.report_date) + pd.Timedelta(days=60) < pd.Timestamp(r.fail_date)


def test_survivors_are_not_named_on_the_page():
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8").lower()
    b = pd.read_parquet(APP_DATA / "banks.parquet", columns=["cert", "name"]).set_index("cert")["name"]
    for cert in pairs().set_index("cert").loc[list(ROUNDS), "other_cert"]:
        assert b[cert].lower() not in html
