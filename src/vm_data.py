"""Load the 5-minute snapshots collected on the VM, cleaned, and report on their quality.

Known issues in the raw files, handled here:
- Station ids: a few snapshots a day come without `stationCode`, so the collector
  fell back to the long numeric `station_id`. Ids are mapped back to the short
  station code using the station_information copies in info/.
- Out-of-service stations: ~20 stations have `is_renting = 0` for the whole week
  and a `last_reported` days to years old. They are kept in `snap` but flagged by
  `in_service = 0`; filter on it before modelling.
- Missing bike-type breakdown: sometimes `mechanical = ebike = 0` while `bikes > 0`.
  The total is kept, the breakdown is set to NULL.

Usage:  python -m src.vm_data          # prints the quality report
"""
import gzip
import json

import duckdb
import pandas as pd

from src.config import VM_DIR


def load_station_info(vm_dir=VM_DIR):
    """Latest known name, position and capacity per station code, plus the long id."""
    rows = []
    for f in sorted((vm_dir / "info").glob("*.json.gz")):
        day = f.name.split(".")[0]
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            for s in json.load(fh)["data"]["stations"]:
                rows.append({
                    "station_id": str(s["stationCode"]),
                    "long_id": str(s["station_id"]),
                    "name": s["name"],
                    "lat": s["lat"],
                    "lon": s["lon"],
                    "capacity": s["capacity"],
                    "info_date": day,
                })
    if not rows:
        raise FileNotFoundError(f"no station information in {vm_dir / 'info'}")
    return pd.DataFrame(rows).sort_values("info_date").drop_duplicates("station_id", keep="last")


def load_snapshots(con=None, vm_dir=VM_DIR):
    """Create tables `info`, `raw` and `snap` (cleaned) and return the connection.

    `snap` has one row per (station_id, fetched_at), station_id being the short
    station code, with `capacity` and `fill_rate = bikes / (bikes + docks)`.
    """
    con = con or duckdb.connect()
    info = load_station_info(vm_dir)
    con.register("info_df", info)
    con.execute("CREATE OR REPLACE TABLE info AS SELECT * FROM info_df")
    con.execute(f"""
        CREATE OR REPLACE TABLE raw AS
        SELECT * FROM read_parquet('{vm_dir / "data" / "*.parquet"}')
    """)
    con.execute("""
        CREATE OR REPLACE TABLE snap AS
        WITH ids AS (SELECT DISTINCT long_id, station_id AS code FROM info)
        SELECT coalesce(ids.code, r.station_id) AS station_id,
               r.fetched_at, r.api_updated, r.last_reported,
               r.bikes,
               CASE WHEN r.mechanical + r.ebike = r.bikes THEN r.mechanical END AS mechanical,
               CASE WHEN r.mechanical + r.ebike = r.bikes THEN r.ebike END AS ebike,
               r.docks,
               r.is_installed, r.is_renting, r.is_returning,
               (r.is_installed = 1 AND r.is_renting = 1)::INT AS in_service,
               i.capacity,
               CASE WHEN r.bikes + r.docks > 0 THEN r.bikes / (r.bikes + r.docks) END AS fill_rate
        FROM raw r
        LEFT JOIN ids ON ids.long_id = r.station_id
        JOIN info i ON i.station_id = coalesce(ids.code, r.station_id)
    """)
    return con


def quality_report(con):
    """Dict of DataFrames describing collection coverage and data issues."""
    q = lambda sql: con.execute(sql).df()
    return {
        "snapshots_per_day": q("""
            SELECT strftime(fetched_at AT TIME ZONE 'Europe/Paris', '%Y-%m-%d') AS day,
                   count(DISTINCT fetched_at) AS snapshots,
                   count(DISTINCT station_id) AS stations
            FROM snap GROUP BY 1 ORDER BY 1"""),
        "gaps_over_6min": q("""
            WITH t AS (SELECT DISTINCT fetched_at FROM raw),
                 g AS (SELECT fetched_at, fetched_at - lag(fetched_at) OVER (ORDER BY fetched_at) AS gap FROM t)
            SELECT fetched_at, epoch(gap) / 60 AS gap_min FROM g
            WHERE gap > INTERVAL 6 MINUTE ORDER BY 1"""),
        "raw_issues": q("""
            WITH ids AS (SELECT DISTINCT long_id FROM info)
            SELECT count(*) AS rows,
                   count(*) FILTER (station_id IN (SELECT long_id FROM ids)) AS rows_with_long_id,
                   count(DISTINCT fetched_at) FILTER (station_id IN (SELECT long_id FROM ids)) AS snapshots_with_long_id,
                   count(*) FILTER (station_id NOT IN (SELECT long_id FROM ids)
                                    AND station_id NOT IN (SELECT station_id FROM info)) AS rows_unknown_station,
                   count(*) FILTER (mechanical + ebike <> bikes) AS rows_missing_breakdown,
                   count(*) FILTER (bikes < 0 OR docks < 0) AS rows_negative
            FROM raw"""),
        "clean_issues": q("""
            SELECT count(*) AS rows,
                   (SELECT count(*) FROM (SELECT station_id FROM snap GROUP BY 1 HAVING max(in_service) = 0))
                       AS stations_never_in_service,
                   avg((is_installed = 0)::INT) AS share_not_installed,
                   avg((is_renting = 0)::INT) AS share_not_renting,
                   avg((bikes + docks < capacity)::INT) AS share_slots_unavailable,
                   avg((bikes + docks > capacity)::INT) AS share_over_capacity
            FROM snap"""),
        "freshness": q("""
            WITH x AS (
                SELECT bikes, last_reported,
                       lag(bikes) OVER w AS prev_bikes,
                       lag(last_reported) OVER w AS prev_reported,
                       epoch(fetched_at - last_reported) / 60 AS reported_lag_min
                FROM snap WINDOW w AS (PARTITION BY station_id ORDER BY fetched_at))
            SELECT median(reported_lag_min) AS median_reported_lag_min,
                   avg((bikes <> prev_bikes)::INT) AS share_steps_bikes_changed,
                   avg((last_reported <> prev_reported)::INT) AS share_steps_reported_changed,
                   avg((last_reported = prev_reported)::INT) FILTER (bikes <> prev_bikes)
                       AS share_changes_without_new_report
            FROM x WHERE prev_bikes IS NOT NULL"""),
    }


def main():
    con = load_snapshots()
    for name, df in quality_report(con).items():
        print(f"\n## {name}\n")
        print(df.round(4).to_markdown(index=False, floatfmt=".4g"))


if __name__ == "__main__":
    main()
