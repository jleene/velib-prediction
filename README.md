# Vélib availability forecast

Predicting how full a Paris Vélib station will be in 1 to 24 hours, with LightGBM.
Work in progress.

![MAE vs horizon](results/mae_vs_horizon.png)

## Results

Average error on the share of docks holding a bike (lower is better), on March-April 2021.

| Horizon | LightGBM | Same as now | Usual value |
|---|---|---|---|
| 1 h | **0.043** | 0.047 | 0.147 |
| 3 h | **0.073** | 0.096 | 0.147 |
| 6 h | **0.096** | 0.148 | 0.147 |
| 12 h | **0.118** | 0.205 | 0.147 |
| 24 h | **0.129** | 0.151 | 0.147 |

"Usual value" is the station's average for that weekday and hour.
For a 30-dock station, the model is off by about 1 bike at +1 h and 4 at +24 h.

## How it works

- Hourly station data from November 2020 to April 2021.
- Split by date: train, then validation (late February), then test.
- Inputs: recent state of the station, its usual profile, calendar and weather.
- One model per horizon.

More details in [`results`](results/).

## Limitations

- Only one winter, during Covid restrictions.
- The usual profile used in training includes the values being predicted.
- Only one short validation period.

## Repository

- `src/`: features, baselines, training and error analysis
- `tests/`: tests
- `collector/`: collects live data every 5 minutes, to retrain on recent data
- `notebooks/`: first explorations
