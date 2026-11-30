import pandas as pd
import pytest

from src.baselines import fit_climatology
from src.calendar_fr import calendar_features
from src.data import load_hourly
from src.features import FEATURES, build_dataset


@pytest.fixture
def con(tmp_path):
    """One station over 10 days, fill rate = hour / 23 + day / 100."""
    rows = []
    for i, day in enumerate(pd.date_range("2021-01-10", "2021-01-19")):
        for hour in range(24):
            rows.append({"station_id": "A", "date": day.date(), "hour": hour,
                         "fill_rate": hour / 23 * 0.5 + i / 100, "has_velib": 1, "has_place": 1})
    path = tmp_path / "h.parquet"
    pd.DataFrame(rows).to_parquet(path)
    con = load_hourly(path=path)
    fit_climatology(con, "2021-01-18")
    return con


def value(i, hour):
    return hour / 23 * 0.5 + i / 100


def test_features_only_use_the_past(con):
    df = build_dataset(con, 3, "2021-01-19", "2021-01-19")
    row = df[df.hour == 12].iloc[0]
    assert row.y == pytest.approx(value(9, 12))
    assert row.fr_now == pytest.approx(value(9, 9))
    assert row.fr_lag1 == pytest.approx(value(9, 8))
    assert row.fr_day_before == pytest.approx(value(8, 12))
    assert row.fr_week_before == pytest.approx(value(2, 12))


def test_day_before_dropped_beyond_24h(con):
    df = build_dataset(con, 48, "2021-01-19", "2021-01-19")
    assert df.fr_day_before.isna().all()


def test_feature_columns_present_and_numeric(con):
    df = build_dataset(con, 1, "2021-01-19", "2021-01-19")
    assert list(df[FEATURES].dtypes.unique()) == ["float32"]


def test_curfew_flags():
    cal = calendar_features(pd.to_datetime(["2020-12-01", "2020-12-20", "2021-01-20", "2021-03-25"]))
    assert list(cal.curfew_hour) == [24, 20, 18, 19]
    assert list(cal.is_lockdown) == [1, 0, 0, 1]
    assert list(cal.is_school_holiday) == [0, 1, 0, 0]


def test_after_curfew_window(con):
    df = build_dataset(con, 1, "2021-01-19", "2021-01-19")  # curfew from 18:00
    flags = df.set_index("hour").after_curfew
    assert flags[17] == 0 and flags[18] == 1 and flags[5] == 1 and flags[6] == 0


def test_weather_joined_at_issue_and_target_hours(con):
    from src.features import WEATHER_FEATURES
    hours = pd.date_range("2021-01-09", "2021-01-19 23:00", freq="h")
    weather = pd.DataFrame({"date": hours.normalize(), "hour": hours.hour,
                            "temp_c": hours.hour.astype(float), "rain_mm": 1.0,
                            "wind_kmh": 10.0, "cloud_pct": 50.0})
    df = build_dataset(con, 3, "2021-01-19", "2021-01-19", weather=weather)
    row = df[df.hour == 12].iloc[0]
    assert row.temp_target == 12 and row.temp_now == 9
    assert row.rain_last3h == 3
    assert df[WEATHER_FEATURES].notna().all().all()
