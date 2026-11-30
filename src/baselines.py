"""Naive forecasts every model has to beat, scored per horizon.

At issue time t0 we forecast the fill rate at t = t0 + H. Baselines:
- persistence:  the value at t0 ("nothing will change");
- yesterday:    the value at t - 24 h (only known at t0 if H <= 24);
- last_week:    the value at t - 168 h;
- climatology:  mean per (station, weekday, hour), fitted before the evaluated period.

For "at least one bike", each baseline gives a probability: 0/1 for the copy
baselines, the historical frequency for climatology.

Usage:  python -m src.baselines            # validation and test tables
"""
import pandas as pd

from src import config
from src.data import load_hourly
from src.evaluate import score

LAGS = {"persistence": None, "yesterday": 24, "last_week": 168}  # None = H


def fit_climatology(con, fit_end):
    """Mean fill rate and bike frequency per (station, weekday, hour) up to fit_end."""
    con.execute(f"""
        CREATE OR REPLACE TABLE clim AS
        SELECT station_id, dow, hour,
               avg(fill_rate) AS fill_rate, avg(has_bike) AS has_bike
        FROM h WHERE date <= '{fit_end}' GROUP BY ALL
    """)


def forecasts(con, horizon, start, end):
    """One row per target (station, hour) in [start, end] with every baseline.

    Only targets whose issue-time value (t - H) exists are kept, so all
    baselines are compared on the same rows.
    """
    joins, cols = [], []
    for name, lag in LAGS.items():
        k = horizon if lag is None else lag
        if k < horizon:  # value not known yet at issue time
            continue
        how = "JOIN" if name == "persistence" else "LEFT JOIN"
        joins.append(f"{how} h {name} ON {name}.station_id = y.station_id AND {name}.t = y.t - {k}")
        cols += [f"{name}.fill_rate AS {name}", f"{name}.has_bike AS p_{name}"]
    return con.execute(f"""
        SELECT y.station_id, y.date, y.hour, y.fill_rate AS y, y.has_bike,
               {", ".join(cols)},
               c.fill_rate AS climatology, c.has_bike AS p_climatology
        FROM h y
        {" ".join(joins)}
        JOIN clim c ON c.station_id = y.station_id AND c.dow = y.dow AND c.hour = y.hour
        WHERE y.date BETWEEN '{start}' AND '{end}'
    """).df()


def evaluate_baselines(con, start, end, fit_end, horizons=config.HORIZONS):
    fit_climatology(con, fit_end)
    rows = []
    for H in horizons:
        df = forecasts(con, H, start, end)
        for name in [*LAGS, "climatology"]:
            if name not in df:
                continue
            d = df.dropna(subset=[name])
            rows.append({"horizon_h": H, "baseline": name,
                         **score(d, y_hat=name, p=f"p_{name}")})
    return pd.DataFrame(rows)


def main():
    con = load_hourly()
    for label, start, end, fit_end in [
        ("validation", config.VAL_START, config.VAL_END, config.TRAIN_END),
        ("test", config.TEST_START, config.TEST_END, config.VAL_END),
    ]:
        res = evaluate_baselines(con, start, end, fit_end)
        print(f"\n## {label} ({start} -> {end}), climatology fitted up to {fit_end}\n")
        print(res.round(4).to_markdown(index=False))


if __name__ == "__main__":
    main()
