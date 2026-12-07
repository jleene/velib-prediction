import pandas as pd
import pytest

from src.baselines import evaluate_baselines, forecasts, fit_climatology
from src.data import load_hourly


@pytest.fixture
def con(tmp_path):
    """Two stations over 9 days, fill rate = hour / 23, one missing hour."""
    rows = []
    for day in pd.date_range("2020-12-01", "2020-12-09"):
        for hour in range(24):
            for st in ["A", "B"]:
                rows.append({"station_id": st, "date": day.date(), "hour": hour,
                             "fill_rate": hour / 23, "has_velib": int(hour > 0),
                             "has_place": 1})
    df = pd.DataFrame(rows)
    df = df[~((df.station_id == "A") & (df.date == pd.Timestamp("2020-12-09").date()) & (df.hour == 5))]
    path = tmp_path / "h.parquet"
    df.to_parquet(path)
    return load_hourly(path=path)


def test_persistence_uses_value_h_hours_earlier(con):
    fit_climatology(con, "2020-12-08")
    df = forecasts(con, 3, "2020-12-09", "2020-12-09")
    row = df[(df.station_id == "B") & (df.hour == 10)].iloc[0]
    assert row.persistence == pytest.approx(7 / 23)
    assert row.yesterday == pytest.approx(10 / 23)  # same pattern every day


def test_persistence_crosses_midnight(con):
    fit_climatology(con, "2020-12-08")
    df = forecasts(con, 3, "2020-12-09", "2020-12-09")
    row = df[(df.station_id == "B") & (df.hour == 1)].iloc[0]
    assert row.persistence == pytest.approx(22 / 23)


def test_missing_issue_value_drops_target(con):
    fit_climatology(con, "2020-12-08")
    df = forecasts(con, 1, "2020-12-09", "2020-12-09")
    assert not ((df.station_id == "A") & (df.hour == 6)).any()


def test_yesterday_skipped_beyond_24h(con):
    fit_climatology(con, "2020-12-08")
    assert "yesterday" not in forecasts(con, 48, "2020-12-09", "2020-12-09")


def test_climatology_is_exact_on_periodic_data(con):
    res = evaluate_baselines(con, "2020-12-09", "2020-12-09", "2020-12-08", horizons=[3])
    clim = res[res.baseline == "climatology"].iloc[0]
    assert clim.mae == pytest.approx(0)
