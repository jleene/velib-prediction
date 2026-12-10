# Roadmap: velib-prediction

Goal: forecast the fill rate of a Vélib station at +15 min, +1 h, +3 h, +6 h and +24 h,
and beat pdv-bot on the same evaluation protocol.

## Angle

pdv-bot forecasts with **analog days** (calendar + weather) and never looks at the current
state of the station. Their +15 to +60 min horizons are just the hourly value copied over.

Where we can do better:

1. **Short term (+15 min to +6 h)**: current fill rate and its lags. Our 5-minute snapshots
   (GCP VM) allow sub-hourly horizons they don't have.
2. **Long term (+24 h and beyond)**: at least match climatology (station × weekday × hour),
   then add calendar and weather features.

## Status (2026-12-10)

| Component | Status |
|---|---|
| 5-min collection on a GCP VM | running since 2026-11-22, full days from Nov 23 (one parquet per day) |
| 2020-21 history (`hourly_history.parquet`) | explored |
| Baselines and shared evaluation | done ([results](results/baselines.md)) |
| LightGBM per horizon | done ([results](results/lightgbm.md)) |
| Error analysis, weather features | done ([errors](results/error_analysis.md), [weather](results/weather.md)) |
| Live model + API | done on VM data ([results](results/live_model.md)) |
| Mobile app | prototype, run in a browser only |
| LightGBM on 2026 data | waiting for ~3 weeks of VM data |

### Reference baselines (test = 2021-03-01 → 2021-04-09)

Climatology = mean fill rate per (station, weekday, hour) before 2021-03-01.

| Horizon | n | MAE persistence | MAE climatology |
|---|---|---|---|
| 1 h | 1,303,920 | **0.0468** | 0.1467 |
| 3 h | 1,302,534 | **0.0962** | 0.1468 |
| 6 h | 1,302,531 | 0.1477 | **0.1468** |
| 12 h | 1,302,525 | 0.2053 | **0.1468** |
| 24 h | 1,302,513 | 0.1505 | **0.1467** |
| 168 h | 1,303,753 | 0.1660 | **0.1467** |

Persistence wins up to ~5 h, climatology after that. The model has to beat **the better of
the two** at every horizon.

## Steps

### Step 0: repo foundations ✅

- [x] Roadmap, collector scripts and deployment notes in the repo.
- [x] Sync the repo with what actually runs on the VM (crontab, script versions).
- [x] Notebook paths: relative to the repo, no personal paths.
- [x] `requirements.txt`: short list of what the code imports.

### Step 1: VM data quality check ✅

Done: `src/vm_data.py` loads and cleans the daily parquets, findings in
[results/vm_quality.md](results/vm_quality.md). Checks covered:

- Snapshots per day (~288 expected), gaps and their length.
- Stations per snapshot (~1,520).
- Inconsistencies: `bikes < 0`, `mechanical + ebike != bikes`, `bikes + docks` > capacity.
- Lag `fetched_at - last_reported` (can exceed 40 min): distribution, frozen stations.
- Stations with `is_installed = 0` or `is_renting = 0`: exclude or handle separately.

### Step 2: shared evaluation module ✅

`src/evaluate.py`, used by every notebook, aligned with pdv-bot's protocol.

- MAE on fill rate.
- Breakdown by horizon, hour of day, station.
- Fixed time split: train → 2021-02-14, validation 2021-02-15 → 2021-02-28,
  test 2021-03-01 → 2021-04-09. Climatology is computed **on train only** when evaluating
  on validation.

### Step 3: LightGBM on 2020-21 ✅ ([results](results/lightgbm.md))

- Features at issue time: fill rate now and 1-3 h before, short-term trends, same hour
  yesterday / last week, climatology, hour (sin/cos),
  weekday, public / school holidays, lockdown, curfew, weather.
- One model per horizon (1, 3, 6, 12, 24 h), early stopping on validation.
- Key chart: **MAE vs horizon**, model against persistence and climatology.
- Fixed: the climatology is fitted only on data before the period being scored, so
  validation and test never leak into it.

### Step 4: error analysis ✅ ([results](results/error_analysis.md))

- MAE by hour of day, by station, by station type (train station, residential).
- Feature importance (LightGBM gain + ablation: drop one feature, check the MAE).
- One-sentence takeaway: what matters short term, what matters long term.

### Step 5: 2026 VM data (from Dec 14, ~3 weeks of data)

`src/prepare.py` to turn 5-min snapshots into regular series (15 min and 1 h steps), with
`fill_rate = bikes / (bikes + docks)` and capacity from `info/`.

- Test the 2020-21 model as-is on 2026 (network changed, no more Covid restrictions).
- Retrain on 2026, compare.
- +15 / +30 / +60 min horizons: this is where the gap with pdv-bot should be largest.
- Add weather (Open-Meteo, free historical API, no key). Done on 2020-21 with little gain ([results](results/weather.md)): measure again on 2026.

### Step 6: comparison with pdv-bot (late December)

- Same metrics, same test period.
- Option: reimplement a simplified version of their analog-days method as a baseline.

### Step 7: mobile app and README

- ✅ Live forecast model on VM data + FastAPI ([results](results/live_model.md)).
- Expo / React Native app (prototype): stations by distance, search, map, forecast per
  station. Type-checked and run in a browser; try it on a phone with Expo Go.
- Deploy the API on the VM so the app works away from home Wi-Fi.
- Swap the live model for LightGBM retrained on 2026 data (step 5).
- App polish: favourites, "will there be a bike when I get there?" from walking time.
- README with screenshots / a short video of the app, limitations (Covid in 2020-21,
  gaps in 2026 history).

## Watch out

- Google Cloud: upgrade to a paid account before the 90-day trial ends, otherwise the VM
  stops and so does the collection.
- Back up the VM parquets elsewhere (GCS bucket or regular download): a lost disk means
  weeks of lost data.
- Never evaluate on the test set before the end: all tuning happens on validation.
