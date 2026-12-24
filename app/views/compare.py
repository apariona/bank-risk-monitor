import pandas as pd
import streamlit as st

import common as c

st.title("Compare")
b = c.banks()
inactive = st.toggle("Include inactive and failed banks", value=False)
pool = b if inactive else b[b["status"] == "active"]
default = [i for i in pool.index if pool.loc[i, "cert"] in (628, 3510)]
picks = st.multiselect("Choose two or three banks", pool.index, default=default, max_selections=3,
                       format_func=lambda i: b.loc[i, "label"], placeholder="Type a bank name")
if len(picks) < 2:
    st.info("Choose at least two banks.")
    st.stop()

banks = [b.loc[i] for i in picks]
hist = [c.history(int(x["cert"])) for x in banks]
names = [x["name"] for x in banks]
if len(set(names)) < len(names):
    names = [f"{x['name']} ({x['cert']})" for x in banks]
common_dates = sorted(set.intersection(*(set(h["report_date"]) for h in hist)), reverse=True)
if not common_dates:
    st.warning("These banks never filed a report for the same quarter, so they cannot be compared.")
    st.stop()
when = st.selectbox("Report date", common_dates, format_func=c.quarter,
                    help="Only quarters in which every chosen bank filed a report")
rows = [h[h["report_date"] == when].iloc[0] for h in hist]
for x in banks:
    if x["status"] != "active":
        st.caption(f"{x['name']}: {c.status_note(x)}")

def score_text(r):
    return "Not scored" if pd.isna(r["score"]) else f"{r['score']:.1f}"

def rank_text(r):
    return "Not scored" if pd.isna(r["score"]) else f"{r['peer_percentile']:.0f}% of peers"

summary = {"Risk score (0 to 100)": [score_text(r) for r in rows],
           "Riskier than": [rank_text(r) for r in rows],
           "Compared with peers": [c.standing(r["peer_percentile"]) for r in rows],
           "Peer group": [c.PEERS[int(r["peer_group"])] for r in rows],
           "Total assets": [c.money(r["assets_k"]) for r in rows]}
st.dataframe(pd.DataFrame(summary, index=names).T, width="stretch")
if len({int(r["peer_group"]) for r in rows}) > 1:
    st.info("These banks are in different size groups. Scores show each bank's position among its own peers, so "
            "compare the ratios below as well as the scores.")

st.header("Risk score over time")
c.show(c.lines([(n, c.by_quarter(h)["report_date"], c.by_quarter(h)["score"], c.SERIES[i])
                for i, (n, h) in enumerate(zip(names, hist))], yrange=[0, 100]), "cmp")

st.header("Category scores")
st.caption("100 is the riskiest position among each bank's own peers.")
st.dataframe(pd.DataFrame({n: ["Not available" if pd.isna(r[k]) else f"{r[k]:.0f}" for k in c.CATEGORIES]
                           for n, r in zip(names, rows)}, index=list(c.CATEGORIES.values())), width="stretch")
st.header("Ratios")
st.dataframe(pd.DataFrame({n: [c.ratio(r[k]) for k in c.METRICS] for n, r in zip(names, rows)},
                          index=[v[0] for v in c.METRICS.values()]), width="stretch", height=458)
