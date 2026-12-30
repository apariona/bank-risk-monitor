"""The parts of docs/index.html (the GitHub Pages results page) that are tables rather than single numbers."""
from __future__ import annotations

import json
from html import escape

import pandas as pd

from .config import OUTPUTS, load_config
from .holdout import CASES
from .labels import bank_name, money


def pips(on: list[bool], css: str, label: str) -> str:
    return (f'<span class="pips {css}" role="img" aria-label="{label}">'
            + "".join('<i class="on"></i>' if x else "<i></i>" for x in on) + "</span>")


def failure_rows() -> str:
    f = pd.read_csv(OUTPUTS / "holdout_failures.csv", parse_dates=["fail_date"])
    f = f[(f["horizon_quarters"] == 4) & (f["flag_rate"] == 0.05)]
    ratio = f[f["method"] == "equity_assets"].set_index("cert")
    out = []
    for r in f[f["method"] == "score"].sort_values("fail_date").itertuples():
        cells = ""
        for x, css in ((r, "score"), (ratio.loc[r.cert], "ratio")):
            n, of = int(x.quarters_flagged), int(x.quarters_scored)
            cells += f"<td>{pips([i < n for i in range(of)], css, f'Flagged in {n} of {of} quarters')}</td>"
        day, size = f"{r.fail_date:%b %Y}", money(r.assets_at_failure_k)
        out.append(f'<tr{" class=known" if r.cert in CASES else ""}><th scope="row">{escape(bank_name(r.name))}'
                   f'<small>{day}, {size}</small></th><td class="opt">{day}</td><td class="opt num">{size}</td>{cells}</tr>')
    return "\n".join(out)


def site_values() -> dict[str, str]:
    links = load_config()["links"]
    c = pd.read_csv(OUTPUTS / "case_studies.csv", parse_dates=["as_of"]).sort_values("as_of")
    cases = []
    for cert, g in c.groupby("cert", sort=False):
        for method, label, css in (("score", "Score", "score"), ("equity_assets", "Equity / assets", "ratio")):
            x = g[g["method"] == method]
            on = x["flagged_5pct"].astype(bool).tolist()
            name = f'<th scope="rowgroup" rowspan="2">{escape(x["bank"].iloc[0])}</th>' if css == "score" else ""
            quarters = ", ".join(f"{d:%b %Y}" for d in x.loc[on, "as_of"]) or "none"
            cases.append((cert, f'<tr{" class=first" if name else ""}>{name}<td>{label}</td>'
                                f'<td>{pips(on, css, "Quarters flagged: " + quarters)}</td></tr>'))
    order = list(CASES)
    lead = [x for x in json.loads((OUTPUTS / "exploration.json").read_text(encoding="utf-8"))["by_lead_time"]
            if x["period"] == "development"]
    app = f'<a class="btn" href="{escape(links["app"])}">Open the app</a>' if links["app"] else ""
    return {
        "repo_url": links["repo"],
        "live_links": (f"**[Open the app]({links['app']})** or " if links["app"] else "") + f"**[See the results page]({links['page']})**",
        "app_button": app, "failure_rows": failure_rows(),
        "case_rows": "\n".join(html for _, html in sorted(cases, key=lambda t: order.index(t[0]))),
        "case_first": f"{c['as_of'].min():%b %Y}", "case_last": f"{c['as_of'].max():%b %Y}",
        "lead_rows": "\n".join(f'<tr><td>{x["quarters_before"]}</td><td>{x["score"]}</td><td>{x["equity_assets"]}</td></tr>'
                               for x in lead)}
