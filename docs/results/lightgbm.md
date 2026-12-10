# LightGBM vs baselines (2020-21)

Produced by `python -m src.train`. One regressor (L1 objective)
per horizon. Trained on 2020-11-26 → 2021-02-14, early-stopped on
2021-02-15 → 02-28, then retrained on both with the same number of trees and scored
once on the test set (2021-03-01 → 04-09).

![MAE vs horizon](mae_vs_horizon.png)

## Test MAE on fill rate

|   horizon_h |   lightgbm |   persistence |   climatology | gain vs best   |
|------------:|-----------:|--------------:|--------------:|:---------------|
|           1 |     0.0426 |        0.0468 |        0.1467 | 9.0 %          |
|           3 |     0.0727 |        0.0962 |        0.1468 | 24.4 %         |
|           6 |     0.0952 |        0.1477 |        0.1468 | 35.2 %         |
|          12 |     0.1173 |        0.2053 |        0.1468 | 20.1 %         |
|          24 |     0.129  |        0.1505 |        0.1467 | 12.0 %         |

## Top features (share of total gain, fill-rate model)

|     | top 3                                                    |
|:----|:---------------------------------------------------------|
| 1h  | fr_now (73%), fr_lag1 (6%), hour_cos (4%)                |
| 3h  | fr_now (41%), clim_bike_target (33%), clim_target (10%)  |
| 6h  | clim_bike_target (42%), clim_target (29%), fr_now (13%)  |
| 12h | clim_target (58%), fr_day_before (12%), clim_now (9%)    |
| 24h | clim_target (65%), fr_now (16%), clim_bike_target (7%)   |

## Reading

- The model beats the best baseline at every horizon: by ~9 % at +1 h, where persistence
  is already very good, and by 20-35 % at +3 h to +12 h, where it blends the current
  state with the usual profile instead of picking one.
- The gain shrinks at +24 h (~12 %): the current state says little about tomorrow,
  so the model falls back mostly on climatology.
- Feature importance moves as expected: `fr_now` dominates at +1 h, the climatology
  of the target hour dominates from +6 h.

## Caveats

- Beyond +6 h the regressor early-stops after 90-210 trees. The validation fortnight (Feb 15-28) is a school holiday, so it
  doesn't look like the rest of the training period. Worth revisiting with a
  rolling validation once there's more data.
- The test period includes the third lockdown (from March 20) and the 19:00 curfew,
  both seen only briefly or not at all in training.
