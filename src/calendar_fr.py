"""Calendar context for Paris over the 2020-21 period: holidays and Covid rules.

Everything here is known in advance, so it is safe to use at any horizon.
"""
import pandas as pd

PUBLIC_HOLIDAYS = ["2020-12-25", "2021-01-01", "2021-04-05"]

# Zone C (Paris) school holidays, first and last day off.
SCHOOL_HOLIDAYS = [
    ("2020-12-19", "2021-01-03"),
    ("2021-02-13", "2021-02-28"),
]

# Lockdowns in Île-de-France: second national lockdown until Dec 15,
# third (regional) lockdown from March 20.
LOCKDOWNS = [
    ("2020-10-30", "2020-12-14"),
    ("2021-03-20", "2021-05-02"),
]

# Curfew start hour (ends at 6:00). None = no curfew.
CURFEW_FROM = [
    ("2020-12-15", 20),
    ("2021-01-16", 18),
    ("2021-03-20", 19),
]


def _in_ranges(dates, ranges):
    out = pd.Series(False, index=dates.index)
    for start, end in ranges:
        out |= dates.between(pd.Timestamp(start), pd.Timestamp(end))
    return out


def calendar_features(dates):
    """One row per date: is_holiday, is_school_holiday, is_lockdown, curfew_hour.

    curfew_hour is 24 when there is no curfew, so "hour >= curfew_hour" works.
    """
    d = pd.Series(pd.to_datetime(sorted(set(dates))), name="date")
    curfew = pd.Series(24, index=d.index)
    for start, hour in CURFEW_FROM:
        curfew[d >= pd.Timestamp(start)] = hour
    return pd.DataFrame({
        "date": d,
        "is_holiday": d.isin(pd.to_datetime(PUBLIC_HOLIDAYS)).astype("int8"),
        "is_school_holiday": _in_ranges(d, SCHOOL_HOLIDAYS).astype("int8"),
        "is_lockdown": _in_ranges(d, LOCKDOWNS).astype("int8"),
        "curfew_hour": curfew.astype("int8"),
    })
