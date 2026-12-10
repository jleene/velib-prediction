"""Paths and the fixed time split shared by every notebook and script."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Data lives outside git. Point VELIB_DATA_DIR at the folder holding
# hourly_history.parquet (and later the VM exports); defaults to <repo>/data.
DATA_DIR = Path(os.environ.get("VELIB_DATA_DIR", ROOT / "data"))
HOURLY_HISTORY = DATA_DIR / "hourly_history.parquet"

# 2020-21 period: the only stretch of the history with full hourly coverage.
PERIOD_START = "2020-11-26"
PERIOD_END = "2021-04-09"

# Time split. Never tune anything on TEST.
TRAIN_END = "2021-02-14"
VAL_START, VAL_END = "2021-02-15", "2021-02-28"
TEST_START, TEST_END = "2021-03-01", "2021-04-09"

HORIZONS = [1, 3, 6, 12, 24]

# VM exports: a folder holding data/YYYY-MM-DD.parquet and info/YYYY-MM-DD.json.gz,
# as produced by collector/export.py.
VM_DIR = Path(os.environ.get("VELIB_VM_DIR", DATA_DIR / "vm"))
