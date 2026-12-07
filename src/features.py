"""Feature table for one forecast horizon.

A row is a (station, target hour t) pair. The forecast is issued at t0 = t - H,
so every feature must be known at t0:
- recent state: fill rate at t0 and 1, 2, 3 hours before, short-term trends;
- same hour yesterday / last week (relative to the target), only if already observed at t0;
- climatology (station x weekday x hour), fitted on the training period only,
  at the target hour and at issue time, and how far the station is from it now;
- calendar of the target: hour, weekday, holidays, lockdown, curfew;
- weather (optional): rain now and over the last 3 hours at t0, and the weather at
  the target hour. Target-hour weather uses observed values as a stand-in for a
  forecast, so it is slightly optimistic at long horizons (see docs/results).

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
WEATHER_FEATURES = ["rain_now", "rain_last3h", "temp_now",
                    "rain_target", "temp_target", "wind_target", "cloud_target"]


def _weather_table(weather):
    """Weather indexed like `h`: integer hour index t, plus 3-hour rain sum."""
    w = weather.sort_values(["date", "hour"]).copy()
    w["t"] = ((pd.to_datetime(w["date"]) - pd.Timestamp("2020-01-01")) // pd.Timedelta(hours=1)
              + w["hour"]).astype("int32")
    w["rain_last3h"] = w["rain_mm"].rolling(3, min_periods=1).sum()
    return w[["t", "temp_c", "rain_mm", "wind_kmh", "cloud_pct", "rain_last3h"]]


def build_dataset(con, horizon, start, end, weather=None):
    """Features and targets (`y` fill rate, `has_bike`) for targets dated in [start, end].

    With `weather` (src.weather.load_weather()), WEATHER_FEATURES are added.
    """
    H = horizon
    if weather is not None:
        con.register("weather_df", _weather_table(weather))
        con.execute("CREATE OR REPLACE TABLE wx AS SELECT * FROM weather_df")
    wx_cols = """,
               wn.rain_mm AS rain_now, wn.rain_last3h, wn.temp_c AS temp_now,
               wt.rain_mm AS rain_target, wt.temp_c AS temp_target,
               wt.wind_kmh AS wind_target, wt.cloud_pct AS cloud_target""" if weather is not None else ""
    wx_joins = f"""
        LEFT JOIN wx wn ON wn.t = y.t - {H}
        LEFT JOIN wx wt ON wt.t = y.t""" if weather is not None else ""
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
               x.fill_rate - cn.fill_rate AS anomaly_now{wx_cols}
        FROM h y
        JOIN h x       ON x.station_id  = y.station_id AND x.t  = y.t - {H}
        LEFT JOIN h x1 ON x1.station_id = y.station_id AND x1.t = y.t - {H} - 1
        LEFT JOIN h x2 ON x2.station_id = y.station_id AND x2.t = y.t - {H} - 2
        LEFT JOIN h x3 ON x3.station_id = y.station_id AND x3.t = y.t - {H} - 3
        LEFT JOIN h d  ON d.station_id  = y.station_id AND d.t  = y.t - 24
        LEFT JOIN h w  ON w.station_id  = y.station_id AND w.t  = y.t - 168
        JOIN clim ct   ON ct.station_id = y.station_id AND ct.dow = y.dow AND ct.hour = y.hour
        LEFT JOIN clim cn ON cn.station_id = x.station_id AND cn.dow = x.dow AND cn.hour = x.hour{wx_joins}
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
    feats = FEATURES + (WEATHER_FEATURES if weather is not None else [])
    df[feats] = df[feats].astype("float32")
    return df
