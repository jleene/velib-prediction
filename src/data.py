"""Load the 2020-21 hourly history into DuckDB."""
import duckdb

from src.config import HOURLY_HISTORY, PERIOD_END, PERIOD_START


def load_hourly(con=None, path=HOURLY_HISTORY):
    """Create table `h` (one row per station and hour) and return the connection.

    `t` is an integer hour index, so "k hours earlier" is a plain `t - k` join.
    A row exists only if the station was observed that hour: a missing lag
    stays missing instead of silently pointing at another hour.
    """
    con = con or duckdb.connect()
    con.execute(f"""
        CREATE OR REPLACE TABLE h AS
        SELECT station_id, date, hour,
               dayofweek(date) AS dow,
               (date_diff('hour', TIMESTAMP '2020-01-01', date::TIMESTAMP) + hour)::INTEGER AS t,
               fill_rate,
               has_velib::INTEGER AS has_bike,
               has_place::INTEGER AS has_dock
        FROM read_parquet('{path}')
        WHERE date BETWEEN '{PERIOD_START}' AND '{PERIOD_END}'
    """)
    return con
