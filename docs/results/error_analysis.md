# Error analysis

Produced by `python -m src.analysis --ablation` from the test predictions saved by
`python -m src.train`.

## Takeaway

**Short term, the model is mostly reading the current state; from ~6 h on, it is mostly
reading the station's usual profile. The hardest cases are volatile stations and
stations that fill up completely.**

## By hour of day

![MAE by hour](error_by_hour.png)

- At +1 h, the error peaks at the commute hours (8-9 h and 18-19 h), when stations
  empty or fill quickly. That's where the model gains most over persistence.
- At +6 h, persistence breaks down when the forecast crosses a commute peak
  (forecasting 12:00 from 06:00 means predicting the whole morning flow). The model
  stays flat around 0.10 because it knows the daily profile.
- At +24 h, the error barely depends on the hour: the model is close to climatology
  with a small correction.

## By station

![MAE by station](error_by_station.png)

Station error is almost entirely explained by how much the station moves:
correlation **0.87** between the +3 h MAE and the station's mean hourly change on
the training period.

Worst stations at +3 h:

| station_id                      |   mae |   mae_persistence |   volatility |
|:--------------------------------|------:|------------------:|-------------:|
| Quai des Célestins - Henri IV   | 0.168 |             0.194 |        0.108 |
| Charenton - Diderot             | 0.165 |             0.203 |        0.096 |
| Quai Jules Guesde - Saint-Simon | 0.159 |             0.04  |        0.001 |
| Lacuée - Lyon                   | 0.158 |             0.192 |        0.097 |
| Saint-Gilles - Turenne          | 0.151 |             0.172 |        0.089 |

One outlier stands out: *Quai Jules Guesde - Saint-Simon* barely moved during training
(volatility 0.001, probably out of service) and then came back. The model, trusting the
station's history, is 4× worse than persistence there. Out-of-service periods should
be detected and excluded (the VM data now has an `in_service` flag for that).

## By how full the station really was

| level       | share of rows   |     1 |     3 |     6 |    12 |    24 |
|:------------|:----------------|------:|------:|------:|------:|------:|
| empty (<5%) | 8.9 %           | 0.029 | 0.052 | 0.073 | 0.097 | 0.097 |
| full (>95%) | 1.1 %           | 0.051 | 0.116 | 0.184 | 0.247 | 0.241 |
| middle      | 90.0 %          | 0.044 | 0.075 | 0.098 | 0.119 | 0.131 |

Full stations are rare but hard: at +6 h and beyond, the error on them is about twice
the error on the rest. Empty stations are easier, because a station that empties tends
to stay empty for a while.

## Feature-group ablation (validation MAE change when a group is removed)

Train subsampled to 30 % for speed. Positive = the model gets worse without the group.

| removed                         | 1      | 6      | 24     |
|:--------------------------------|:-------|:-------|:-------|
| calendar & Covid rules          | +1.8 % | -4.2 % | -0.0 % |
| climatology                     | +1.3 % | +5.9 % | +4.2 % |
| recent state                    | +5.1 % | -2.1 % | +0.8 % |
| same hour yesterday / last week | +0.6 % | +3.9 % | -0.1 % |

- At +1 h, the recent state is the only group that really matters (+5 %).
- At +6 h and +24 h, climatology matters most (+4 to +6 %).
- **Warning sign:** at +6 h, removing the recent state or the calendar features
  *improves* validation MAE. Together with the very early stopping of the main LightGBM
  run (~50 trees beyond +6 h), this suggests the long-horizon models are unstable. Two
  likely causes: the validation fortnight is a school holiday with an 18:00 curfew,
  unlike most of training, and LightGBM runs were not fully deterministic at the time
  (the +3 h model stopped at 1,161 trees in the main run and 310 here, for nearly the
  same MAE). Training has used a fixed seed and `deterministic=True` since then.
  Next: a lower learning rate and a rolling validation over several periods instead of
  one fortnight.
