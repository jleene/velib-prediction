"""One LightGBM pair per horizon: a regressor for the fill rate and a classifier
for "at least one bike". Compared with the baselines on the same rows.

Protocol, per horizon:
1. climatology fitted on train; models trained on train, early-stopped on validation;
2. climatology refitted on train + validation; models retrained on train + validation
   with the number of trees found in step 1; scored once on test.

Usage:  python -m src.train                  # all horizons, with weather
        python -m src.train --no-weather     # same without weather (comparison)
        python -m src.train --horizons 1 3
"""
import argparse
import json

import lightgbm as lgb
import matplotlib.pyplot as plt
import pandas as pd

from src import config
from src.baselines import fit_climatology
from src.data import load_hourly
from src.evaluate import score
from src.features import FEATURES, WEATHER_FEATURES, build_dataset
from src.weather import load_weather

RESULTS = config.ROOT / "docs" / "results"
PREDICTIONS = config.DATA_DIR / "predictions"  # large, kept out of git
PRED_COLS = ["station_id", "date", "hour", "y", "y_hat", "fr_now", "clim_target", "has_bike", "p_bike"]

PARAMS = {
    "learning_rate": 0.1,
    "num_leaves": 63,
    "min_data_in_leaf": 500,
    "feature_fraction": 0.9,
    "bagging_fraction": 0.7,
    "bagging_freq": 1,
    "max_bin": 63,
    "verbose": -1,
    "seed": 0,
    "deterministic": True,  # same data + seed -> same trees, so runs are comparable
    "force_row_wise": True,
}
TASKS = {
    "fill": {"target": "y", "objective": "regression_l1", "metric": "l1"},
    "bike": {"target": "has_bike", "objective": "binary", "metric": "binary_logloss"},
}


def fit(train, task, feats, valid=None, rounds=None):
    spec = TASKS[task]
    params = {**PARAMS, "objective": spec["objective"], "metric": spec["metric"]}
    dtrain = lgb.Dataset(train[feats], train[spec["target"]], free_raw_data=True)
    if valid is None:
        return lgb.train(params, dtrain, num_boost_round=rounds)
    dvalid = lgb.Dataset(valid[feats], valid[spec["target"]], reference=dtrain)
    return lgb.train(params, dtrain, num_boost_round=2000, valid_sets=[dvalid],
                     callbacks=[lgb.early_stopping(50, verbose=False)])


def baseline_scores(df):
    """Persistence and climatology scored on exactly the model's rows."""
    return {
        "persistence": score(df, y_hat="fr_now", p="bike_now"),
        "climatology": score(df, y_hat="clim_target", p="clim_bike_target"),
    }


def run_horizon(con, H, weather=None):
    feats = FEATURES + (WEATHER_FEATURES if weather is not None else [])
    fit_climatology(con, config.TRAIN_END)
    train = build_dataset(con, H, config.PERIOD_START, config.TRAIN_END, weather)
    valid = build_dataset(con, H, config.VAL_START, config.VAL_END, weather)
    models = {task: fit(train, task, feats, valid) for task in TASKS}
    rounds = {task: m.best_iteration for task, m in models.items()}
    valid = valid.assign(y_hat=models["fill"].predict(valid[feats]),
                         p_bike=models["bike"].predict(valid[feats]))
    val_scores = {"lightgbm": score(valid), **baseline_scores(valid)}
    del train

    fit_climatology(con, config.VAL_END)
    full = build_dataset(con, H, config.PERIOD_START, config.VAL_END, weather)
    test = build_dataset(con, H, config.TEST_START, config.TEST_END, weather)
    models = {task: fit(full, task, feats, rounds=rounds[task]) for task in TASKS}
    del full
    test = test.assign(y_hat=models["fill"].predict(test[feats]),
                       p_bike=models["bike"].predict(test[feats]))
    test_scores = {"lightgbm": score(test), **baseline_scores(test)}

    importance = pd.Series(models["fill"].feature_importance("gain"), index=feats)
    return val_scores, test_scores, rounds, importance / importance.sum(), test


def plot_mae(res, path):
    fig, ax = plt.subplots(figsize=(7, 4))
    for name, g in res.groupby("model"):
        ax.plot(g["horizon_h"], g["mae"], marker="o", label=name)
    ax.set_xscale("log")
    ax.set_xticks(sorted(res["horizon_h"].unique()))
    ax.set_xticklabels(sorted(res["horizon_h"].unique()))
    ax.set_xlabel("Horizon (hours)")
    ax.set_ylabel("MAE on fill rate (test)")
    ax.set_title("Vélib fill rate forecast, test set (Mar 1 - Apr 9, 2021)")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--horizons", type=int, nargs="+", default=config.HORIZONS)
    ap.add_argument("--no-weather", action="store_true")
    args = ap.parse_args()
    weather = None if args.no_weather else load_weather()
    tag = "_no_weather" if args.no_weather else ""

    con = load_hourly()
    rows, importances = [], {}
    PREDICTIONS.mkdir(parents=True, exist_ok=True)
    for H in args.horizons:
        val_s, test_s, rounds, imp, test = run_horizon(con, H, weather)
        for split, scores in [("validation", val_s), ("test", test_s)]:
            for model, s in scores.items():
                rows.append({"split": split, "horizon_h": H, "model": model, **s})
        importances[f"{H}h"] = imp
        test[PRED_COLS].to_parquet(PREDICTIONS / f"test_{H}h{tag}.parquet", index=False)
        print(f"H={H}h trees={rounds} test MAE lightgbm={test_s['lightgbm']['mae']:.4f}", flush=True)

    res = pd.DataFrame(rows)
    RESULTS.mkdir(parents=True, exist_ok=True)
    res.to_csv(RESULTS / f"lightgbm_scores{tag}.csv", index=False)
    pd.DataFrame(importances).to_csv(RESULTS / f"lightgbm_importance{tag}.csv")
    if not tag:
        plot_mae(res[res.split == "test"], RESULTS / "mae_vs_horizon.png")
    print(json.dumps({"saved_to": str(RESULTS)}))


if __name__ == "__main__":
    main()
