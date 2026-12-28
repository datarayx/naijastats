"""One rule for ``start`` and ``end`` in every function that takes dates."""

from __future__ import annotations

from numbers import Integral

import pandas as pd


def _period(value) -> pd.Period:
    if isinstance(value, Integral):
        if not 1000 <= value <= 9999:
            raise ValueError(f"{value!r} is not a year; write dates as text, e.g. '2024-06-30'")
        value = str(value)
    if isinstance(value, str):
        return pd.Period(value.strip())
    return pd.Period(pd.Timestamp(value), freq="D")


def bounds(start=None, end=None) -> tuple[pd.Timestamp | None, pd.Timestamp | None]:
    """First and last moments covered by ``start`` and ``end``, both inclusive.

    A year (``2024`` or ``"2024"``) or month (``"2024-12"``) means all of it, so as an ``end`` it
    runs to its last day. ``None`` (or ``""``) means no bound.
    """
    lo = None if start is None or start == "" else _period(start).start_time
    hi = None if end is None or end == "" else _period(end).end_time
    return lo, hi


def between(df: pd.DataFrame, start=None, end=None, column: str = "date") -> pd.DataFrame:
    """Rows of ``df`` whose ``column`` falls between ``start`` and ``end``, inclusive."""
    lo, hi = bounds(start, end)
    if lo is not None:
        df = df[df[column] >= lo]
    if hi is not None:
        df = df[df[column] <= hi]
    return df
