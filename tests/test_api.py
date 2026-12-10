import json

import pytest
from fastapi.testclient import TestClient

from src import api
from src.live_model import LiveModel

INFO = {"data": {"stations": [
    {"station_id": 111, "stationCode": "1001", "name": "A", "lat": 48.8, "lon": 2.3, "capacity": 20},
    {"station_id": 222, "stationCode": "1002", "name": "B", "lat": 48.9, "lon": 2.4, "capacity": 10},
]}}
STATUS = {"lastUpdatedOther": 1764583200, "data": {"stations": [  # 2025-12-01 10:00 UTC, a Monday
    {"stationCode": "1001", "station_id": 111, "num_bikes_available": 5,
     "num_bikes_available_types": [{"mechanical": 3}, {"ebike": 2}],
     "num_docks_available": 15, "is_installed": 1, "is_renting": 1, "is_returning": 1},
    {"station_id": 222, "num_bikes_available": 0, "num_bikes_available_types": [],
     "num_docks_available": 10, "is_installed": 1, "is_renting": 0, "is_returning": 1},
]}}


@pytest.fixture
def client(tmp_path, monkeypatch):
    path = tmp_path / "model.json"
    path.write_text(json.dumps({
        "kind": "persistence-climatology",
        "weights": {"15": {"form": "blend", "w": 1.0}, "1440": {"form": "anomaly", "w": 0.0}},
        "clim": {"1001|0|11": 0.5, "1001|0|12": 0.5},  # 11:00 / 12:00 Paris on weekdays
    }))
    monkeypatch.setattr(api, "_model", LiveModel(path))
    monkeypatch.setattr(api, "fetch", lambda name: INFO if "information" in name else STATUS)
    return TestClient(api.app)


def test_stations_maps_long_ids(client):
    st = {s["id"]: s for s in client.get("/stations").json()["stations"]}
    assert set(st) == {"1001", "1002"}
    assert st["1001"]["fill_rate"] == 0.25
    assert st["1002"]["in_service"] is False


def test_forecast_uses_model(client):
    body = client.get("/stations/1001").json()
    fc = {f["horizon_min"]: f for f in body["forecast"]}
    assert fc[15]["fill_rate"] == pytest.approx(0.25)  # persistence
    assert fc[1440]["fill_rate"] == pytest.approx(0.5)  # climatology, same hour tomorrow
    assert fc[1440]["bikes"] == 10 and fc[1440]["docks"] == 10


def test_out_of_service_has_no_forecast(client):
    assert client.get("/stations/1002").json()["forecast"] == []


def test_unknown_station_404(client):
    assert client.get("/stations/9999").status_code == 404
