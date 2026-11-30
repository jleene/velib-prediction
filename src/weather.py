"""Hourly weather in Paris from the Open-Meteo archive (free, no API key).

One point (city centre) is enough: Vélib covers ~15 km and rain fronts are wider
than that. Hours are local Paris time, like `hour` in the Vélib history.

Usage:  python -m src.weather          # downloads and caches the 2020-21 period
"""
import json
import urllib.parse
import urllib.request

import pandas as pd

from src import config

URL = "https://archive-api.open-meteo.com/v1/archive"
PARIS = {"latitude": 48.8566, "longitude": 2.3522}
VARIABLES = {
    "temperature_2m": "temp_c",
    "precipitation": "rain_mm",
    "wind_speed_10m": "wind_kmh",
    "cloud_cover": "cloud_pct",
}
CACHE = config.DATA_DIR / "weather_paris.parquet"


def fetch(start, end):
    query = urllib.parse.urlencode({
        **PARIS, "start_date": start, "end_date": end,
        "hourly": ",".join(VARIABLES), "timezone": "Europe/Paris",
    })
    req = urllib.request.Request(f"{URL}?{query}", headers={"User-Agent": "velib-forecast"})
    with urllib.request.urlopen(req, timeout=60) as r:
        hourly = json.load(r)["hourly"]
    ts = pd.to_datetime(pd.Series(hourly["time"]))
    df = pd.DataFrame({"date": ts.dt.normalize(), "hour": ts.dt.hour})
    for api_name, name in VARIABLES.items():
        df[name] = pd.to_numeric(pd.Series(hourly[api_name]), errors="coerce").astype("float32")
    # DST day in spring: the API repeats an hour; keep one row per (date, hour).
    return df.drop_duplicates(["date", "hour"]).reset_index(drop=True)


def load_weather(start="2020-11-19", end=config.PERIOD_END, cache=CACHE):
    """Cached weather table. Starts a week before the period so lags are available."""
    if cache.exists():
        return pd.read_parquet(cache)
    df = fetch(start, end)
    cache.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(cache, index=False)
    return df


if __name__ == "__main__":
    w = load_weather()
    print(w.describe().round(2).to_markdown())
