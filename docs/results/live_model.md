# Live model (served by the API)

Fitted on the VM's 5-minute snapshots (2026-11-22 → 29), resampled to 15-minute slots,
with `python -m src.live_model`. Scored leave-one-day-out: each day is predicted with
a climatology that excludes it.

For each horizon, the model picks the form and weight that minimise MAE:

- **blend**: `w * now + (1 - w) * clim(target)`
- **anomaly**: `clim(target) + w * (now - clim(now))`, so today's deviation from the
  usual level fades over time.

|   horizon_min | form    |     w |       n |   mae_model |   mae_persistence |   mae_climatology |
|--------------:|:--------|------:|--------:|------------:|------------------:|------------------:|
|            15 | blend   | 1     | 1001331 |      0.0225 |            0.0225 |            0.1557 |
|            30 | blend   | 1     |  996734 |      0.0352 |            0.0352 |            0.1556 |
|            60 | blend   | 1     |  987540 |      0.0539 |            0.0539 |            0.1553 |
|           120 | anomaly | 0.925 |  975147 |      0.0806 |            0.0822 |            0.1549 |
|           180 | anomaly | 0.875 |  962873 |      0.0958 |            0.1055 |            0.1545 |
|           360 | anomaly | 0.7   |  926948 |      0.1236 |            0.1639 |            0.1528 |
|           720 | anomaly | 0.3   |  855312 |      0.1444 |            0.2294 |            0.1502 |
|          1440 | anomaly | 0.225 |  713045 |      0.1476 |            0.1682 |            0.1492 |

## Reading

- **Up to 1 hour, nothing beats persistence with one week of data.** The climatology
  rests on 4 other weekdays, or a single other weekend day, so it adds more noise than
  signal at short horizons.
- **From 2 hours on, the fading anomaly wins**: -9 % vs persistence at 3 h, -25 % at 6 h,
  -37 % at 12 h, and it stays slightly better than climatology alone at 24 h.
- The weights tell the story: 93 % of today's anomaly is still there 2 hours later,
  70 % after 6 hours, 22 % after a day.

This is the stand-in until there are ~3 weeks of VM data to train LightGBM on 2026
(roadmap step 5).
