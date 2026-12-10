import pandas as pd
import pytest

from src.evaluate import mae, score, score_by


def test_mae():
    assert mae([0.0, 0.5, 1.0], [0.1, 0.5, 0.7]) == pytest.approx(0.4 / 3)


def test_score_by_groups():
    df = pd.DataFrame({
        "hour": [8, 8, 9],
        "y": [0.2, 0.4, 1.0],
        "y_hat": [0.2, 0.2, 0.5],
    })
    assert score(df)["n"] == 3
    out = score_by(df, "hour").set_index("hour")
    assert out.loc[8, "mae"] == pytest.approx(0.1)
    assert out.loc[9, "mae"] == pytest.approx(0.5)
