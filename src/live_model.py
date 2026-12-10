"""Forecast model served by the API, fitted on the VM's 5-minute data.

The LightGBM models are trained on the 2020-21 hourly history, which doesn't match
today's network. Until there are a few weeks of VM data to retrain them, the app uses
a simple model that is easy to explain and to fit on one week:

    anomaly:  forecast(t + h) = clim(t + h) + w_h * (fill(t) - clim(t))
    blend:    forecast(t + h) = w_h * fill(t) + (1 - w_h) * clim(t + h)

clim is the usual fill rate of the station for that hour (weekdays and weekends
separately). In the anomaly form, w_h says how much of today's deviation from the
usual level survives h minutes later. For each horizon, the form and w_h minimising
MAE are kept. With only a week of data the climatology is noisy, so at short horizons
the selection lands on blend with w = 1, i.e. plain persistence.

Evaluation is leave-one-day-out: each day is scored with a climatology that
excludes that day, so the model never sees the day it is scored on.

Usage:  python -m src.live_model      # fit, evaluate, save to $VELIB_DATA_DIR/live_model.json
"""
import json

import numpy as np
import pandas as pd

from src import config
from src.evaluate import mae
from src.vm_data import load_snapshots

HORIZONS_MIN = [15, 30, 60, 120, 180, 360, 720, 1440]
SLOT_MIN = 15
MODEL_PATH = config.DATA_DIR / "live_model.json"


def slot_series(con):
    """Fill rate per station on a regular 15-minute grid (last snapshot of each slot)."""
    con.execute(f"""
        CREATE OR REPLACE TABLE slots AS
        SELECT station_id,
               time_bucket(INTERVAL {SLOT_MIN} MINUTE, fetched_at AT TIME ZONE 'Europe/Paris') AS ts,
               arg_max(fill_rate, fetched_at) AS fill_rate
        FROM snap
        WHERE in_service = 1 AND fill_rate IS NOT NULL
        GROUP BY ALL
    """)
    con.execute("""
        CREATE OR REPLACE TABLE slots AS
        SELECT *, ts::DATE AS day, hour(ts) AS hour,
               (dayofweek(ts) IN (0, 6))::INT AS weekend,
               (epoch(ts) / 900)::BIGINT AS k          -- slot index
        FROM slots
    """)


def clim_tables(con):
    """Climatology per (station, weekend, hour), overall and leaving each day out."""
    con.execute("""
        CREATE OR REPLACE TABLE clim_all AS
        SELECT station_id, weekend, hour, sum(fill_rate) AS s, count(*) AS n
        FROM slots GROUP BY ALL
    """)
    con.execute("""
        CREATE OR REPLACE TABLE clim_lodo AS
        SELECT d.station_id, d.day, d.weekend, d.hour,
               (a.s - d.s) / nullif(a.n - d.n, 0) AS clim
        FROM (SELECT station_id, day, weekend, hour, sum(fill_rate) AS s, count(*) AS n
              FROM slots GROUP BY ALL) d
        JOIN clim_all a USING (station_id, weekend, hour)
    """)


def pairs(con, h_min):
    """(now, target) pairs h minutes apart, with leave-one-day-out climatology.

    Both climatologies leave out the target's day, so nothing from that day leaks in.
    """
    k = h_min // SLOT_MIN
    return con.execute(f"""
        SELECT y.station_id, y.hour, y.fill_rate AS y, x.fill_rate AS now,
               ct.clim AS clim_target, cn.clim AS clim_now
        FROM slots y
        JOIN slots x ON x.station_id = y.station_id AND x.k = y.k - {k}
        JOIN clim_lodo ct ON ct.station_id = y.station_id AND ct.day = y.day
                         AND ct.weekend = y.weekend AND ct.hour = y.hour
        JOIN clim_lodo cn ON cn.station_id = x.station_id AND cn.day = y.day
                         AND cn.weekend = x.weekend AND cn.hour = x.hour
        WHERE ct.clim IS NOT NULL AND cn.clim IS NOT NULL
    """).df()


FORMS = {
    "anomaly": lambda w, now, ct, cn: np.clip(ct + w * (now - cn), 0, 1),
    "blend": lambda w, now, ct, cn: w * now + (1 - w) * ct,
}


def fit_horizon(p, grid=np.linspace(0, 1, 41)):
    """(form, w, predictions) minimising MAE over both forms and a grid of w."""
    args = (p.now.to_numpy(), p.clim_target.to_numpy(), p.clim_now.to_numpy())
    best = None
    for form, f in FORMS.items():
        for w in grid:
            pred = f(w, *args)
            err = mae(p.y, pred)
            if best is None or err < best[0]:
                best = (err, form, float(w), pred)
    return best[1], best[2], best[3]


def fit_and_evaluate(con):
    slot_series(con)
    clim_tables(con)
    weights, rows = {}, []
    for h in HORIZONS_MIN:
        p = pairs(con, h)
        form, w, pred = fit_horizon(p)
        weights[h] = (form, w)
        rows.append({"horizon_min": h, "form": form, "w": round(w, 3), "n": len(p),
                     "mae_model": mae(p.y, pred),
                     "mae_persistence": mae(p.y, p.now),
                     "mae_climatology": mae(p.y, p.clim_target)})
    clim = con.execute("""
        SELECT station_id, weekend, hour, s / n AS clim FROM clim_all
    """).df()
    return weights, clim, pd.DataFrame(rows)


def save(weights, clim, path=MODEL_PATH):
    model = {
        "kind": "persistence-climatology",
        "weights": {str(h): {"form": f, "w": w} for h, (f, w) in weights.items()},
        "clim": {f"{r.station_id}|{r.weekend}|{r.hour}": round(r.clim, 4)
                 for r in clim.itertuples()},
    }
    path.write_text(json.dumps(model))
    return path


class LiveModel:
    """Loaded model, used by the API."""

    def __init__(self, path=MODEL_PATH):
        m = json.loads(path.read_text())
        self.weights = {int(h): (v["form"], v["w"]) for h, v in m["weights"].items()}
        self.clim = m["clim"]

    def _clim(self, station_id, ts):
        weekend = int(ts.day_of_week >= 5)
        return self.clim.get(f"{station_id}|{weekend}|{ts.hour}")

    def forecast(self, station_id, fill_now, now):
        """List of {horizon_min, time, fill_rate}; falls back to persistence without climatology."""
        now = pd.Timestamp(now).tz_convert("Europe/Paris")
        c_now = self._clim(station_id, now)
        out = []
        for h, (form, w) in sorted(self.weights.items()):
            t = now + pd.Timedelta(minutes=h)
            c_t = self._clim(station_id, t)
            if c_now is None or c_t is None:
                f = fill_now
            else:
                f = float(FORMS[form](w, fill_now, c_t, c_now))
            out.append({"horizon_min": h, "time": t.isoformat(),
                        "fill_rate": float(min(max(f, 0.0), 1.0))})
        return out


def main():
    con = load_snapshots()
    weights, clim, res = fit_and_evaluate(con)
    path = save(weights, clim)
    print(res.round(4).to_markdown(index=False))
    print(f"saved {path}")


if __name__ == "__main__":
    main()
