import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import common as c

tot = c.query("SELECT * FROM industry_totals ORDER BY report_date")
tot["report_date"] = pd.to_datetime(tot["report_date"])
now = tot.iloc[-1]
year_ago = tot[tot["report_date"] == now["report_date"] - pd.DateOffset(years=1) + pd.offsets.MonthEnd(0)].iloc[0]
tot["securities_loss_b"] = tot["htm_loss_b"] + tot["afs_loss_b"]
now = tot.iloc[-1]
peak = tot.loc[tot["securities_loss_b"].idxmax()]

st.title("Industry")
st.caption(f"All FDIC-insured banks in this dataset, as of {c.quarter(now['report_date'])}.")
a, b, d, e = st.columns(4)
a.metric("Insured banks", f"{now['banks']:,.0f}", f"{now['banks'] - year_ago['banks']:+,.0f} in one year", delta_color="off")
b.metric("Total assets", f"${now['assets_t']:.1f}T")
d.metric("Unrealized securities losses", f"${now['securities_loss_b']:,.0f}B",
         help="Held-to-maturity and available-for-sale securities, before tax, net of gains")
e.metric("Failures, last four quarters", f"{tot['failures'].tail(4).sum():.0f}")

st.header("How a ratio has moved")
left, right = st.columns(2)
metric = left.selectbox("Ratio", list(c.METRICS), index=list(c.METRICS).index("uninsured_share"),
                        format_func=lambda k: c.METRICS[k][0])
group = right.selectbox("Banks", [0, *c.PEERS], format_func=lambda g: "All sizes" if g == 0 else c.PEERS[g])
x = c.query("SELECT * FROM industry WHERE metric = ? AND peer_group = ? ORDER BY report_date", [metric, group])
x["report_date"] = pd.to_datetime(x["report_date"])
fig = go.Figure()
fig.add_trace(go.Scatter(x=x["report_date"], y=x["p75"], mode="lines", line_width=0, showlegend=False,
                         name="Upper quarter starts at", hovertemplate="%{y:.1f}%"))
fig.add_trace(go.Scatter(x=x["report_date"], y=x["p25"], mode="lines", line_width=0, fill="tonexty",
                         fillcolor="rgba(37,125,224,.16)", name="Middle half of banks", hovertemplate="from %{y:.1f}%"))
fig.add_trace(go.Scatter(x=x["report_date"], y=x["p50"], mode="lines", line=dict(color=c.BLUE, width=2),
                         name="Median bank", hovertemplate="%{y:.1f}%"))
c.layout(fig, 330, hovermode="x unified")
fig.update_xaxes(hoverformat="%b %Y")
fig.update_yaxes(ticksuffix="%")
c.show(fig, "ratio")
st.caption(c.METRICS[metric][1])
if metric == "uninsured_share":
    st.caption("Two breaks come from insurance rules, not from depositors. The limit rose from \\$100,000 to \\$250,000 in "
               "October 2008, and the ratio in this data drops in the third quarter of 2009. Some business accounts also "
               "had unlimited coverage in 2011 and 2012, which ended in 2013.")
if metric == "unrealized_loss_eq":
    st.caption("Savings institutions are missing before 2012.")

st.header("Unrealized securities losses")
s = tot[tot["report_date"] >= "2012-03-31"]
fig = c.lines([("Held to maturity", s["report_date"], s["htm_loss_b"], c.BLUE),
                ("Available for sale", s["report_date"], s["afs_loss_b"], c.ORANGE)], suffix="B", height=300)
fig.update_yaxes(tickprefix="$")
c.show(fig, "loss")
st.caption(f"Billions of dollars, before tax. Below zero is a net gain. The combined total was highest in "
           f"{c.quarter(peak['report_date'])}, at ${peak['securities_loss_b']:,.0f} billion. Totals start in 2012, when "
           "savings institutions began reporting fair values.")

st.header("Bank failures")
yearly = tot.assign(year=tot["report_date"].dt.year).groupby("year")["failures"].sum()
fig = go.Figure(go.Bar(x=yearly.index, y=yearly, marker_color=c.BLUE, marker_cornerradius=4, text=yearly,
                       textposition="outside", textfont=dict(color=c.INK, size=11), cliponaxis=False,
                       hovertemplate="%{x}: %{y} failures<extra></extra>"))
c.layout(fig, 280, showlegend=False, bargap=.35)
fig.update_xaxes(showgrid=False, dtick=5)
fig.update_yaxes(range=[0, yearly.max() * 1.14])
c.show(fig, "fail")
st.caption(f"FDIC failure records through {c.day(now['report_date'])}. Assistance to banks that stayed open is excluded.")
