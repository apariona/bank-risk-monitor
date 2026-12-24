"""Data access, wording and chart styling shared by the pages."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

import duckdb
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from bankrisk.config import APP_DATA, OUTPUTS, load_config
from bankrisk.labels import CATEGORIES, METHODS, METRICS  # noqa: F401  (re-exported to pages)

BLUE, ORANGE, AQUA, GREY, INK, MUTED, GRID = (
    "#257de0", "#f47230", "#00b894", "#b9bec6", "#191919", "#666666", "#e8eaed")
SERIES = [BLUE, ORANGE, AQUA]
_method = load_config()["method"]
PEERS = {g["id"]: g["label"] for g in _method["peer_groups"]}
LAG_DAYS = _method["reporting_lag_days"]


def style() -> None:
    st.markdown("""<style>
      .block-container {max-width: 1080px; padding-top: 4.2rem; padding-bottom: 4rem;}
      .brand {font-size: .95rem; font-weight: 600; color: #1b64be; margin: 0 0 .15rem 0;}
      .notice {font-size: .875rem; color: #666; margin: 0;}
      h1 {font-size: 1.75rem !important; padding: .3rem 0 .2rem 0 !important;}
      h2 {font-size: 1.25rem !important; padding-top: 1.4rem !important;}
      h3 {font-size: 1.02rem !important;}
      [data-testid="stMetricValue"] {font-size: 1.55rem;}
      [data-testid="stMetricLabel"] {color: #666;}
      @media (max-width: 640px) {
        .block-container {padding-left: 1rem; padding-right: 1rem;}
        h1 {font-size: 1.4rem !important;}
      }
    </style>""", unsafe_allow_html=True)


# ---- data ------------------------------------------------------------------
def query(sql: str, params=None) -> pd.DataFrame:
    path = APP_DATA.as_posix()
    with duckdb.connect() as con:
        for name in ("bank_quarters", "banks", "peer_medians", "industry", "industry_totals"):
            con.execute(f"CREATE VIEW {name} AS SELECT * FROM '{path}/{name}.parquet'")
        return con.execute(sql, params or []).df()


@st.cache_data(show_spinner=False)
def banks() -> pd.DataFrame:
    df = query("SELECT * FROM banks ORDER BY status = 'active' DESC, assets_k DESC")
    df["label"] = df["name"] + ", " + df["city"].str.title() + " " + df["state"] + " (" + df["cert"].astype(str) + ")"
    return df


@st.cache_data(show_spinner=False, max_entries=200)
def history(cert: int) -> pd.DataFrame:
    df = query("SELECT * FROM bank_quarters WHERE cert = ? ORDER BY report_date", [cert])
    df["report_date"] = pd.to_datetime(df["report_date"])
    return df


@st.cache_data(show_spinner=False, max_entries=400)
def peer_medians(report_date, peer_group: int) -> dict:
    df = query("SELECT metric, peer_median FROM peer_medians WHERE report_date = CAST(? AS DATE) AND peer_group = ?",
               [str(pd.Timestamp(report_date).date()), int(peer_group)])
    return dict(zip(df["metric"], df["peer_median"]))


@st.cache_data(show_spinner=False)
def output(name: str):
    path = OUTPUTS / name
    return pd.read_csv(path) if name.endswith(".csv") else json.loads(path.read_text(encoding="utf-8"))


def search(text: str) -> pd.DataFrame:
    """Match an FDIC certificate number exactly, or every word of a name (current or past)."""
    b, text = banks(), text.strip()
    if not text:
        return b.iloc[0:0]
    if text.isdigit():
        return b[b["cert"] == int(text)]
    hay = (b["name"] + " " + b["names"] + " " + b["city"] + " " + b["state"]).str.lower()
    keep = pd.Series(True, index=b.index)
    for word in text.lower().replace(",", " ").split():
        keep &= hay.str.contains(word, regex=False)
    return b[keep]


# ---- wording ---------------------------------------------------------------
def quarter(d) -> str:
    d = pd.Timestamp(d)
    return f"Q{d.quarter} {d.year}"


def day(d) -> str:
    d = pd.Timestamp(d)
    return f"{d:%B} {d.day}, {d.year}"


def bank_name(raw: str) -> str:
    """FDIC failure records are in capitals; make them readable without mangling abbreviations."""
    keep = {"FSB", "NB", "FS&LA", "B&T", "NA"}
    small = {"OF", "AND", "THE"}
    words = [w if w in keep else w.lower() if w in small and i else w.title() for i, w in enumerate(raw.split())]
    return " ".join(words)


def money(thousands) -> str:
    v = float(thousands) * 1000
    for size, unit in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
        if abs(v) >= size:
            return f"${v / size:,.1f}{unit}"
    return f"${v:,.0f}"


def ratio(v) -> str:
    if v is None or pd.isna(v):
        return "Not available"
    if v == float("inf"):
        return "No positive capital"
    return f"{v:,.1f}%" if abs(v) >= 10 else f"{v:.2f}%"


def standing(p) -> str:
    if p is None or pd.isna(p):
        return "Not scored"
    if p >= 90:
        return "Much higher risk than peers"
    if p >= 75:
        return "Higher risk than peers"
    if p > 25:
        return "Similar risk to peers"
    return "Lower risk than peers"


def status_note(b) -> str | None:
    if b["status"] == "failed":
        late = ""
        if pd.Timestamp(b["last_report"]) + pd.Timedelta(days=LAG_DAYS) >= pd.Timestamp(b["fail_date"]):
            late = " That report would normally have become public only after the failure, so the backtest does not use it."
        return (f"This bank failed on {day(b['fail_date'])}. The figures below come from its past reports; "
                f"the last one is {quarter(b['last_report'])}.{late}")
    if b["status"] == "closed":
        when = f" on {day(b['end_date'])}" if pd.notna(b["end_date"]) else ""
        return (f"This bank is no longer active. Its charter ended{when} without an FDIC-recorded failure, usually "
                f"through a merger. Its last report is {quarter(b['last_report'])}.")
    return None


# ---- charts ----------------------------------------------------------------
def layout(fig: go.Figure, height: int, **kw) -> go.Figure:
    fig.update_layout(height=height, margin=dict(l=8, r=16, t=8, b=8), paper_bgcolor="white", plot_bgcolor="white",
                      font=dict(family="system-ui, sans-serif", size=13, color=INK), hoverlabel=dict(bgcolor="white"),
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, title=None), dragmode=False, **kw)
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=GRID, tickfont_color=MUTED, automargin=True, fixedrange=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=GRID, tickfont_color=MUTED, automargin=True, fixedrange=True)
    return fig


def show(fig: go.Figure, key: str) -> None:
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key=key)


def category_bars(row) -> go.Figure:
    names = list(CATEGORIES.values())[::-1]
    vals = [row[c] for c in list(CATEGORIES)[::-1]]
    text = ["Not available" if pd.isna(v) else f"{v:.0f}" for v in vals]
    fig = go.Figure(go.Bar(x=[0 if pd.isna(v) else v for v in vals], y=names, orientation="h", marker_color=BLUE,
                           marker_cornerradius=4, width=.5, text=text, textposition="outside", cliponaxis=False,
                           textfont_color=INK, hovertemplate="%{y}: %{text} of 100<extra></extra>"))
    fig.add_vline(x=50, line_color=MUTED, line_width=1, line_dash="dot")
    fig.add_annotation(x=50, y=1, yref="paper", yanchor="bottom", text="Peer midpoint", showarrow=False,
                       font=dict(size=11, color=MUTED))
    layout(fig, 250, showlegend=False)
    fig.update_layout(margin=dict(t=24, r=40))
    fig.update_xaxes(range=[0, 108], tickvals=[0, 25, 50, 75, 100])
    fig.update_yaxes(showgrid=False, tickfont_color=INK)
    return fig


def lines(series: list[tuple[str, pd.Series, pd.Series, str]], suffix="", height=300, yrange=None,
          dashes=None) -> go.Figure:
    """series: (name, x, y, colour). Gaps in the data stay gaps."""
    fig = go.Figure()
    for name, x, y, colour in series:
        fig.add_trace(go.Scatter(x=x, y=y, name=name, mode="lines", connectgaps=False,
                                 line=dict(color=colour, width=2, dash=(dashes or {}).get(name)),
                                 hovertemplate="%{y:.1f}" + suffix))
    layout(fig, height, hovermode="x unified", showlegend=len(series) > 1)
    fig.update_xaxes(hoverformat="%b %Y")
    fig.update_yaxes(ticksuffix=suffix, range=yrange)
    return fig


def by_quarter(df: pd.DataFrame) -> pd.DataFrame:
    """Reindex to every calendar quarter so that missing reports show as breaks in a line."""
    return df.set_index("report_date").asfreq("QE-DEC").reset_index()
