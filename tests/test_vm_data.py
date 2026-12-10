import gzip
import json

import pandas as pd
import pytest

from src.vm_data import load_snapshots, quality_report


@pytest.fixture
def con(tmp_path):
    """Two known stations + one unknown id, 3 snapshots; the 2nd uses long ids."""
    (tmp_path / "data").mkdir()
    (tmp_path / "info").mkdir()
    info = {"data": {"stations": [
        {"station_id": 111111111, "stationCode": "1001", "name": "A", "lat": 48.8, "lon": 2.3, "capacity": 20},
        {"station_id": 222222222, "stationCode": "1002", "name": "B", "lat": 48.9, "lon": 2.4, "capacity": 10},
    ]}}
    with gzip.open(tmp_path / "info" / "2026-11-23.json.gz", "wt") as f:
        json.dump(info, f)

    t0 = pd.Timestamp("2026-11-23 08:00", tz="UTC")
    rows = []
    for k, ids in enumerate([("1001", "1002"), ("111111111", "222222222"), ("1001", "1002")]):
        ts = t0 + pd.Timedelta(minutes=5 * k)
        rows += [
            dict(station_id=ids[0], fetched_at=ts, bikes=5, mechanical=3, ebike=2, docks=15),
            dict(station_id=ids[1], fetched_at=ts, bikes=4, mechanical=0, ebike=0, docks=4),
            dict(station_id="9999", fetched_at=ts, bikes=0, mechanical=0, ebike=0, docks=0),
        ]
    df = pd.DataFrame(rows).assign(
        api_updated=lambda d: d.fetched_at, last_reported=lambda d: d.fetched_at,
        is_installed=1, is_renting=1, is_returning=1)
    df.to_parquet(tmp_path / "data" / "2026-11-23.parquet")
    return load_snapshots(vm_dir=tmp_path)


def test_long_ids_mapped_and_unknown_dropped(con):
    ids = con.execute("SELECT DISTINCT station_id FROM snap ORDER BY 1").fetchall()
    assert ids == [("1001",), ("1002",)]
    assert con.execute("SELECT count(*) FROM snap").fetchone()[0] == 6


def test_missing_breakdown_set_to_null(con):
    row = con.execute("SELECT bikes, mechanical, ebike FROM snap WHERE station_id = '1002' LIMIT 1").fetchone()
    assert row == (4, None, None)


def test_fill_rate_uses_available_slots(con):
    fr = con.execute("SELECT fill_rate FROM snap WHERE station_id = '1002' LIMIT 1").fetchone()[0]
    assert fr == pytest.approx(0.5)


def test_report_counts_issues(con):
    rep = quality_report(con)
    raw = rep["raw_issues"].iloc[0]
    assert raw.snapshots_with_long_id == 1
    assert raw.rows_unknown_station == 3
    assert rep["clean_issues"].iloc[0].stations_never_in_service == 0
    assert rep["clean_issues"].iloc[0].share_slots_unavailable == pytest.approx(0.5)
