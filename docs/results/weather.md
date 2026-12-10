# Weather features

Hourly weather for central Paris from the Open-Meteo archive (`python -m src.weather`):
temperature, precipitation, wind, cloud cover. Features added to every model:

- at issue time: rain this hour, rain over the last 3 hours, temperature;
- at the target hour: rain, temperature, wind, cloud cover.

Target-hour values are **observed** weather, used as a stand-in for a perfect
forecast. Real gains would be a bit smaller, especially at +12 h and +24 h.

Both runs below use the same deterministic LightGBM settings, so the difference comes
from the weather features alone.

## Test MAE on fill rate

|   horizon_h |   without weather |   with weather | gain   |
|------------:|------------------:|---------------:|:-------|
|           1 |            0.0426 |         0.0426 | 0.0 %  |
|           3 |            0.0728 |         0.0726 | 0.2 %  |
|           6 |            0.0964 |         0.0951 | 1.3 %  |
|          12 |            0.118  |         0.1172 | 0.7 %  |
|          24 |            0.1292 |         0.129  | 0.2 %  |

## Validation MAE on fill rate

|   horizon_h |   without weather |   with weather | gain   |
|------------:|------------------:|---------------:|:-------|
|           1 |            0.0418 |         0.0414 | 0.8 %  |
|           3 |            0.074  |         0.0719 | 2.8 %  |
|           6 |            0.0994 |         0.0951 | 4.4 %  |
|          12 |            0.1199 |         0.1175 | 2.0 %  |
|          24 |            0.1254 |         0.1251 | 0.2 %  |

Share of total gain taken by the 7 weather features: 1h: 1.1 %, 3h: 0.7 %, 6h: 1.0 %, 12h: 1.2 %, 24h: 0.8 %.

## Reading

Weather barely helps here: at most 1.3 % on test (+6 h), and nothing at +1 h, even
with a perfect forecast. Likely reasons:

- **The period is winter under Covid rules**: lockdown, then 18:00 curfew. Trips are
  mostly constrained ones (commutes, errands), which depend less on the weather.
- **It rarely rains hard**: only 13% of hours have more than 0.1 mm, and the
  heaviest hour is 4.1 mm.
- **Short term, the current fill rate already reflects today's conditions**: if rain
  kept people home this morning, `fr_now` and `anomaly_now` already show it.

Weather stays in the pipeline. It should matter more on the 2026 data (spring and
summer, no curfew, leisure trips), which is where to measure it again.

## Side effect worth knowing

With weather, the long-horizon models train much longer before early stopping
(763 trees instead of 51 at +6 h). Validation gains are also larger than test gains
(+4.4 % vs +1.3 % at +6 h), partly because early stopping picks the number of trees on
the validation set itself, which flatters validation scores. Test is the number to trust.
