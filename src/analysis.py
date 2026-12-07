"""Where and why the model is wrong.

Reads the test predictions saved by `python -m src.train` and produces:
- MAE by hour of day, model vs persistence;
- MAE by station, against how volatile the station is;
- MAE by how full the station really was (empty / middle / full);
- feature-group ablation: retrain without one group, see how much validation MAE degrades.

Usage:  python -m src.analysis               # plots + tables from saved predictions
        python -m src.analysis --ablation    # also runs the ablation (~10 min)
"""
import argparse

import lightgbm as lgb
import matplotlib.pyplot as plt
import pandas as pd

from src import config
from src.baselines import fit_climatology
from src.data import load_hourly
from src.evaluate import mae
from src.features import FEATURES, build_dataset
from src.train import PARAMS, PREDICTIONS, RESULTS

GROUPS = {
    "recent state": ["fr_now", "fr_lag1", "fr_lag2", "fr_lag3", "delta1", "delta3", "bike_now"],
    "same hour yesterday / last week": ["fr_day_before", "fr_week_before"],
    "climatology": ["clim_target", "clim_bike_target", "clim_now", "anomaly_now"],
    "calendar & Covid rules": ["hour_sin", "hour_cos", "dow", "is_weekend", "is_holiday",
                               "is_school_holiday", "is_lockdown", "curfew_hour", "after_curfew"],
}
ABLATION_HORIZONS = [1, 6, 24]


def load_predictions(horizons):
    return {H: pd.read_parquet(PREDICTIONS / f"test_{H}h.parquet") for H in horizons
            if (PREDICTIONS / f"test_{H}h.parquet").exists()}


def by_hour(preds):
    rows = []
    for H, p in preds.items():
        g = p.assign(model=(p.y - p.y_hat).abs(), persistence=(p.y - p.fr_now).abs())
        rows.append(g.groupby("hour")[["model", "persistence"]].mean().assign(horizon_h=H))
    return pd.concat(rows).reset_index()


def by_station(p, h):
    """Per-station MAE and volatility (mean absolute hour-to-hour change, train period)."""
    vol = h.execute(f"""
        WITH x AS (SELECT station_id, fill_rate - lag(fill_rate) OVER
                     (PARTITION BY station_id ORDER BY t) AS d
                   FROM h WHERE date <= '{config.VAL_END}')
        SELECT station_id, avg(abs(d)) AS volatility FROM x GROUP BY 1
    """).df()
    err = p.assign(err=(p.y - p.y_hat).abs(), err_pers=(p.y - p.fr_now).abs()) \
           .groupby("station_id").agg(mae=("err", "mean"), mae_persistence=("err_pers", "mean"),
                                      mean_fill=("y", "mean"), n=("y", "size")).reset_index()
    return err.merge(vol, on="station_id", how="left")


def by_fill_level(preds):
    bins = [-0.01, 0.05, 0.95, 1.01]
    labels = ["empty (<5%)", "middle", "full (>95%)"]
    rows = []
    for H, p in preds.items():
        lvl = pd.cut(p.y, bins, labels=labels)
        g = p.assign(level=lvl, err=(p.y - p.y_hat).abs())
        out = g.groupby("level", observed=True).agg(share=("y", "size"), mae=("err", "mean"))
        out["share"] /= len(p)
        rows.append(out.assign(horizon_h=H))
    return pd.concat(rows).reset_index()


def ablation(con, horizons=ABLATION_HORIZONS, sample=0.3):
    """Validation MAE when one feature group is removed (train subsampled for speed)."""
    fit_climatology(con, config.TRAIN_END)
    rows = []
    for H in horizons:
        train = build_dataset(con, H, config.PERIOD_START, config.TRAIN_END).sample(frac=sample, random_state=0)
        valid = build_dataset(con, H, config.VAL_START, config.VAL_END)
        for group, drop in [("none (all features)", [])] + list(GROUPS.items()):
            feats = [f for f in FEATURES if f not in drop]
            params = {**PARAMS, "objective": "regression_l1", "metric": "l1"}
            dtrain = lgb.Dataset(train[feats], train.y)
            dvalid = lgb.Dataset(valid[feats], valid.y, reference=dtrain)
            m = lgb.train(params, dtrain, 2000, valid_sets=[dvalid],
                          callbacks=[lgb.early_stopping(50, verbose=False)])
            rows.append({"horizon_h": H, "removed": group,
                         "val_mae": mae(valid.y, m.predict(valid[feats]))})
            print(rows[-1], flush=True)
    res = pd.DataFrame(rows)
    ref = res[res.removed == "none (all features)"].set_index("horizon_h").val_mae
    res["degradation_pct"] = 100 * (res.val_mae / res.horizon_h.map(ref) - 1)
    return res


def plot_by_hour(df, path):
    hs = sorted(df.horizon_h.unique())
    fig, axes = plt.subplots(1, len(hs), figsize=(4 * len(hs), 3.5), sharey=True)
    for ax, H in zip(axes if len(hs) > 1 else [axes], hs):
        g = df[df.horizon_h == H]
        ax.plot(g.hour, g.persistence, label="persistence", color="#999999")
        ax.plot(g.hour, g.model, label="LightGBM", color="#1f77b4")
        ax.set_title(f"+{H} h")
        ax.set_xlabel("Target hour")
        ax.set_xticks(range(0, 24, 6))
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("MAE on fill rate (test)")
    axes[0].legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def plot_by_station(st, H, path):
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.scatter(st.volatility, st.mae, s=6, alpha=0.5)
    ax.set_xlabel("Station volatility (mean |hourly change| of fill rate, train)")
    ax.set_ylabel(f"Station MAE at +{H} h (test)")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ablation", action="store_true")
    args = ap.parse_args()

    preds = load_predictions(config.HORIZONS)
    if not preds:
        raise SystemExit(f"no predictions in {PREDICTIONS}, run `python -m src.train` first")
    con = load_hourly()

    hour = by_hour(preds)
    hour.to_csv(RESULTS / "error_by_hour.csv", index=False)
    plot_by_hour(hour[hour.horizon_h.isin([1, 6, 24])], RESULTS / "error_by_hour.png")

    H = 3 if 3 in preds else min(preds)
    st = by_station(preds[H], con)
    st.to_csv(RESULTS / f"error_by_station_{H}h.csv", index=False)
    plot_by_station(st, H, RESULTS / "error_by_station.png")
    print(f"corr(station MAE, volatility) at +{H} h: {st.mae.corr(st.volatility):.2f}")
    print(st.sort_values("mae", ascending=False).head(10).round(3).to_markdown(index=False))

    lvl = by_fill_level(preds)
    lvl.to_csv(RESULTS / "error_by_fill_level.csv", index=False)
    print(lvl.round(3).to_markdown(index=False))

    if args.ablation:
        ab = ablation(con)
        ab.to_csv(RESULTS / "ablation.csv", index=False)
        print(ab.round(4).to_markdown(index=False))


if __name__ == "__main__":
    main()
