# LightGBM vs baselines (2020-21)

Generated with `python -m src.train`. One regressor (L1 objective) and one binary
classifier per horizon. Trained on 2020-11-26 → 2021-02-14, early-stopped on
2021-02-15 → 02-28, then retrained on both with the same number of trees and scored
once on the test set (2021-03-01 → 04-09).

![MAE vs horizon](mae_vs_horizon.png)

The tables below are for the model **without** weather features
(`python -m src.train --no-weather`); the chart is for the default run, with weather.
The difference is small, see [weather.md](weather.md).

## Test MAE on fill rate

|   horizon_h |   lightgbm |   persistence |   climatology | gain vs best   |
|------------:|-----------:|--------------:|--------------:|:---------------|
|           1 |     0.0426 |        0.0468 |        0.1467 | 9.0 %          |
|           3 |     0.0727 |        0.0962 |        0.1468 | 24.4 %         |
|           6 |     0.0964 |        0.1477 |        0.1468 | 34.3 %         |
|          12 |     0.1179 |        0.2053 |        0.1468 | 19.7 %         |
|          24 |     0.1292 |        0.1505 |        0.1467 | 12.0 %         |

## Test Brier score, "at least one bike"

|   horizon_h |   lightgbm |   persistence |   climatology |
|------------:|-----------:|--------------:|--------------:|
|           1 |     0.0118 |        0.0125 |        0.0201 |
|           3 |     0.0132 |        0.0175 |        0.0201 |
|           6 |     0.014  |        0.0212 |        0.0201 |
|          12 |     0.0149 |        0.0247 |        0.02   |
|          24 |     0.0154 |        0.0232 |        0.02   |

## Top features (share of total gain, fill-rate model)

|     | top 3                                                    |
|:----|:---------------------------------------------------------|
| 1h  | fr_now (76%), hour_sin (5%), hour_cos (5%)               |
| 3h  | fr_now (40%), clim_target (35%), clim_bike_target (12%)  |
| 6h  | clim_target (41%), fr_now (33%), anomaly_now (11%)       |
| 12h | clim_target (62%), fr_day_before (17%), anomaly_now (8%) |
| 24h | clim_target (65%), fr_now (18%), clim_bike_target (6%)   |

## Reading

- The model beats the best baseline at every horizon: by ~9 % at +1 h, where persistence
  is already very good, and by 20-34 % at +3 h to +12 h, where it blends the current
  state with the usual profile instead of picking one.
- The gain shrinks at +24 h (~12 %): the current state says little about tomorrow,
  so the model falls back mostly on climatology.
- Feature importance moves as expected: `fr_now` dominates at +1 h, the climatology
  of the target hour dominates from +6 h.

## Caveats

- Beyond +6 h the regressor early-stops after ~60 trees, and the classifier after ~12
  at every horizon. The validation fortnight (Feb 15-28) is a school holiday, so it
  doesn't look like the rest of the training period. Worth revisiting with a
  rolling validation once there's more data.
- The test period includes the third lockdown (from March 20) and the 19:00 curfew,
  both seen only briefly or not at all in training.
