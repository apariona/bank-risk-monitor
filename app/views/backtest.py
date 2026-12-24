import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import common as c

dev, hold = c.output("backtest_development.json"), c.output("backtest_holdout.json")
fails, cases = c.output("holdout_failures.csv"), c.output("case_studies.csv")


def get(rows, method, h, r):
    return next(x for x in rows if x["method"] == method and x["horizon_quarters"] == h and x["flag_rate"] == r)


st.title("Backtest")
s, e = get(hold["results"], "score", 4, .05), get(hold["results"], "equity_assets", 4, .05)
sx = get(hold["recall_without_2023_case_studies"], "score", 4, .05)
ex = get(hold["recall_without_2023_case_studies"], "equity_assets", 4, .05)
ds, de = get(dev["results"], "score", 4, .05), get(dev["results"], "equity_assets", 4, .05)
st.markdown(
    f"**Main finding.** The peer score did not clearly beat one simple ratio. Flagging the riskiest 5% of banks, it "
    f"caught {s['caught']} of {s['failures']} failures since 2020 within the four quarters before they failed; ranking "
    f"by equity / assets alone caught {e['caught']}. Leaving out the three large 2023 failures, both caught "
    f"{sx['caught']} of {sx['failures']}"
    + ("" if sx["caught"] == ex["caught"] else f" and {ex['caught']}")
    + f". On the {ds['failures']} failures from 2007 to 2019 the simple ratio was better: {de['caught_share']:.0%} "
      f"caught against {ds['caught_share']:.0%}.")
st.markdown(f"**Most flags are false alarms.** Only {s['precision']:.1%} of the score's flags since 2020 were followed "
            "by a failure within four quarters. A flag is a reason to look closer, not a forecast.")

a, b = st.columns(2)
h = a.radio("Warning horizon", [4, 8], format_func=lambda x: f"{x} quarters", horizontal=True)
r = b.radio("Share of banks flagged", [.05, .10], format_func=lambda x: f"Riskiest {x:.0%}", horizontal=True)
model = f"logistic_{h}q"

st.header("Failures caught")
methods = [("Peer score", "score", c.BLUE), ("Equity / assets only", "equity_assets", c.ORANGE)]
fig = go.Figure()
periods = [("2007 to 2019 (development)", dev["results"]), ("2020 onward (holdout)", hold["results"])]
for label, key, colour in methods:
    got = [get(rows, key, h, r) for _, rows in periods]
    fig.add_trace(go.Bar(name=label, x=[p for p, _ in periods], y=[100 * g["caught_share"] for g in got],
                         marker_color=colour, marker_cornerradius=4, width=.28,
                         text=[f"{g['caught']} of {g['failures']}" for g in got], textposition="outside",
                         textfont=dict(color=c.INK, size=12), constraintext="none", cliponaxis=False, hovertemplate="%{x}<br>%{y:.0f}% caught (%{text})"))
c.layout(fig, 320, barmode="group", bargap=.35, bargroupgap=.08)
fig.update_yaxes(range=[0, 112], ticksuffix="%", tickvals=[0, 25, 50, 75, 100])
fig.update_xaxes(showgrid=False, tickfont_color=c.INK)
c.show(fig, "caught")
g = get(hold["results"], "score", h, r)
st.caption(f"A failure counts as caught if the bank was flagged at least once in the {h} quarters before it failed. The "
           f"holdout has only {g['failures']} failures, so its percentages are rough: the 95% interval for the score is "
           f"{g['caught_ci95'][0]:.0%} to {g['caught_ci95'][1]:.0%}.")


def results_table(rows, keys):
    out = []
    for label, key in keys:
        x = get(rows, key, h, r)
        warn = x["median_warning_months"]
        out.append({"Method": label, "Failures caught": f"{x['caught']} of {x['failures']} ({x['caught_share']:.0%})",
                    "Failing bank-quarters flagged": f"{x['bank_quarter_recall']:.0%}",
                    "Flags followed by failure": f"{x['precision']:.1%}", "False alarms": f"{x['false_alarms']:,}",
                    "Median warning": "None" if warn is None else f"{warn:.1f} months"})
    return pd.DataFrame(out)


two = [("Peer score", "score"), ("Equity / assets only", "equity_assets")]
st.subheader("Holdout: failures since 2020")
st.dataframe(results_table(hold["results"], [*two, ("Logistic regression", model)]), hide_index=True, width="stretch")
st.subheader("Development: failures from 2007 to 2019")
st.dataframe(results_table(dev["results"], two), hide_index=True, width="stretch")
st.caption("A false alarm is one bank flagged in one quarter that did not fail within the horizon, so one bank can count "
           "many times. The logistic regression was tested on later development years only and was not adopted; see "
           "Methodology.")

