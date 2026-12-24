"""Fill the numbers in the documents from the saved output files.

docs/templates/*.md contain placeholders like {{hold_score_caught}}. Every backtest or data
figure in the README, final report and interview guide comes through here, and a test
fails if a committed document differs from its template plus outputs/.
"""
from __future__ import annotations

import json
import re
from math import comb

import pandas as pd

from .config import OUTPUTS, ROOT, load_config

TARGETS = {"README.md": ROOT / "README.md",
           "FINAL_REPORT.md": ROOT / "docs" / "FINAL_REPORT.md",
           "INTERVIEW_GUIDE.md": ROOT / "docs" / "INTERVIEW_GUIDE.md"}
NAMES = {"score": "Peer score", "equity_assets": "Equity / assets only",
         "logistic_4q": "Logistic regression", "logistic_8q": "Logistic regression"}


def load(name):
    return json.loads((OUTPUTS / name).read_text(encoding="utf-8"))


def sign_test(a_only: int, b_only: int) -> float:
    """Exact two-sided McNemar test on the failures that only one method caught."""
    n, k = a_only + b_only, min(a_only, b_only)
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def table(rows, methods) -> str:
    out = ["| Horizon | Flagged | Method | Failures caught | Failing bank-quarters flagged | Flags followed by failure "
           "| False alarms | Median warning |", "|---|---|---|---|---|---|---|---|"]
    for h in (4, 8):
        for r in (0.05, 0.10):
            for x in rows:
                if x["horizon_quarters"] == h and x["flag_rate"] == r and x["method"] in methods:
                    out.append(f"| {h} quarters | {r:.0%} | {NAMES[x['method']]} | {x['caught']} of {x['failures']} "
                               f"({x['caught_share']:.0%}) | {x['bank_quarter_recall']:.0%} | {x['precision']:.1%} | "
                               f"{x['false_alarms']:,} | {x['median_warning_months']:.1f} months |")
    return "\n".join(out)


