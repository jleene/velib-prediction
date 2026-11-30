"""Metrics shared by baselines and models, aligned with pdv-bot's protocol.

Every forecast is scored on two things:
- the fill rate (regression): MAE;
- "is there at least one bike?" (binary): accuracy at 0.5 and Brier score.
"""
import numpy as np
import pandas as pd


def mae(y, y_hat):
    return float(np.mean(np.abs(np.asarray(y) - np.asarray(y_hat))))


def brier(outcome, p):
    """Mean squared error of a probability against a 0/1 outcome (lower is better)."""
    return float(np.mean((np.asarray(p, dtype=float) - np.asarray(outcome)) ** 2))


def accuracy(outcome, p, threshold=0.5):
    return float(np.mean((np.asarray(p) >= threshold) == np.asarray(outcome).astype(bool)))


def score(df, y="y", y_hat="y_hat", outcome="has_bike", p="p_bike"):
    """All metrics for one forecast. `df` holds one row per (station, target hour)."""
    return {
        "n": len(df),
        "mae": mae(df[y], df[y_hat]),
        "acc_bike": accuracy(df[outcome], df[p]),
        "brier_bike": brier(df[outcome], df[p]),
    }


def score_by(df, by, **cols):
    """Same metrics broken down by one or more columns (hour, station, ...)."""
    return df.groupby(by).apply(lambda g: pd.Series(score(g, **cols))).reset_index()
