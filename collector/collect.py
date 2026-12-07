#!/usr/bin/env python3
"""Snapshot the state of all Vélib stations and append it to a SQLite buffer (buffer.db).

Run every 5 minutes (cron). The buffer is flushed every night by export.py,
which writes one parquet file per day into data/.
"""
import gzip
import json
import sqlite3
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUFFER = HERE / "buffer.db"
# Servers tried in order
BASES = [
    "https://velib-metropole-opendata.smovengo.cloud/opendata/Velib_Metropole",
    "https://velib-metropole-opendata.smoove.pro/opendata/Velib_Metropole",
]
STATUS_FILE = "station_status.json"
INFO_FILE = "station_information.json"
UA = "velib-perso-collector/0.2"


def fetch(path, retries=3):
    """GET a file from the API. Tries each server in BASES, 3 times each
    (waiting 1 s, 2 s, 4 s). Returns the decoded JSON."""
    for base in BASES:
        url = f"{base}/{path}"
        for i in range(retries):
            try:
                req = urllib.request.Request(
                    url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"}
                )
                with urllib.request.urlopen(req, timeout=30) as r:
                    body = r.read()
                    if r.headers.get("Content-Encoding") == "gzip":
                        body = gzip.decompress(body)
                    return json.loads(body)
            except Exception as e:
                print(f"{url} attempt {i + 1}/{retries} failed: {e}", file=sys.stderr)
                time.sleep(2 ** i)
    raise RuntimeError(f"API unreachable: {path}")


def parse(raw, ts):
    """One row per station. ts = snapshot time (Unix seconds, UTC)."""
    api_ts = raw.get("lastUpdatedOther") or raw.get("last_updated")
    rows = []
    for s in raw["data"]["stations"]:
        t = {k: v for d in s.get("num_bikes_available_types", []) for k, v in d.items()}
        rows.append((
            ts,
            api_ts,
            str(s.get("stationCode") or s["station_id"]),
            s["num_bikes_available"],
            t.get("mechanical", 0),
            t.get("ebike", 0),
            s["num_docks_available"],
            int(bool(s["is_installed"])),
            int(bool(s["is_renting"])),
            int(bool(s["is_returning"])),
            s.get("last_reported"),
        ))
    return rows


def save(rows, db=BUFFER):
    con = sqlite3.connect(db)
    con.execute("""CREATE TABLE IF NOT EXISTS status (
        ts INTEGER, api_ts INTEGER, station_id TEXT,
        bikes INTEGER, mechanical INTEGER, ebike INTEGER, docks INTEGER,
        is_installed INTEGER, is_renting INTEGER, is_returning INTEGER,
        last_reported INTEGER)""")
    con.execute("CREATE INDEX IF NOT EXISTS idx_ts ON status(ts)")
    con.executemany("INSERT INTO status VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
    con.commit()
    con.close()


if __name__ == "__main__":
    ts = int(time.time())
    rows = parse(fetch(STATUS_FILE), ts)
    save(rows)
    print(f"{ts} {len(rows)} stations saved")
