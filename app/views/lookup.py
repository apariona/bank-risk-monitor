import pandas as pd
import streamlit as st

import common as c

st.title("Bank Lookup")
start = st.query_params.get("cert", "")
left, right = st.columns([3, 2])
text = left.text_input("Bank name or FDIC certificate number", value=start or "JPMorgan Chase Bank",
                       placeholder="For example: Seacoast National Bank, or 24735")
hits = c.search(text)
if hits.empty:
    if text.strip():
        st.warning(f"No bank matches \"{text.strip()}\". Check the spelling, try fewer words, or use the FDIC "
                   "certificate number. This tool covers FDIC-insured banks that filed a report since 2005; it does "
                   "not cover credit unions, holding companies or foreign bank branches.")
    else:
        st.info("Enter a bank name or an FDIC certificate number.")
    st.stop()

shown = hits.head(50)
pick = right.selectbox(f"Matches ({len(hits):,})" if len(hits) <= 50 else f"Matches (first 50 of {len(hits):,})",
                       shown.index, format_func=lambda i: shown.loc[i, "label"])
bank = shown.loc[pick]
cert = int(bank["cert"])
h = c.history(cert)
quarters = list(h["report_date"][::-1])
st.header(bank["name"])
st.caption(f"{bank['city'].title()}, {bank['state']}  |  FDIC certificate {cert}  |  "
           f"{ {'active': 'Active', 'failed': 'Failed', 'closed': 'Inactive'}[bank['status']] }")
note = c.status_note(bank)
if note:
    st.info(note)

when = st.selectbox("Report date", quarters, format_func=c.quarter, key=f"q{cert}")
row = h[h["report_date"] == when].iloc[0]
group = c.PEERS[int(row["peer_group"])]
if pd.isna(row["score"]):
    st.warning("This bank has no score for this quarter because fewer than four of the five categories could be "
               "calculated. The ratios that are available are listed below.")
else:
    st.subheader(c.standing(row["peer_percentile"]))
    a, b_, d, e = st.columns(4)
    a.metric("Risk score (0 to 100)", f"{row['score']:.1f}", help="Average of the category scores. "
             "50 is typical for the peer group; higher means riskier than peers.")
    b_.metric("Riskier than", f"{row['peer_percentile']:.0f}% of peers")
    d.metric("Peer group", group, help=f"{int(row['peer_count']):,} banks of similar size this quarter")
    e.metric("Total assets", c.money(row["assets_k"]))
    if row["n_categories"] < 5:
        gone = ", ".join(v.lower() for k, v in c.CATEGORIES.items() if pd.isna(row[k]))
        st.caption(f"Score uses {int(row['n_categories'])} of 5 categories. Not available: {gone}.")

st.header("What drives the score")
st.caption("Category scores: average percentile among peers, where 100 is the riskiest position.")
c.show(c.category_bars(row), "cats")

med = c.peer_medians(when, row["peer_group"])
table = pd.DataFrame([{
    "Ratio": label, "This bank": c.ratio(row[k]), "Peer median": c.ratio(med.get(k)),
    "Risk percentile": None if pd.isna(row[f"p_{k}"]) else int(row[f"p_{k}"]),
} for k, (label, _) in c.METRICS.items()])
ranked = table.dropna(subset=["Risk percentile"]).sort_values("Risk percentile", ascending=False)
high = ranked[ranked["Risk percentile"] >= 75].head(3)
if len(high):
    st.markdown("**Furthest toward higher risk:** " + "; ".join(
        f"{r['Ratio'].lower() if not r['Ratio'].startswith('Tier') else r['Ratio']} "
        f"({r['This bank']} against a peer median of {r['Peer median']})" for _, r in high.iterrows()) + ".")
elif len(ranked):
    st.markdown("No ratio is in the riskiest quarter of the peer group.")
st.dataframe(table, hide_index=True, width="stretch", height=458, column_config={
    "Risk percentile": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d",
                                                       help="0 is the least risky position among peers, 100 the riskiest")})
with st.expander("What these ratios mean"):
    st.markdown("\n".join(f"- **{label}.** {meaning}" for label, meaning in c.METRICS.values()))
if (table["This bank"] == "Not available").any():
    st.caption("\"Not available\" means the bank did not report the item or lacks a full year of history. "
               "Missing values are never filled in.")

st.header("Trend")
t = c.by_quarter(h)
view = st.selectbox("Show", ["score", *c.METRICS], format_func=lambda k: "Risk score" if k == "score" else c.METRICS[k][0])
if view == "score":
    fig = c.lines([("Risk score", t["report_date"], t["score"], c.BLUE)], yrange=[0, 100])
    fig.add_hline(y=50, line_color=c.MUTED, line_width=1, line_dash="dot", annotation_text="Typical for peers",
                  annotation_position="bottom right", annotation_font=dict(size=11, color=c.MUTED))
    c.show(fig, "trend")
    st.caption("The score is relative. It can move because the bank changed or because its peers did.")
else:
    m = c.query("""SELECT b.report_date, m.peer_median FROM bank_quarters b JOIN peer_medians m
                   ON m.report_date = b.report_date AND m.peer_group = b.peer_group AND m.metric = ?
                   WHERE b.cert = ? ORDER BY 1""", [view, cert])
    m["report_date"] = pd.to_datetime(m["report_date"])
    m = c.by_quarter(m)
    y = t[view].replace(float("inf"), float("nan"))
    c.show(c.lines([("This bank", t["report_date"], y, c.BLUE),
                    ("Peer median", m["report_date"], m["peer_median"], c.GREY)], suffix="%"), "trend")
    st.caption(c.METRICS[view][1])
    if (t[view] == float("inf")).any():
        st.caption("Quarters with no positive capital are left blank because the ratio cannot be drawn.")