def values() -> dict[str, str]:
    dev, hold, dq = load("backtest_development.json"), load("backtest_holdout.json"), load("data_quality.json")
    v: dict[str, str] = {}

    def add(prefix, rows, methods):
        for x in rows:
            if x["method"] not in methods:
                continue
            m = {"score": "score", "equity_assets": "eq"}.get(x["method"], "logit")
            key = f"{prefix}_{m}_{x['horizon_quarters']}q{round(x['flag_rate'] * 100)}"
            v[key + "_caught"], v[key + "_n"] = str(x["caught"]), str(x["failures"])
            v[key + "_share"] = f"{x['caught_share']:.0%}"
            if x.get("caught_ci95"):
                v[key + "_ci"] = f"{x['caught_ci95'][0]:.0%} to {x['caught_ci95'][1]:.0%}"
            if "precision" in x:
                v[key + "_precision"] = f"{x['precision']:.1%}"
                v[key + "_false"] = f"{x['false_alarms']:,}"
                v[key + "_recall"] = f"{x['bank_quarter_recall']:.0%}"
                v[key + "_warning"] = f"{x['median_warning_months']:.1f}"
                v[key + "_banks_flagged"] = f"{x['banks_flagged']:,}"
                v[key + "_last"] = str(x["caught_at_last_report"])

    everyone = ("score", "equity_assets", "logistic_4q", "logistic_8q")
    add("dev", dev["results"], everyone)
    add("val", dev["challenger"]["validation"], everyone)
    add("hold", hold["results"], everyone)
    add("ex", hold["recall_without_2023_case_studies"], everyone)
    v["dev_table"] = table(dev["results"], ("score", "equity_assets"))
    v["hold_table"] = table(hold["results"], everyone)

    f = pd.read_csv(OUTPUTS / "holdout_failures.csv")
    f = f[(f["horizon_quarters"] == 4) & (f["flag_rate"] == 0.05)]
    p = f.pivot(index="cert", columns="method", values="caught")
    s_only, e_only = int((p["score"] & ~p["equity_assets"]).sum()), int((~p["score"] & p["equity_assets"]).sum())
    v["score_only"], v["eq_only"] = str(s_only), str(e_only)
    v["sign_p"] = f"{sign_test(s_only, e_only):.2f}"
    missed = f[(f["method"] == "score") & ~f["caught"]].sort_values("fail_date")
    v["missed_n"] = str(len(missed))
    v["missed_list"] = ", ".join(f"{n.title().replace('Nb Of', 'NB of').replace('Fsb', 'FSB')} ({d[:4]})"
                                 for n, d in zip(missed["name"], missed["fail_date"]))

    c = pd.read_csv(OUTPUTS / "case_studies.csv")
    for cert, tag in ((24735, "svb"), (57053, "sbny"), (59017, "frb")):
        for method, m in (("score", ""), ("equity_assets", "_eq")):
            x = c[(c["cert"] == cert) & (c["method"] == method)].sort_values("as_of")
            v[f"{tag}{m}_flagged5"], v[f"{tag}{m}_n"] = str(int(x["flagged_5pct"].sum())), str(len(x))
            v[f"{tag}{m}_flagged10"] = str(int(x["flagged_10pct"].sum()))
            v[f"{tag}{m}_last"] = f"{x['riskier_than_pct'].iloc[-1]:.0f}%"
            v[f"{tag}{m}_last_flag"] = "yes" if x["flagged_5pct"].iloc[-1] else "no"
        v[f"{tag}_rate"] = f"{x['rate'].iloc[-1]:.0f}"

    g = {(x["versus"], x["horizon_quarters"]): x for x in dev["challenger"]["gains"]}
    for (versus, h), x in g.items():
        k = f"gain_{'score' if versus == 'score' else 'eq'}_{h}q"
        v[k] = f"{100 * x['gain']:+.0f}"
        v[k + "_ci"] = f"{100 * x['ci'][0]:+.0f} to {100 * x['ci'][1]:+.0f}"
    opt = dev["growth_choice"]["options"]
    v["growth_two"], v["growth_high"] = f"{opt['two_sided']['average']:.0%}", f"{opt['high']['average']:.0%}"

    v["bank_quarters"], v["banks"] = f"{dq['bank_quarters']:,}", f"{dq['banks']:,}"
    v["scored"] = f"{dq['scored_bank_quarters'] / dq['bank_quarters']:.1%}"
    q = lambda d: f"Q{pd.Timestamp(d).quarter} {pd.Timestamp(d).year}"  # noqa: E731
    v["first_quarter"], v["last_quarter"] = q(dq["first_quarter"]), q(dq["last_quarter"])
    v["first_year"], v["last_year"] = dq["first_quarter"][:4], dq["last_quarter"][:4]
    v["rate_missing_before"] = f"{dq['missing_percent']['unrealized_loss_eq']['before_2012']:.1f}%"
    v["failures_through"] = hold["period"]["failures_through"]
    v["total_failures"] = str(dev["results"][0]["failures"] + hold["results"][0]["failures"])
    v["downloaded"] = dq["sources"]["financials"]["downloaded_at"][:10]
    ver = pd.read_csv(OUTPUTS / "verification.csv")
    v["verify_ok"], v["verify_n"], v["verify_banks"] = str(int(ver["matches"].sum())), str(len(ver)), str(ver["bank"].nunique())
    v["lag"] = str(load_config()["method"]["reporting_lag_days"])
    return v


def render_text(name: str, v: dict[str, str] | None = None) -> str:
    v = v or values()
    text = (ROOT / "docs" / "templates" / name).read_text(encoding="utf-8")
    unknown = set(re.findall(r"\{\{(\w+)\}\}", text)) - set(v)
    if unknown:
        raise KeyError(f"{name}: no saved output for {sorted(unknown)}")
    return re.sub(r"\{\{(\w+)\}\}", lambda m: v[m.group(1)], text)


def render(log=print) -> None:
    v = values()
    for name, path in TARGETS.items():
        if (ROOT / "docs" / "templates" / name).exists():
            path.write_text(render_text(name, v), encoding="utf-8", newline="\n")
            log(f"  wrote {path.relative_to(ROOT)}")
