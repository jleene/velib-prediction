"""Compare LightGBM with PasDeVélib's forecast on the same test rows.

PasDeVélib (pasdevelib.app) forecasts each station for a whole day ahead from
"analog days": the past days closest to the target day in weekday, holidays,
season and weather, averaged per station and hour. Its code (pdv-bot,
`pasdevelib/predict.py`, version 4) is not part of this repo and is no longer
public; point PDV_BOT_DIR at a local checkout to run the replay.

The replay follows what pdv-bot's daily `forecast.py` does in production:
- same history file and period as here, with only the days strictly before the
  target day, like pdv-bot's own `eval/backtest.py`;
- its calendar (`calendar_feats.build_calendar`) and daily weather
  (`weather.fetch_archive` + `aggregate_daily_weather`), weather being observed;
- its default `AnalogConfig`, spatial layer on (stations within 400 m);
- "today" set to the target day, so analog days are weighted by age as in production.

The 2020-21 history names stations by their name, so coordinates are matched by
name from the VM's station_information copies.

Usage:
    PDV_BOT_DIR=/path/to/pdv-bot python -m src.compare_pasdevelib replay   # ~25 min
    python -m src.compare_pasdevelib score       # needs python -m src.train first
"""
import argparse
import datetime as dt
import gzip
import json
import os
import sys
import time

import pandas as pd

from src import config
from src.evaluate import mae

PREDICTIONS = config.DATA_DIR / "predictions"
PDV_FILE = PREDICTIONS / "pasdevelib_test.parquet"
RESULTS = config.ROOT / "docs" / "results"


def station_coords(station_ids, vm_dir=config.VM_DIR):
    """(station_id, lat, lon) for the stations whose name is known on the VM."""
    files = sorted((vm_dir / "info").glob("*.json.gz"))
    if not files:
        raise FileNotFoundError(f"no station information in {vm_dir / 'info'}")
    with gzip.open(files[0], "rt", encoding="utf-8") as fh:
        stations = json.load(fh)["data"]["stations"]
    by_name = {s["name"].strip().lower(): (s["lat"], s["lon"]) for s in stations}
    rows = [{"station_id": sid, "lat": by_name[k][0], "lon": by_name[k][1]}
            for sid in station_ids if (k := sid.strip().lower()) in by_name]
    coords = pd.DataFrame(rows)
    return coords[coords.lat.between(48.7, 49.1) & coords.lon.between(2.1, 2.6)]


def replay():
    sys.path.insert(0, os.environ["PDV_BOT_DIR"])
    from pasdevelib import calendar_feats, predict, weather

    h = pd.read_parquet(config.HOURLY_HISTORY)
    h["date"] = h["date"].astype(str)
    h["station_id"] = h["station_id"].astype(str)
    h = h[(h.date >= config.PERIOD_START) & (h.date <= config.TEST_END)]

    start, end = dt.date.fromisoformat(config.PERIOD_START), dt.date.fromisoformat(config.TEST_END)
    cal = calendar_feats.build_calendar(start, end)
    cal["date"] = cal["date"].astype(str)
    wd = calendar_feats.aggregate_daily_weather(weather.fetch_archive(start, end))
    coords = station_coords(h.station_id.unique())
    print(f"{len(coords)} of {h.station_id.nunique()} stations located")

    # Neighbours don't depend on the day: compute them once per station.
    find, cache = predict.find_spatial_neighbors, {}

    def cached_neighbors(sid, c, radius_m=400.0, max_k=5):
        if sid not in cache:
            cache[sid] = find(sid, c, radius_m, max_k)
        return cache[sid]

    predict.find_spatial_neighbors = cached_neighbors

    # predict.py weights analog days by age relative to dt.date.today().
    class Day(dt.date):
        current = None

        @classmethod
        def today(cls):
            return cls.current

    predict.dt = type("dt", (), {"date": Day, "timedelta": dt.timedelta})

    out = []
    for d in pd.date_range(config.TEST_START, config.TEST_END).date:
        t0, ds = time.time(), d.isoformat()
        Day.current = d
        target = calendar_feats.enrich_derived_features(
            cal[cal.date == ds].merge(wd, on="date", how="left")).iloc[0]
        p = predict.predict_day_with_quantiles(
            target_date=d, target_features=target,
            calendar_df=cal[cal.date < ds], hourly_history=h[h.date < ds],
            weather_daily=wd[wd.date < ds], stations_coords=coords)
        p["date"] = ds
        out.append(p[["station_id", "date", "hour", "p50_fill", "proba_velib", "analog_dates"]])
        print(f"{ds}: {len(p)} rows, {p.analog_level.iloc[0]}, {time.time() - t0:.0f} s", flush=True)
    PREDICTIONS.mkdir(parents=True, exist_ok=True)
    pd.concat(out).to_parquet(PDV_FILE, index=False)
    print(f"saved {PDV_FILE}")


def score():
    pdv = pd.read_parquet(PDV_FILE, columns=["station_id", "date", "hour", "p50_fill"])
    pdv = pdv.astype({"station_id": str, "date": str, "hour": int})
    rows = []
    for H in config.HORIZONS:
        ours = pd.read_parquet(PREDICTIONS / f"test_{H}h.parquet")
        ours = ours.astype({"station_id": str, "date": str, "hour": int})
        j = ours.merge(pdv, on=["station_id", "date", "hour"])   # rows both models scored
        rows.append({"horizon_h": H, "n": len(j),
                     "lightgbm": mae(j.y, j.y_hat), "pasdevelib": mae(j.y, j.p50_fill),
                     "persistence": mae(j.y, j.fr_now), "climatology": mae(j.y, j.clim_target)})
    res = pd.DataFrame(rows)
    res["gain_vs_pasdevelib"] = [f"{(1 - a / b) * 100:.1f} %" for a, b in zip(res.lightgbm, res.pasdevelib)]
    table = res.round(4).to_markdown(index=False)
    print(table)
    return table


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["replay", "score"])
    {"replay": replay, "score": score}[ap.parse_args().step]()
