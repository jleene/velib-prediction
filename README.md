# Vélib forecast

Predicts how full each Paris Vélib station will be, from 1 to 24 hours ahead.

## How it works

1. **Data**: one row per station and hour, over the 2020-21 winter (1,389 stations).
   A small VM also records the live feed every 5 minutes since November 2026.
2. **Model**: one LightGBM model per horizon (+1, +3, +6, +12, +24 h). It looks at the
   station now, its recent past, what it usually looks like at the target hour, the
   calendar and the weather.
3. **Test**: trained up to February 2021, scored on March-April 2021, which it never saw.

## Is it good?

Yes: it beats both simple methods below at every horizon. The error below is how far the
forecast is from reality, on average, as a share of the station's docks.

![Forecast error by horizon](docs/results/readme_error.png)

- **Same as now**: assumes nothing changes. Hard to beat at +1 h, no better than the usual profile from +6 h.
- **Usual for that hour**: the station's average for that weekday and hour, before the test.

## Limits

- Only one winter of history, under Covid rules (curfew, then a lockdown during the test).
- Trucks that refill stations can't be predicted from these inputs.
- The app and its API use a simpler model trained on the live data, not LightGBM yet.

## Run it

```bash
pip install -r requirements.txt
export VELIB_DATA_DIR=/path/to/data   # the data is not in the repo
python -m src.train                   # trains and scores LightGBM (~20 min)
python -m src.readme_charts           # redraws the chart above
```

Data: Vélib open data ([2020-21 archive](https://github.com/lovasoa/historique-velib-opendata)),
[Open-Meteo](https://open-meteo.com/) for the weather.

More: [results](docs/results/lightgbm.md), [mobile app](app/README.md),
[roadmap](docs/PLAN.md), [data collector](collector/).
