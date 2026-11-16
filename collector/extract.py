import pandas as pd

df = pd.read_parquet("hourly_history.parquet")   # chemin local ou URL

print(df.head())        # premières lignes