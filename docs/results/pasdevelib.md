# LightGBM vs PasDeVélib

[PasDeVélib](https://pasdevelib.app) published hour-by-hour availability forecasts for
every Vélib station, up to 7 days ahead, until it recently shut down. This page scores its forecasting code against
the LightGBM model of this repo, on the same test rows.

Produced by `python -m src.compare_pasdevelib replay` then `score`, after
`python -m src.train`. Test set: 2021-03-01 → 04-09, rows scored by both models.

## Test MAE on fill rate

|   horizon_h |       n |   lightgbm |   pasdevelib |   persistence |   climatology | gain vs PasDeVélib   |
|------------:|--------:|-----------:|-------------:|--------------:|--------------:|:---------------------|
|           1 | 1303848 |     0.0426 |       0.1443 |        0.0468 |        0.1468 | 70.5 %               |
|           3 | 1302462 |     0.0727 |       0.1443 |        0.0962 |        0.1468 | 49.6 %               |
|           6 | 1302459 |     0.0952 |       0.1443 |        0.1477 |        0.1468 | 34.1 %               |
|          12 | 1302453 |     0.1173 |       0.1444 |        0.2053 |        0.1468 | 18.8 %               |
|          24 | 1302441 |     0.1291 |       0.1443 |        0.1505 |        0.1467 | 10.6 %               |

## How PasDeVélib forecasts

For a target day, it picks the 7 to 14 past days that look most like it (weekday,
public and school holidays, season, temperature, rain), then averages what each station
did at each hour on those days, weighted by age. The median of that sample is its
fill-rate forecast. A spatial layer adjusts its bike probability with stations within
400 m; it doesn't change the fill-rate forecast scored here.

It never looks at the station's current state, so its forecast is the same whatever the
horizon. That is the main difference with LightGBM, which starts from the station's
fill rate at issue time.

## Reading

- The fair comparison is **+24 h**: PasDeVélib forecasts a full day ahead, and at +24 h
  LightGBM's view of "now" is a day old. LightGBM is still 10.6 % better there.
- At shorter horizons the gap is wide because PasDeVélib ignores the current state, which
  is the strongest signal (persistence alone is three times better at +1 h).
- PasDeVélib is only 1.7 % better than plain climatology: matching on calendar and
  weather barely moves the usual profile of a station.
- What PasDeVélib does and this repo doesn't: forecasts 2 to 7 days ahead, and a
  p25-p75 range around the median.

## How the replay was run

PasDeVélib's code (pdv-bot, `pasdevelib/predict.py`, version 4) is not in this repo and
is no longer public; the replay needs a local checkout (`PDV_BOT_DIR`). It follows what
its daily `forecast.py` runs in production:

- same history file and period as LightGBM, only the days strictly before each target day;
- its own calendar builder and daily weather (Open-Meteo archive, observed, like the
  weather features of LightGBM here);
- its default settings, spatial layer on;
- "today" set to the target day, so analog days are weighted by age as in production.

The 2020-21 history names stations by their name, so station coordinates are matched by
name (1,293 of 1,388 stations). In production this layer only applied to recent data,
so the replay, if anything, helps PasDeVélib.
