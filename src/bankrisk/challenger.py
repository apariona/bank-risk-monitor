"""Challenger: logistic regression on the same twelve peer percentiles as the main score.

It answers one question: would weights learned from past failures beat equal weights?
Inputs are percentiles / 100. A missing ratio enters as 0.5 (the peer midpoint) together
with a 1 in that ratio's "missing" column, so the gap is visible to the model rather than
silently filled.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression

from .backtest import add_quarters


def feature_frame(con, metrics: list[str]) -> pd.DataFrame:
    """Wide percentiles for every eligible bank-quarter in the panel."""
    cols = ", ".join(f"max(percentile) FILTER (metric = '{m}') / 100 AS {m}" for m in metrics)
    df = con.execute(f"""
        SELECT p.cert, p.report_date, p.as_of, p.fail_date, x.* EXCLUDE (cert, report_date)
        FROM panel p
        JOIN (SELECT cert, report_date, {cols} FROM metric_percentiles GROUP BY ALL) x
          USING (cert, report_date)
        ORDER BY p.report_date, p.cert""").df()
    for c in ("report_date", "as_of", "fail_date"):
        df[c] = pd.to_datetime(df[c])
    return df


def design(df: pd.DataFrame, metrics: list[str]) -> np.ndarray:
    x = df[metrics].astype(float)
    return np.hstack([x.fillna(0.5).to_numpy(), x.isna().to_numpy(dtype=float)])


def training_rows(df: pd.DataFrame, horizon: int, known_on) -> pd.DataFrame:
    """Rows whose outcome window had fully closed by `known_on`: no look-ahead."""
    t = df[add_quarters(df["as_of"], horizon) <= pd.Timestamp(known_on)].copy()
    t["y"] = (t["fail_date"].notna() & (add_quarters(t["as_of"], horizon) >= t["fail_date"])).astype(int)
    return t


def fit(train: pd.DataFrame, metrics: list[str], alpha: float) -> LogisticRegression:
    model = LogisticRegression(alpha=alpha, max_iter=2000)
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)  # a non-converged fit must not pass quietly
        model.fit(design(train, metrics), train["y"])
    return model


def predict(model, df: pd.DataFrame, metrics: list[str]) -> np.ndarray:
    return model.decision_function(design(df, metrics))


def walk_forward(df: pd.DataFrame, metrics: list[str], horizon: int, alpha: float,
                 first_asof, last_asof) -> pd.DataFrame:
    """Score each as-of year with a model fitted only on outcomes known at the start of it."""
    out = []
    span = df[(df["as_of"] >= pd.Timestamp(first_asof)) & (df["as_of"] <= pd.Timestamp(last_asof))]
    for year, block in span.groupby(span["as_of"].dt.year):
        train = training_rows(df, horizon, f"{year}-01-01")
        if train["y"].sum() == 0:
            raise RuntimeError(f"No known failures to learn from before {year}")
        model = fit(train, metrics, alpha)
        out.append(block[["cert", "report_date"]].assign(risk=predict(model, block, metrics)))
    return pd.concat(out, ignore_index=True)
