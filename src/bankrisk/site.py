"""Builds the guessing game and the two result rows on docs/index.html (the GitHub Pages site)."""
from __future__ import annotations

import json
from html import escape

import duckdb
import pandas as pd

from .config import APP_DATA, OUTPUTS, load_config, save
from .holdout import CASES
from .labels import bank_name

# Five failures chosen by hand to go from easy to impossible. The other bank in each round is chosen by rule.
ROUNDS = {
    15426: "Almena State Bank, Kansas. A quarter of its loans had gone bad and the cushion was almost gone. This is the easy kind.",
    27332: "Republic First, Philadelphia. Its loans were fine. Its bonds had lost more than the whole cushion was worth.",
    24735: "Silicon Valley Bank. Nearly every deposit was too big to be insured, so customers had a reason to run. "
           "More than $40 billion left in one day.",
    29566: "United Fidelity, Indiana. It had more cushion than the bank that survived. The program I wrote (below) missed it too.",
    25851: "Heartland Tri-State, Kansas. You couldn't have known. Two months after this report its chief executive began "
           "wiring out $47 million, allegedly to a crypto scam.",
}


def pairs() -> pd.DataFrame:
    """Each failure since 2020 on its last public report, beside the bank still open today whose score was closest
    to it in the same quarter and size group. Ties go to the lower certificate number."""
    con = duckdb.connect()
    for t in ("bank_quarters", "banks"):
        con.execute(f"CREATE VIEW {t} AS FROM '{(APP_DATA / f'{t}.parquet').as_posix()}'")
    fails = pd.read_csv(OUTPUTS / "holdout_failures.csv", parse_dates=["fail_date"]).drop_duplicates("cert")
    con.register("fails", fails[["cert", "fail_date"]])
    lag = load_config()["method"]["reporting_lag_days"]
    cols = ("equity_assets", "noncurrent_loans", "roa", "uninsured_share", "unrealized_loss_eq", "score")
    pick = ", ".join(f"round(CAST({a}.{c} AS DOUBLE), 2) AS {a}_{c}" for a in ("f", "o") for c in cols)
    return con.execute(f"""
        WITH last AS (
            SELECT x.cert, x.fail_date, max(q.report_date) AS report_date
            FROM fails x JOIN bank_quarters q ON q.cert = x.cert AND q.report_date + INTERVAL {lag} DAY < x.fail_date
            GROUP BY ALL)
        SELECT l.cert, l.fail_date, l.report_date, o.cert AS other_cert, {pick}
        FROM last l
        JOIN bank_quarters f ON f.cert = l.cert AND f.report_date = l.report_date
        JOIN bank_quarters o ON o.report_date = l.report_date AND o.peer_group = f.peer_group
        JOIN banks b ON b.cert = o.cert AND b.status = 'active'
        QUALIFY row_number() OVER (PARTITION BY l.cert ORDER BY abs(f.score - o.score), o.cert) = 1
        ORDER BY l.fail_date""").df()


def build_game() -> dict:
    p = pairs()
    lower = p["f_equity_assets"] < p["o_equity_assets"]
    chosen = p["cert"].isin(ROUNDS)
    keys = ("equity_assets", "noncurrent_loans", "roa", "uninsured_share", "unrealized_loss_eq")
    row = p.set_index("cert")
    out = {"pairs": len(p), "less_equity_was_right": int(lower.sum()), "less_equity_was_right_in_rounds": int((lower & chosen).sum()),
           "rounds": [{"cert": c, "report_date": str(row.loc[c, "report_date"])[:10], "fail_date": str(row.loc[c, "fail_date"])[:10],
                       "failed": [float(row.loc[c, f"f_{k}"]) for k in keys],
                       "open": [float(row.loc[c, f"o_{k}"]) for k in keys]} for c in ROUNDS]}
    save("game.json", out)
    return out


def result_row(f: pd.DataFrame) -> str:
    """One square per failure in date order; the three banks known in advance are marked."""
    return "".join(f'<i class="{"hit" if r.caught else "miss"}{" known" if r.cert in CASES else ""}" '
                   f'title="{escape(bank_name(r.name))}, {r.fail_date[:4]}: {"caught" if r.caught else "missed"}"></i>'
                   for r in f.sort_values("fail_date").itertuples())


def site_values() -> dict[str, str]:
    links = load_config()["links"]
    game = json.loads((OUTPUTS / "game.json").read_text(encoding="utf-8"))
    f = pd.read_csv(OUTPUTS / "holdout_failures.csv")
    f = f[(f["horizon_quarters"] == 4) & (f["flag_rate"] == 0.05)]
    rounds = [{"when": f"{pd.Timestamp(r['report_date']):%B %Y}", "closed": f"{pd.Timestamp(r['fail_date']):%B %Y}",
               "failed": r["failed"], "open": r["open"], "story": ROUNDS[r["cert"]]} for r in game["rounds"]]
    return {
        "repo_url": links["repo"], "page_url": links["page"],
        "live_links": (f"**[Open the app]({links['app']})** · " if links["app"] else "")
        + f"**[Play the two-minute version]({links['page']})**",
        "app_link": f'<a class="go" href="{escape(links["app"])}">Look up your own bank</a>' if links["app"] else "",
        "row_score": result_row(f[f["method"] == "score"]), "row_eq": result_row(f[f["method"] == "equity_assets"]),
        "game_pairs": str(game["pairs"]), "game_eq": str(game["less_equity_was_right"]),
        "game_json": json.dumps({"rounds": rounds, "cushion": game["less_equity_was_right_in_rounds"]}).replace("</", "<\\/")}
