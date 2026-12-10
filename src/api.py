"""HTTP API for the mobile app: live station state + forecasts.

Live state comes straight from the Vélib open-data feed (cached for 60 s), the
forecast from the model fitted by `python -m src.live_model`.

Usage:  uvicorn src.api:app --host 0.0.0.0 --port 8000
Endpoints:
    GET /health
    GET /stations                 all stations with their current state
    GET /stations/{station_id}    one station, its current state and forecast
"""
import gzip
import json
import time
import urllib.request

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from src.live_model import MODEL_PATH, LiveModel

BASE = "https://velib-metropole-opendata.smovengo.cloud/opendata/Velib_Metropole"
CACHE_S = 60

app = FastAPI(title="Vélib forecast API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"])

_cache = {}
_model = None


def fetch(name):
    """GET one open-data file, cached for CACHE_S seconds."""
    hit = _cache.get(name)
    if hit and time.time() - hit[0] < CACHE_S:
        return hit[1]
    req = urllib.request.Request(f"{BASE}/{name}",
                                 headers={"User-Agent": "velib-forecast", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=20) as r:
        body = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            body = gzip.decompress(body)
    data = json.loads(body)
    _cache[name] = (time.time(), data)
    return data


def model():
    global _model
    if _model is None:
        _model = LiveModel(MODEL_PATH)
    return _model


def stations_now():
    """Current state per station code, joined with name, position and capacity."""
    info = fetch("station_information.json")["data"]["stations"]
    status = fetch("station_status.json")
    long_to_code = {str(s["station_id"]): str(s["stationCode"]) for s in info}
    meta = {str(s["stationCode"]): s for s in info}
    updated = pd.Timestamp(status.get("lastUpdatedOther") or status["last_updated"], unit="s", tz="UTC")
    out = {}
    for s in status["data"]["stations"]:
        code = str(s.get("stationCode") or long_to_code.get(str(s["station_id"]), s["station_id"]))
        m = meta.get(code)
        if m is None:
            continue
        types = {k: v for d in s.get("num_bikes_available_types", []) for k, v in d.items()}
        bikes, docks = s["num_bikes_available"], s["num_docks_available"]
        out[code] = {
            "id": code,
            "name": m["name"],
            "lat": m["lat"],
            "lon": m["lon"],
            "capacity": m["capacity"],
            "bikes": bikes,
            "mechanical": types.get("mechanical"),
            "ebike": types.get("ebike"),
            "docks": docks,
            "in_service": bool(s["is_installed"]) and bool(s["is_renting"]),
            "fill_rate": bikes / (bikes + docks) if bikes + docks else None,
        }
    return out, updated


@app.get("/health")
def health():
    return {"ok": True, "model": MODEL_PATH.exists()}


@app.get("/stations")
def list_stations():
    st, updated = stations_now()
    return {"updated_at": updated.isoformat(), "stations": list(st.values())}


@app.get("/stations/{station_id}")
def station(station_id: str):
    st, updated = stations_now()
    s = st.get(station_id)
    if s is None:
        raise HTTPException(404, f"unknown station {station_id}")
    forecast = []
    if s["in_service"] and s["fill_rate"] is not None:
        slots = s["bikes"] + s["docks"]
        for f in model().forecast(station_id, s["fill_rate"], updated):
            forecast.append({**f,
                             "bikes": round(f["fill_rate"] * slots),
                             "docks": slots - round(f["fill_rate"] * slots)})
    return {"updated_at": updated.isoformat(), "station": s, "forecast": forecast}