st.header("Every failure since 2020")
f = fails[(fails["horizon_quarters"] == h) & (fails["flag_rate"] == r)]
wide = f.pivot(index="cert", columns="method", values=["quarters_flagged", "quarters_scored"])
base = f[f["method"] == "score"].set_index("cert")
view = pd.DataFrame({
    "Bank": base["name"].map(c.bank_name), "Failed": pd.to_datetime(base["fail_date"]).dt.strftime("%Y-%m-%d"),
    "Assets": base["assets_at_failure_k"].map(c.money),
    "Flagged by score": [f"{a_:.0f} of {b_:.0f} quarters" for a_, b_ in zip(
        wide["quarters_flagged"]["score"].reindex(base.index), wide["quarters_scored"]["score"].reindex(base.index))],
    "Flagged by equity / assets": [f"{a_:.0f} of {b_:.0f} quarters" for a_, b_ in zip(
        wide["quarters_flagged"]["equity_assets"].reindex(base.index),
        wide["quarters_scored"]["equity_assets"].reindex(base.index))],
}).sort_values("Failed", ascending=False)
st.dataframe(view, hide_index=True, width="stretch", height=38 + 35 * len(view))
missed = base.loc[~base["caught"], "name"].map(c.bank_name).tolist()
if missed:
    st.markdown(f"**Missed by the score at these settings:** {', '.join(missed)}.")

st.header("Case studies: three large failures of 2023")
st.markdown("The metrics were chosen knowing what happened in 2023, so these cases are not a blind test.")
who = st.selectbox("Bank", list(dict.fromkeys(cases["bank"])))
x = cases[cases["bank"] == who]
sc, eq = (x[x["method"] == m].sort_values("as_of") for m in ("score", "equity_assets"))
fig = c.lines([("Peer score", sc["as_of"], sc["riskier_than_pct"], c.BLUE),
               ("Equity / assets only", eq["as_of"], eq["riskier_than_pct"], c.ORANGE)], suffix="%", yrange=[0, 104])
fig.update_traces(mode="lines+markers", marker_size=8)
fig.add_hline(y=95, line_color=c.MUTED, line_width=1, line_dash="dot", annotation_text="Riskiest 5%",
              annotation_position="bottom left", annotation_font=dict(size=11, color=c.MUTED))
c.show(fig, "case")
n5 = int(sc["flagged_5pct"].sum())
last = sc.iloc[-1]
st.markdown(f"{who} failed on {c.day(last['fail_date'])}. The score placed it in the riskiest 5% of all banks in {n5} of "
            f"the {len(sc)} quarters before that. On the last report available ({c.quarter(last['report_date'])}, public "
            f"from {c.day(last['as_of'])}) it ranked riskier than {last['riskier_than_pct']:.0f}% of banks and was "
            f"{'in' if last['flagged_5pct'] else 'not in'} the riskiest 5%.")
num = {"score": "Score", "riskier_than_pct": "Riskier than % of banks", "capital": "Capital", "liquidity": "Liquidity",
       "rate": "Interest rate", "credit": "Credit", "earnings": "Earnings and growth"}
tbl = sc.assign(Quarter=sc["report_date"].map(c.quarter), Public=sc["as_of"].str[:10],
                **{"Riskiest 5%": sc["flagged_5pct"].map({True: "Yes", False: "No"}),
                   "Riskiest 10%": sc["flagged_10pct"].map({True: "Yes", False: "No"})})
st.dataframe(tbl[["Quarter", "Public", *num, "Riskiest 5%", "Riskiest 10%"]].rename(columns=num).round(1),
             hide_index=True, width="stretch")

st.header("Limits of this test")
st.markdown(f"""
- **Not fully blind.** The ratios, such as unrealized securities losses, were chosen after the 2023 failures.
- **Few recent failures.** {s['failures']} since 2020. A difference of three banks can be chance.
- **Amended reports.** The FDIC data holds the latest version of each report. Some figures were corrected after the date
  the test assumes they were known.
- **One crisis dominates.** Most development failures came from 2008 to 2012 and share the same causes.
- **Caught at least once is generous.** A bank gets several chances to be flagged. The share of failing bank-quarters
  flagged is the stricter measure.
- **Outcomes run through {c.day(hold['period']['failures_through'])}.** False alarms are counted only where the full
  window has passed.
""")
