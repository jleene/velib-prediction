import json, re, sys, unicodedata
import pandas as pd

st = json.load(open(sys.argv[1]))["data"]["stations"]

def norm(x):  # ignore espaces, casse, accents, ponctuation (point final, tiret...)
    x = unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", x).strip()

ids = {str(s["stationCode"]) for s in st} | {str(s["station_id"]) for s in st}
names = {s["name"] for s in st}
names_n = {norm(n) for n in names}

df = pd.read_parquet("hourly_history.parquet")
u = pd.Series(df.station_id.unique())
good = set(u[u.isin(ids) | u.isin(names) | u.map(norm).isin(names_n)])
out = df[df.station_id.isin(good)]
print("lignes", len(df), "->", len(out), "| identifiants", len(good), "sur", len(u))
out.to_parquet("hourly_history_filtered.parquet", index=False)
