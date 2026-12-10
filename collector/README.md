# Collector

Snapshots the state of the ~1,500 Vélib stations every 5 minutes and archives it as one
parquet file per day. Runs on a Google Cloud VM (e2-micro).

| File | Role |
|---|---|
| `collect.py` | every 5 min: fetches `station_status.json`, appends rows to the SQLite buffer `buffer.db` |
| `export.py` | nightly: writes `data/YYYY-MM-DD.parquet` for completed days (Paris time), empties the buffer, keeps a dated copy of `station_information.json` in `info/` |
| `filter_stations.py` | keeps the rows of the 2020-21 history (`hourly_history.parquet`) whose station still exists |

## Parquet columns

`station_id, fetched_at, api_updated, bikes, mechanical, ebike, docks, is_installed,
is_renting, is_returning, last_reported` (timestamps in UTC).

## Deploying on the VM

```bash
mkdir -p ~/velib && cd ~/velib
# copy collect.py and export.py here
python3 -m venv venv && venv/bin/pip install pandas pyarrow
crontab -e
```

Crontab entries (VM clock is UTC, so the export runs at 03:15 Paris time):

```
*/5 * * * * $HOME/velib/venv/bin/python $HOME/velib/collect.py >> $HOME/velib/collect.log 2>&1
15 2 * * *  $HOME/velib/venv/bin/python $HOME/velib/export.py  >> $HOME/velib/export.log  2>&1
```

## Downloading the data

On the VM:

```bash
cd ~/velib && tar czf export_velib.tgz data info
```

Then download the archive (console SSH window > gear icon > Download file), or use `scp`
if key-based SSH access is set up.
