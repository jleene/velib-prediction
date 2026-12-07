import pandas as pd
import pytest

from src.analysis import by_fill_level, by_hour


@pytest.fixture
def preds():
    p = pd.DataFrame({
        "hour": [8, 8, 9, 9],
        "y": [0.0, 0.5, 1.0, 0.5],
        "y_hat": [0.1, 0.5, 0.8, 0.3],
        "fr_now": [0.0, 0.0, 1.0, 1.0],
    })
    return {1: p}


def test_by_hour_compares_model_and_persistence(preds):
    out = by_hour(preds).set_index("hour")
    assert out.loc[8, "model"] == pytest.approx(0.05)
    assert out.loc[8, "persistence"] == pytest.approx(0.25)
    assert out.loc[9, "persistence"] == pytest.approx(0.25)


def test_by_fill_level_buckets(preds):
    out = by_fill_level(preds).set_index("level")
    assert out.loc["empty (<5%)", "share"] == pytest.approx(0.25)
    assert out.loc["middle", "mae"] == pytest.approx(0.1)
    assert out.loc["full (>95%)", "mae"] == pytest.approx(0.2)
