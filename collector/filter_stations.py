"""Keep only the rows of hourly_history.parquet whose station still exists.

The history identifies stations either by code, by long id or by name, so a row is
kept if its `station_id` matches any of them (names compared without case, accents
or punctuation).

Usage:  python collector/filter_stations.py station_information.json
        -> writes hourly_history_filtered.parquet
"""
import json
import re
import sys
import unicodedata

import pandas as pd

stations = json.load(open(sys.argv[1]))["data"]["stations"]


def normalize(name):
    """Lowercase ASCII, punctuation and extra spaces removed."""
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", name).strip()


ids = {str(s["stationCode"]) for s in stations} | {str(s["station_id"]) for s in stations}
names = {s["name"] for s in stations}
normalized_names = {normalize(n) for n in names}

df = pd.read_parquet("hourly_history.parquet")
seen = pd.Series(df.station_id.unique())
known = set(seen[seen.isin(ids) | seen.isin(names) | seen.map(normalize).isin(normalized_names)])
out = df[df.station_id.isin(known)]
print(f"rows {len(df)} -> {len(out)} | station ids kept {len(known)} of {len(seen)}")
out.to_parquet("hourly_history_filtered.parquet", index=False)
