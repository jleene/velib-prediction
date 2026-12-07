"""Feature table for one forecast horizon.

A row is a (station, target hour t) pair. The forecast is issued at t0 = t - H,
so every feature must be known at t0:
- recent state: fill rate at t0 and 1, 2, 3 hours before, short-term trends;
- same hour yesterday / last week (relative to the target), only if already observed at t0;
- climatology (station x weekday x hour), fitted on the training period only,
  at the target hour and at issue time, and how far the station is from it now;
- calendar of the target: hour, weekday, holidays, lockdown, curfew.

Requires tables `h` (src.data.load_hourly) and `clim` (src.baselines.fit_climatology).
"""
import numpy as np
import pandas as pd

from src.calendar_fr import calendar_features

FEATURES = [
    "fr_now", "fr_lag1", "fr_lag2", "fr_lag3", "delta1", "delta3",
    "bike_now", "fr_day_before", "fr_week_before",
    "clim_target", "clim_bike_target", "clim_now", "anomaly_now",
    "hour_sin", "hour_cos", "dow", "is_weekend",
    "is_holiday", "is_school_holiday", "is_lockdown", "curfew_hour", "after_curfew",
]


def build_dataset(con, horizon, start, end):
    """Features and targets (`y` fill rate, `has_bike`) for targets dated in [start, end]."""
    H = horizon
    # Same hour yesterday / last week is only usable if it is not in the future at t0.
    day_before = "d.fill_rate" if H <= 24 else "NULL"
    df = con.execute(f"""
        SELECT y.station_id, y.date, y.hour, y.dow,
               y.fill_rate AS y, y.has_bike,
               x.fill_rate AS fr_now,
               x1.fill_rate AS fr_lag1, x2.fill_rate AS fr_lag2, x3.fill_rate AS fr_lag3,
               x.fill_rate - x1.fill_rate AS delta1,
               x.fill_rate - x3.fill_rate AS delta3,
               x.has_bike AS bike_now,
               {day_before} AS fr_day_before,
               w.fill_rate AS fr_week_before,
               ct.fill_rate AS clim_target, ct.has_bike AS clim_bike_target,
               cn.fill_rate AS clim_now,
               x.fill_rate - cn.fill_rate AS anomaly_now
        FROM h y
        JOIN h x       ON x.station_id  = y.station_id AND x.t  = y.t - {H}
        LEFT JOIN h x1 ON x1.station_id = y.station_id AND x1.t = y.t - {H} - 1
        LEFT JOIN h x2 ON x2.station_id = y.station_id AND x2.t = y.t - {H} - 2
        LEFT JOIN h x3 ON x3.station_id = y.station_id AND x3.t = y.t - {H} - 3
        LEFT JOIN h d  ON d.station_id  = y.station_id AND d.t  = y.t - 24
        LEFT JOIN h w  ON w.station_id  = y.station_id AND w.t  = y.t - 168
        JOIN clim ct   ON ct.station_id = y.station_id AND ct.dow = y.dow AND ct.hour = y.hour
        LEFT JOIN clim cn ON cn.station_id = x.station_id AND cn.dow = x.dow AND cn.hour = x.hour
        WHERE y.date BETWEEN '{start}' AND '{end}'
    """).df()

    cal = calendar_features(df["date"].unique())
    df["date"] = pd.to_datetime(df["date"])
    df = df.merge(cal, on="date", how="left")
    df["hour_sin"] = np.sin(2 * np.pi * df["hour"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["hour"] / 24)
    df["is_weekend"] = df["dow"].isin([0, 6]).astype("int8")  # DuckDB: 0 = Sunday
    has_curfew = df["curfew_hour"] < 24
    df["after_curfew"] = (has_curfew & ((df["hour"] >= df["curfew_hour"]) | (df["hour"] < 6))).astype("int8")
    df[FEATURES] = df[FEATURES].astype("float32")
    return df
