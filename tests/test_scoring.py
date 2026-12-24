"""Percentiles, peer groups, category scores and missing-data rules."""
import copy

import pytest
from helpers import make_db, one, row

from bankrisk.config import load_config


def panel(n=40, q=5, **by_cert):
    """n identical small banks over q quarters; by_cert={'c3': {...}} changes bank 3's last quarter."""
    out = []
    for c in range(1, n + 1):
        for i in range(q):
            out.append(row(c, i, **(by_cert.get(f"c{c}", {}) if i == q - 1 else {})))
    return out


LAST = "report_date = (SELECT max(report_date) FROM metrics)"


def pct(con, metric, cert):
    return one(con, f"SELECT percentile FROM metric_percentiles WHERE {LAST} AND metric='{metric}' AND cert={cert}")[0]


def test_ties_share_the_middle_rank():
    con = make_db(panel())
    assert pct(con, "equity_assets", 7) == 50
    assert one(con, f"SELECT min(score), max(score) FROM scores WHERE {LAST}") == (50, 50)


def test_direction_low_capital_is_riskier():
    con = make_db(panel(c1=dict(EQ=1_000), c2=dict(EQ=9_000)))
    assert pct(con, "equity_assets", 1) == pytest.approx(100 * 39.5 / 40)
    assert pct(con, "equity_assets", 2) == pytest.approx(100 * 0.5 / 40)


def test_growth_is_risky_in_both_directions():
    con = make_db(panel(c1=dict(DEP=60_000), c2=dict(DEP=20_000)))
    assert pct(con, "deposit_growth", 1) > 95 and pct(con, "deposit_growth", 2) > 95


def test_extreme_outlier_moves_nobody_else():
    a = make_db(panel(c1=dict(NCLNLS=400)))
    b = make_db(panel(c1=dict(NCLNLS=30_000)))
    q = f"SELECT cert, score FROM scores WHERE {LAST} ORDER BY cert"
    assert a.execute(q).fetchall() == b.execute(q).fetchall()


def test_infinite_ratio_ranks_worst():
    con = make_db(panel(c1=dict(RBCT1=-5_000)))
    assert pct(con, "cre_capital", 1) == pytest.approx(100 * 39.5 / 40)


def test_missing_category_is_dropped_and_weights_rescaled():
    con = make_db(panel(c1=dict(SCHF=None, EQ=1_000)))
    score, n, rate, cap, liq, cred, earn = one(
        con, f"SELECT score, n_categories, rate, capital, liquidity, credit, earnings FROM scores WHERE {LAST} AND cert=1")
    assert n == 4 and rate is None
    assert score == pytest.approx((cap + liq + cred + earn) / 4, abs=1e-5)


def test_too_few_categories_gives_no_score():
    # No fair values, no current loans, no charge-off data: rate and credit cannot be scored.
    con = make_db(panel(c1=dict(SCHF=None, LNLSGR=0, NCLNLS=0, NTLNLSQ=None)))
    assert one(con, f"SELECT count(*) FROM scores WHERE {LAST} AND cert=1")[0] == 0


def test_total_is_weighted_mean_of_categories():
    cfg = copy.deepcopy(load_config())
    cfg["method"]["categories"]["capital"]["weight"] = 0.6
    con = make_db(panel(c1=dict(EQ=1_000)), config=cfg)
    s, c, l, r, k, e = one(con, "SELECT score, capital, liquidity, rate, credit, earnings FROM scores "
                                f"WHERE {LAST} AND cert=1")
    assert s == pytest.approx((0.6 * c + 0.2 * (l + r + k + e)) / 1.4, abs=1e-5)


def test_banks_are_ranked_only_against_their_size_group():
    big = [row(c, i, ASSET=500_000, EQ=10_000) for c in range(101, 141) for i in range(5)]
    con = make_db(panel() + big)
    assert pct(con, "equity_assets", 1) == 50 and pct(con, "equity_assets", 101) == 50


def test_small_peer_group_merges_with_next_size_down():
    few = [row(c, i, ASSET=200_000) for c in range(101, 106) for i in range(5)]
    con = make_db(panel() + few)
    assert one(con, f"SELECT DISTINCT peer_group, peer_count, peer_group_merged FROM peers WHERE {LAST} AND cert>100") == (1, 45, True)


def test_peer_group_boundaries_are_lower_inclusive():
    con = make_db(panel(n=40) + [row(c, i, ASSET=100_000) for c in range(101, 141) for i in range(5)])
    assert one(con, f"SELECT DISTINCT peer_group FROM peers WHERE {LAST} AND cert=101")[0] == 2
