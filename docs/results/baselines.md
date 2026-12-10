# Baselines (2020-21)

Produced by `python -m src.baselines`. MAE is on the fill rate.

## validation (2021-02-15 -> 2021-02-28), climatology fitted up to 2021-02-14

|   horizon_h | baseline    |      n |    mae |
|------------:|:------------|-------:|-------:|
|           1 | persistence | 464905 | 0.044  |
|           1 | yesterday   | 464905 | 0.1447 |
|           1 | last_week   | 442761 | 0.1732 |
|           1 | climatology | 464905 | 0.1449 |
|           3 | persistence | 464905 | 0.0907 |
|           3 | yesterday   | 464905 | 0.1447 |
|           3 | last_week   | 442761 | 0.1732 |
|           3 | climatology | 464905 | 0.1449 |
|           6 | persistence | 464905 | 0.1395 |
|           6 | yesterday   | 464905 | 0.1447 |
|           6 | last_week   | 442761 | 0.1732 |
|           6 | climatology | 464905 | 0.1449 |
|          12 | persistence | 464905 | 0.1923 |
|          12 | yesterday   | 464905 | 0.1447 |
|          12 | last_week   | 442761 | 0.1732 |
|          12 | climatology | 464905 | 0.1449 |
|          24 | persistence | 464905 | 0.1447 |
|          24 | yesterday   | 464905 | 0.1447 |
|          24 | last_week   | 442761 | 0.1732 |
|          24 | climatology | 464905 | 0.1449 |

## test (2021-03-01 -> 2021-04-09), climatology fitted up to 2021-02-28

|   horizon_h | baseline    |       n |    mae |
|------------:|:------------|--------:|-------:|
|           1 | persistence | 1303920 | 0.0468 |
|           1 | yesterday   | 1295593 | 0.1503 |
|           1 | last_week   | 1298217 | 0.166  |
|           1 | climatology | 1303920 | 0.1467 |
|           3 | persistence | 1302534 | 0.0962 |
|           3 | yesterday   | 1294209 | 0.1503 |
|           3 | last_week   | 1295449 | 0.166  |
|           3 | climatology | 1302534 | 0.1468 |
|           6 | persistence | 1302531 | 0.1477 |
|           6 | yesterday   | 1294209 | 0.1504 |
|           6 | last_week   | 1295449 | 0.166  |
|           6 | climatology | 1302531 | 0.1468 |
|          12 | persistence | 1302525 | 0.2053 |
|          12 | yesterday   | 1294209 | 0.1505 |
|          12 | last_week   | 1295449 | 0.1661 |
|          12 | climatology | 1302525 | 0.1468 |
|          24 | persistence | 1302513 | 0.1505 |
|          24 | yesterday   | 1302513 | 0.1505 |
|          24 | last_week   | 1295449 | 0.166  |
|          24 | climatology | 1302513 | 0.1467 |
