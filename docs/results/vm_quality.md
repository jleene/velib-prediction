# VM data quality (2026-11-22 → 2026-11-29)

Produced by `python -m src.vm_data` on the first week of 5-minute snapshots.

## Takeaways

- **Collection is solid.** 288/288 snapshots on every full day, a single late snapshot
  (8.4 min gap) right after the first start, ~1,525 stations per snapshot.
- **Station ids are not stable in the raw files.** In 17 snapshots (about one per hour
  over a few hours on 6 of the 8 days) the API omitted `stationCode`, so the collector saved
  the long numeric id instead. `load_snapshots` maps them back through `info/`. Without
  that, those stations look like they vanish and reappear.
- **25 stations are never in service** over the week (`is_renting = 0` throughout,
  `last_reported` up to several years old). Flagged by `in_service = 0`.
- **Capacity is not the right denominator.** In 45 % of rows, `bikes + docks < capacity`
  (broken or locked docks). `fill_rate` is therefore `bikes / (bikes + docks)`.
- **The bike-type breakdown is sometimes missing** (`mechanical = ebike = 0` with
  `bikes > 0`, 0.8 % of rows). The total is kept, the breakdown is set to NULL.
- **`last_reported` is not a freshness signal.** Its median age is 33 min at every hour of
  the day, and 89 % of bike-count changes between two snapshots happen without it moving.
  Don't use it to filter "stale" stations; use `in_service` instead.

## Full report

## snapshots_per_day

| day        |   snapshots |   stations |
|:-----------|------------:|-----------:|
| 2026-11-22 |          11 |       1526 |
| 2026-11-23 |         288 |       1526 |
| 2026-11-24 |         288 |       1526 |
| 2026-11-25 |         288 |       1526 |
| 2026-11-26 |         288 |       1526 |
| 2026-11-27 |         288 |       1524 |
| 2026-11-28 |         288 |       1524 |
| 2026-11-29 |         288 |       1524 |

## gaps_over_6min

| fetched_at                |   gap_min |
|:--------------------------|----------:|
| 2026-11-22 23:10:01+01:00 |     8.383 |

## raw_issues

|    rows |   rows_with_long_id |   snapshots_with_long_id |   rows_unknown_station |   rows_missing_breakdown |   rows_negative |
|--------:|--------------------:|-------------------------:|-----------------------:|-------------------------:|----------------:|
| 3091144 |               25926 |                       17 |                      0 |                    24645 |               0 |

## clean_issues

|      rows |   stations_never_in_service |   share_not_installed |   share_not_renting |   share_slots_unavailable |   share_over_capacity |
|----------:|----------------------------:|----------------------:|--------------------:|--------------------------:|----------------------:|
| 3.091e+06 |                          25 |                0.0026 |              0.0216 |                    0.4455 |                0.0084 |

## freshness

|   median_reported_lag_min |   share_steps_bikes_changed |   share_steps_reported_changed |   share_changes_without_new_report |
|--------------------------:|----------------------------:|-------------------------------:|-----------------------------------:|
|                     33.15 |                      0.2332 |                         0.1075 |                             0.8891 |
