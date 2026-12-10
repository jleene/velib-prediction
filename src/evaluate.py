"""Metrics shared by baselines and models.

Every forecast is scored on the fill rate with the mean absolute error (MAE).
"""
import numpy as np
import pandas as pd


def mae(y, y_hat):
    return float(np.mean(np.abs(np.asarray(y) - np.asarray(y_hat))))


def score(df, y="y", y_hat="y_hat"):
    """MAE of one forecast. `df` holds one row per (station, target hour)."""
    return {"n": len(df), "mae": mae(df[y], df[y_hat])}


def score_by(df, by, **cols):
    """Same metrics broken down by one or more columns (hour, station, ...)."""
    return df.groupby(by).apply(lambda g: pd.Series(score(g, **cols))).reset_index()
