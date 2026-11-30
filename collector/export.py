#!/usr/bin/env python3
"""Export completed days from the buffer to data/YYYY-MM-DD.parquet, then delete
them from the buffer. Also downloads station_information.json (dated copy).

Run once a night (cron). Days are split on Paris time.
Timestamps in the files are UTC.
"""
import gzip
import json
import sqlite3
from pathlib import Path

import pandas as pd

from collect import BUFFER, HERE, INFO_FILE, fetch

DATA = HERE / "data"
INFO = HERE / "info"
TZ = "Europe/Paris"


def to_final(g):
    """Final columns, compact dtypes, readable timestamps."""
    return pd.DataFrame({
        "station_id": g["station_id"].astype(str),
        "fetched_at": pd.to_datetime(g["ts"], unit="s", utc=True),
        "api_updated": pd.to_datetime(g["api_ts"], unit="s", utc=True),
        "bikes": g["bikes"].astype("int16"),
        "mechanical": g["mechanical"].astype("int16"),
        "ebike": g["ebike"].astype("int16"),
        "docks": g["docks"].astype("int16"),
        "is_installed": g["is_installed"].astype("int8"),
        "is_renting": g["is_renting"].astype("int8"),
        "is_returning": g["is_returning"].astype("int8"),
        "last_reported": pd.to_datetime(g["last_reported"], unit="s", utc=True),
    })


def export_days(buffer=BUFFER, data=DATA):
    data.mkdir(exist_ok=True)
    con = sqlite3.connect(buffer)
    cutoff = int(pd.Timestamp.now(tz=TZ).normalize().timestamp())  # midnight in Paris
    df = pd.read_sql("SELECT * FROM status WHERE ts < ?", con, params=(cutoff,))
    if df.empty:
        print("nothing to export")
        con.close()
        return
    df["day"] = (pd.to_datetime(df["ts"], unit="s", utc=True)
                 .dt.tz_convert(TZ).dt.strftime("%Y-%m-%d"))
    for day, g in df.groupby("day"):
        out = data / f"{day}.parquet"
        new = to_final(g.drop(columns="day"))
        if out.exists():  # export re-run: merge without duplicates
            new = pd.concat([pd.read_parquet(out), new]).drop_duplicates(
                ["fetched_at", "station_id"])
        new = new.sort_values(["station_id", "fetched_at"])  # better compression
        tmp = out.with_suffix(".tmp")
        new.to_parquet(tmp, compression="zstd", index=False)
        tmp.replace(out)
        print(f"{out.name}: {len(new)} rows, {out.stat().st_size / 1e6:.1f} MB")
    # only delete once every file is written
    con.execute("DELETE FROM status WHERE ts < ?", (cutoff,))
    con.commit()
    con.execute("VACUUM")
    con.close()


def save_info():
    """Dated copy of station_information.json (capacities, names, coordinates)."""
    INFO.mkdir(exist_ok=True)
    out = INFO / f"{pd.Timestamp.now(tz=TZ):%Y-%m-%d}.json.gz"
    if out.exists():
        return
    with gzip.open(out, "wt", encoding="utf-8") as f:
        json.dump(fetch(INFO_FILE), f)
    print(f"{out.name} saved")


if __name__ == "__main__":
    export_days()
    try:
        save_info()
    except Exception as e:
        print(f"station_information not downloaded: {e}")
