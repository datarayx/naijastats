"""Analysis helpers: real terms, rebasing, growth rates, naira/dollar conversion and state joins.

They work on any DataFrame, not only naijastats output, and always return a copy with a new
column; the original numbers are never changed.

>>> import naijastats as ns
>>> faac = ns.faac(item="total_net", start="2025-01")
>>> faac = ns.deflate(faac)                 # adds value_real (prices of the latest CPI month)
>>> faac = ns.to_usd(faac)                  # adds value_usd (CBN central rate, monthly average)
>>> faac = ns.merge_states(faac)            # adds capital, zone and ISO code
"""

from __future__ import annotations

import re
import warnings
from collections.abc import Iterable

import pandas as pd

from naijastats._deprecated import renamed_options
from naijastats.states import states as _states

# extra spellings seen in NBS, CBN, OAGF, DHS and UNICEF tables (keys: upper case, letters only)
_ALIASES = {
    "NASSARAWA": "Nasarawa",
    "FCT": "Federal Capital Territory",
    "FCTABUJA": "Federal Capital Territory",
    "ABUJA": "Federal Capital Territory",
    "ABUJAFCT": "Federal Capital Territory",
    "FEDERALCAPITALTERRITORYABUJA": "Federal Capital Territory",
    "FEDERALCAPITALTERRITORYFCT": "Federal Capital Territory",
}

_KINDS = {"mom": 1, "qoq": 3, "yoy": 12}


# --------------------------------------------------------------------------- state names


def _key(name: str) -> str:
    s = str(name).upper().strip()
    s = re.sub(r"\bSTATE\b", "", s)
    return re.sub(r"[^A-Z]", "", s)


def _lookup() -> dict[str, str]:
    table = {_key(s): s for s in _states()["state"]}
    table.update(_ALIASES)
    return table


def state_name(names, errors: str = "keep"):
    """Standardise state names to the official names used by ``ns.states()``.

    Handles case, extra spaces and hyphens, a trailing "State", and spellings such as
    "NASSARAWA", "FCT", "FCT Abuja" and "Akwa-Ibom".

    Parameters
    ----------
    names : str, list or pandas.Series
    errors : {"keep", "coerce", "raise"}
        What to do with a name that is not a state: keep it as given, turn it into a missing
        value, or raise ``ValueError``.

    Returns
    -------
    str or pandas.Series (same index as the input Series)
    """
    if errors not in ("keep", "coerce", "raise"):
        raise ValueError('errors must be "keep", "coerce" or "raise"')
    table = _lookup()

    def one(x):
        if x is None or (isinstance(x, float) and pd.isna(x)):
            return x
        found = table.get(_key(x))
        if found is not None:
            return found
        if errors == "raise":
            raise ValueError(f"{x!r} is not a Nigerian state or the FCT")
        return pd.NA if errors == "coerce" else x

    if isinstance(names, str):
        return one(names)
    series = names if isinstance(names, pd.Series) else pd.Series(list(names))
    return series.map(one)


def merge_states(
    left: pd.DataFrame,
    right: pd.DataFrame | None = None,
    on: str = "state",
    left_on: str | None = None,
    right_on: str | None = None,
    how: str = "left",
    **kwargs,
) -> pd.DataFrame:
    """Join two tables by state, after standardising the state names on both sides.

    Parameters
    ----------
    left, right : pandas.DataFrame
        ``right`` defaults to ``ns.states()``, which adds each state's capital, zone and
        ISO code.
    on, left_on, right_on : str
        The state columns (``"state"`` by default).
    how : str
        As in ``pandas.merge``. Other keyword arguments go to ``pandas.merge`` too.

    Returns
    -------
    pandas.DataFrame
        The joined table, with official state names. Names on the left that are not states
        (for example "Soku" in FAAC) or that found no match are listed in a warning.
    """
    if right is None:
        right = _states()
    lcol, rcol = left_on or on, right_on or on
    for frame, col, side in ((left, lcol, "left"), (right, rcol, "right")):
        if col not in frame.columns:
            raise KeyError(f"{side} table has no column {col!r}; pass {side}_on=")
    left = left.assign(**{lcol: state_name(left[lcol]).to_numpy()})
    right = right.assign(**{rcol: state_name(right[rcol]).to_numpy()})
    official = set(_states()["state"])
    names = pd.Series(left[lcol].dropna().unique())
    not_states = sorted(n for n in names if n not in official)
    unmatched = sorted(n for n in names if n in official and n not in set(right[rcol]))
    notes = []
    if not_states:
        notes.append(f"not states: {', '.join(map(str, not_states))}")
    if unmatched:
        notes.append(f"no match on the right: {', '.join(unmatched)}")
    if notes:
        warnings.warn("merge_states: " + "; ".join(notes), UserWarning, stacklevel=2)
    keys = {"on": lcol} if lcol == rcol else {"left_on": lcol, "right_on": rcol}
    out = left.merge(right, how=how, **keys, **kwargs)
    out.attrs = dict(left.attrs)  # to_usd() and deflate() read the frequency from here
    return out


# --------------------------------------------------------------------------- dates and inputs


def _date_column(df: pd.DataFrame, date: str | None) -> str:
    if date is not None:
        if date not in df.columns:
            raise KeyError(f"no column {date!r}")
        return date
    for c in ("date", "month", "year"):
        if c in df.columns:
            return c
    raise KeyError('no date column found; pass date= (looked for "date", "month", "year")')


def _as_dates(s: pd.Series) -> pd.Series:
    """Timestamps from timestamps, 'YYYY-MM' strings or integer years."""
    if pd.api.types.is_integer_dtype(s) or (
        pd.api.types.is_float_dtype(s) and s.dropna().mod(1).eq(0).all() and s.max() < 3000
    ):
        return pd.to_datetime(s.astype("Int64").astype(str), format="%Y", errors="coerce")
    return pd.to_datetime(s)


def _frame(data, value: str):
    """Accept a DataFrame, or a Series with a date index; return (frame, was_series)."""
    if isinstance(data, pd.Series):
        df = data.rename(value).rename_axis("date").reset_index()
        return df, True
    if not isinstance(data, pd.DataFrame):
        raise TypeError("expected a pandas DataFrame or Series")
    if value not in data.columns:
        raise KeyError(f"no column {value!r}; pass value=")
    return data.copy(), False


_FREQUENCIES = {
    "auto": "auto",
    "daily": "day",
    "monthly": "month",
    "quarterly": "quarter",
    "annual": "year",
}


def _span(how: str, dcol: str, when: pd.Series, attrs: dict, stacklevel: int) -> str:
    """How long each row lasts: "day", "month", "quarter" or "year".

    Annual and quarterly figures are dated on the first day of their period, so the dates alone
    cannot tell 2024 from January 2024. naijastats' own tables say which in ``attrs``; a table
    from elsewhere that looks annual or quarterly gets a warning.
    """
    if how != "auto":
        return how
    if dcol == "year":
        return "year"
    days = when.dropna().drop_duplicates().sort_values()
    if not len(days):
        return "day"
    first = (days.dt.day == 1).all() and (days == days.dt.normalize()).all()
    annual = first and (days.dt.month == 1).all()
    quarterly = first and days.dt.month.isin([1, 4, 7, 10]).all()
    told = str(attrs.get("frequency") or "").lower()
    if told in ("annual", "yearly") and annual:
        return "year"
    if told == "quarterly" and quarterly:
        return "quarter"
    if told == "monthly" and first:
        return "month"
    months = days.dt.year * 12 + days.dt.month
    looks = (
        "annual"
        if annual and len(days) > 1
        else "quarterly"
        if quarterly and len(days) > 2 and (months.diff().dropna() == 3).all()
        else None
    )
    if looks:
        warnings.warn(
            f"the dates look {looks}, but each row was treated as a single month. "
            f"If the figures are {looks}, pass "
            'frequency="annual" or frequency="quarterly"',
            UserWarning,
            stacklevel=stacklevel,
        )
    if dcol == "month" or (first and days.diff().dropna().ge(pd.Timedelta(days=28)).all()):
        return "month"
    return "day"


_FREQ = {"month": "M", "quarter": "Q", "year": "Y"}


def _period_means(
    series: pd.Series, when: pd.Series, span: str, what: str, stacklevel: int
) -> pd.Series:
    """Average of a date-indexed series over the month, quarter or year of each row."""
    freq = _FREQ[span]
    periods = when.dt.to_period(freq)
    groups = series.groupby(series.index.to_period(freq))
    means = groups.mean()
    if span != "month" and groups.size().max() > 1:  # one value per period is already an average
        dates = pd.Series(series.index, index=series.index).groupby(series.index.to_period(freq))
        slack = pd.Timedelta(days=31)
        partial = (dates.min() - means.index.start_time > slack) | (
            means.index.end_time - dates.max() > slack
        )
        used = sorted(set(partial.index[partial]) & set(periods.dropna()))
        if used:
            warnings.warn(
                f"the {what} covers only part of {', '.join(map(str, used))}, so the average for "
                "that period is incomplete",
                UserWarning,
                stacklevel=stacklevel,
            )
    return periods.map(means).astype(float)


def _out(df: pd.DataFrame, name: str, was_series: bool):
    if was_series:
        return df.set_index("date")[name]
    return df


def _month(s: pd.Series) -> pd.Series:
    return s.dt.to_period("M").dt.to_timestamp()


def _base_value(series: pd.Series, base, what: str) -> float:
    """Value of a date-indexed series at a base month ('2025-06') or year average ('2024')."""
    base_s = str(base)
    if re.fullmatch(r"\d{4}", base_s):
        part = series[series.index.year == int(base_s)].dropna()
        if part.empty:
            raise ValueError(f"no {what} for the base year {base_s}")
        return float(part.mean())
    ts = pd.Timestamp(base_s)
    ts = pd.Timestamp(year=ts.year, month=ts.month, day=1)
    if ts not in series.index or pd.isna(series.loc[ts]):
        raise ValueError(f"no {what} for the base month {ts:%Y-%m}")
    return float(series.loc[ts])


# --------------------------------------------------------------------------- deflate


def _cpi_series(cpi, measure: str) -> pd.Series:
    if cpi is None:
        from naijastats.nbs import inflation

        cpi = inflation(measure=measure)
    if isinstance(cpi, pd.DataFrame):
        # "index" was the column name before 0.14
        col = next((c for c in ("cpi", "index", "value") if c in cpi.columns), None)
        if col is None:
            raise KeyError('cpi table needs a "cpi" or "value" column')
        cpi = pd.Series(cpi[col].to_numpy(), index=_as_dates(cpi[_date_column(cpi, None)]))
    if not isinstance(cpi, pd.Series):
        raise TypeError("cpi must be a DataFrame, a Series with a date index, or None")
    cpi = cpi.dropna().astype(float)
    cpi.index = _as_dates(pd.Series(cpi.index))
    cpi.index = _month(pd.Series(cpi.index))
    return cpi.groupby(level=0).last()


@renamed_options(
    {"period": "frequency"},
    {"frequency": {"month": "monthly", "quarter": "quarterly", "year": "annual"}},
)
def deflate(
    data,
    value: str = "value",
    date: str | None = None,
    base=None,
    measure: str = "headline",
    cpi=None,
    frequency: str = "auto",
    name: str | None = None,
):
    """Turn naira amounts into real terms (constant prices) with the CPI.

    ``real = value x CPI(base) / CPI(period of the row)``.

    Parameters
    ----------
    data : pandas.DataFrame, or Series with a date index
    value : str
        Column with naira amounts.
    date : str, optional
        Date column; default ``"date"``, else ``"month"``, else ``"year"``.
    base : str, optional
        The prices to express everything in: a month (``"2025-06"``) or a year
        (``"2024"``, the year's average CPI). Default: the latest month in the CPI, or its latest
        quarter or year when rows are matched by quarter or year.
    measure : str
        NBS CPI measure when ``cpi`` is not given: ``"headline"``, ``"food"``, ``"core"``.
    cpi : DataFrame or Series, optional
        Your own price index instead of NBS's: a Series with a date index, or a table with a
        date/month/year column and a ``cpi`` or ``value`` column (for example the World
        Bank annual CPI, ``ns.world_bank("cpi")``, for years before 2023).
    frequency : {"auto", "monthly", "quarterly", "annual"}
        Match each row to the CPI of its month, or to the average CPI of its quarter or year.
        ``"auto"`` uses the year for a ``year`` column and for annual tables from naijastats, the
        quarter for its quarterly tables (such as ``ns.gdp(frequency="quarterly")``), and
        otherwise the month. It warns if the dates of another table look annual or quarterly.
    name : str, optional
        Name of the new column. Default ``"<value>_real"``.

    Returns
    -------
    DataFrame (or Series) with the new column. Rows outside the CPI's coverage get a missing
    value and a warning. NBS's CPI (base 2024 = 100) starts in January 2023.
    """
    if frequency not in ("auto", "monthly", "quarterly", "annual"):
        raise ValueError('frequency must be "auto", "monthly", "quarterly" or "annual"')
    df, was_series = _frame(data, value)
    dcol = _date_column(df, date)
    name = name or f"{value}_real"
    index = _cpi_series(cpi, measure)
    when = _as_dates(df[dcol])
    span = _span(_FREQUENCIES[frequency], dcol, when, data.attrs, stacklevel=4)
    span = "month" if span == "day" else span
    row_cpi = _period_means(index, when, span, "CPI", stacklevel=4)
    if base is None:
        base_cpi = float(index.groupby(index.index.to_period(_FREQ[span])).mean().iloc[-1])
    else:
        base_cpi = _base_value(index, base, "CPI")
    missing = int(row_cpi.isna().sum() - when.isna().sum())
    if missing:
        warnings.warn(
            f"deflate: {missing} row(s) fall outside the CPI ({index.index.min():%Y-%m} to "
            f"{index.index.max():%Y-%m}) and were left missing",
            UserWarning,
            stacklevel=3,
        )
    df[name] = df[value].astype(float) * base_cpi / row_cpi.to_numpy(dtype=float)
    return _out(df, name, was_series)


# --------------------------------------------------------------------------- naira and dollars


def _fx_series(fx, currency: str, rate: str, lo: pd.Timestamp, hi: pd.Timestamp) -> pd.Series:
    if fx is None:
        from naijastats.cbn import exchange_rates

        raw = exchange_rates(
            currency,
            start=(lo - pd.Timedelta(days=15)).strftime("%Y-%m-%d"),
            end=hi.strftime("%Y-%m-%d"),
        )
        if "suspect" in raw.columns:
            raw = raw[~raw["suspect"].fillna(False).astype(bool)]
        if raw.empty:
            raise ValueError(f"CBN has no {currency} rates for {lo:%Y-%m-%d} to {hi:%Y-%m-%d}")
        fx = pd.Series(raw[rate].to_numpy(dtype=float), index=pd.to_datetime(raw["date"]))
    elif isinstance(fx, pd.DataFrame):
        col = rate if rate in fx.columns else "rate" if "rate" in fx.columns else None
        if col is None:
            raise KeyError(f'fx table needs a {rate!r} or "rate" column')
        fx = pd.Series(fx[col].to_numpy(dtype=float), index=_as_dates(fx[_date_column(fx, None)]))
    fx = fx.dropna().astype(float)
    fx.index = pd.to_datetime(fx.index)
    return fx.groupby(level=0).last().sort_index()


def _convert(data, value, date, currency, rate, frequency, fx, name, multiply: bool, suffix: str):
    if frequency not in _FREQUENCIES:
        raise ValueError(f"frequency must be one of {', '.join(map(repr, _FREQUENCIES))}")
    if rate not in ("buying", "central", "selling"):
        raise ValueError('rate must be "buying", "central" or "selling"')
    df, was_series = _frame(data, value)
    dcol = _date_column(df, date)
    name = name or f"{value}_{suffix}"
    when = _as_dates(df[dcol])
    span = _span(_FREQUENCIES[frequency], dcol, when, data.attrs, stacklevel=5)
    if span == "month" and dcol == "year":
        span = "year"  # a year has no month to average over
    lo, hi = when.min(), when.max()
    if span != "day" and not pd.isna(hi):
        lo = lo.to_period(_FREQ[span]).start_time
        hi = hi.to_period(_FREQ[span]).end_time.normalize()
    rates = _fx_series(fx, currency, rate, lo, hi)
    if span != "day":
        row_rate = _period_means(rates, when, span, "exchange rate series", stacklevel=5)
    else:  # daily: the latest rate on or before each date (weekends use Friday's rate)
        order = when.sort_values()
        lookup = pd.DataFrame({"_d": order.to_numpy()}, index=order.index).dropna()
        matched = pd.merge_asof(
            lookup.rename_axis("_i").reset_index(),
            pd.DataFrame({"_d": rates.index, "_r": rates.to_numpy()}),
            on="_d",
            direction="backward",
            tolerance=pd.Timedelta(days=10),
        ).set_index("_i")["_r"]
        row_rate = matched.reindex(df.index)
    missing = int(row_rate.isna().sum() - when.isna().sum())
    if missing:
        warnings.warn(
            f"{missing} row(s) have no exchange rate and were left missing",
            UserWarning,
            stacklevel=4,
        )
    v = df[value].astype(float).to_numpy()
    r = row_rate.to_numpy(dtype=float)
    df[name] = v * r if multiply else v / r
    return _out(df, name, was_series)


_OLD_HOW = {"renamed": {"how": "frequency"}, "values": {"frequency": {"yearly": "annual"}}}


@renamed_options(**_OLD_HOW)
def to_usd(
    data,
    value: str = "value",
    date: str | None = None,
    currency: str = "USD",
    rate: str = "central",
    frequency: str = "auto",
    fx=None,
    name: str | None = None,
):
    """Convert naira amounts to US dollars (or another currency) at CBN official rates.

    Parameters
    ----------
    data : pandas.DataFrame, or Series with a date index
    value, date : str
        The naira column and the date column (default ``"date"``, ``"month"`` or ``"year"``).
    currency : str
        Any currency ``ns.exchange_rates()`` knows, e.g. ``"USD"``, ``"GBP"``, ``"EUR"``.
    rate : {"central", "buying", "selling"}
    frequency : {"auto", "daily", "monthly", "quarterly", "annual"}
        ``"daily"``: the CBN rate of that day (or the last rate before it, for weekends and
        holidays). ``"monthly"``, ``"quarterly"``, ``"annual"``: the average rate of that month,
        quarter or year. ``"auto"`` uses the year for a ``year`` column and for annual tables from
        naijastats, the quarter for its quarterly tables (such as
        ``ns.gdp(frequency="quarterly")``), the month when the dates are months, and otherwise
        the day. It warns if the dates of another table look annual or quarterly.
    fx : DataFrame or Series, optional
        Your own naira-per-currency rates instead of CBN's: a Series with a date index, or a
        table with a date column and a ``rate`` (or ``central``) column.
    name : str, optional
        New column name. Default ``"<value>_usd"`` (``"<value>_<currency>"`` for others).
    """
    suffix = (
        "usd" if currency.upper() in ("USD", "US DOLLAR") else currency.lower().replace(" ", "_")
    )
    return _convert(
        data, value, date, currency, rate, frequency, fx, name, multiply=False, suffix=suffix
    )


@renamed_options(**_OLD_HOW)
def to_naira(
    data,
    value: str = "value",
    date: str | None = None,
    currency: str = "USD",
    rate: str = "central",
    frequency: str = "auto",
    fx=None,
    name: str | None = None,
):
    """Convert US-dollar (or other currency) amounts to naira at CBN official rates.

    The reverse of :func:`to_usd`, with the same parameters. New column: ``"<value>_ngn"``.
    """
    return _convert(
        data, value, date, currency, rate, frequency, fx, name, multiply=True, suffix="ngn"
    )


# --------------------------------------------------------------------------- rebase and growth


def _groups(df: pd.DataFrame, by, dcol: str) -> list[str]:
    by = [] if by is None else [by] if isinstance(by, str) else list(by)
    for c in by:
        if c not in df.columns:
            raise KeyError(f"no column {c!r} in by=")
    if df.duplicated([*by, dcol]).any():
        candidates = [
            c
            for c in df.columns
            if c not in (dcol, *by)
            and not pd.api.types.is_numeric_dtype(df[c])
            and not pd.api.types.is_datetime64_any_dtype(df[c])
        ]
        hint = f" Try by={candidates!r}." if candidates else ""
        raise ValueError(
            f"several rows share the same {dcol}{' within a group' if by else ''}, so it is not "
            f"clear which series each row belongs to.{hint}"
        )
    return by


def rebase(
    data,
    value: str = "value",
    date: str | None = None,
    base=None,
    by: str | Iterable[str] | None = None,
    name: str | None = None,
):
    """Re-index a series so that the base period equals 100.

    Parameters
    ----------
    base : str, optional
        A month (``"2024-01"``), a day (``"2024-01-15"``, daily data) or a year (``"2024"``,
        the year's average). Default: each series' first period.
    by : str or list of str, optional
        Columns that identify separate series in a long table (e.g. ``"state"``,
        ``["state", "measure"]``). Each series is rebased on its own.
    name : str, optional
        New column name. Default ``"<value>_index"``.
    """
    df, was_series = _frame(data, value)
    dcol = _date_column(df, date)
    by = _groups(df, by, dcol)
    name = name or f"{value}_index"
    when = _as_dates(df[dcol])
    base_s = None if base is None else str(base)

    def base_of(idx) -> float:
        s = pd.Series(
            df.loc[idx, value].astype(float).to_numpy(), index=when.loc[idx].to_numpy()
        ).sort_index()
        s = s.dropna()
        if s.empty:
            return float("nan")
        if base_s is None:
            return float(s.iloc[0])
        if re.fullmatch(r"\d{4}", base_s):
            part = s[s.index.year == int(base_s)]
        elif re.fullmatch(r"\d{4}-\d{2}", base_s):
            ts = pd.Timestamp(base_s)
            part = s[(s.index.year == ts.year) & (s.index.month == ts.month)]
        else:
            part = s[s.index == pd.Timestamp(base_s)]
        return float(part.mean()) if len(part) else float("nan")

    groups = [g.index for _, g in df.groupby(by, dropna=False)] if by else [df.index]
    bases = pd.Series(index=df.index, dtype=float)
    for idx in groups:
        bases.loc[idx] = base_of(idx)
    if bases.isna().all():
        raise ValueError(f"no value for the base period {base_s}")
    if bases.isna().any():
        warnings.warn(
            "rebase: some series have no value in the base period and were left missing",
            UserWarning,
            stacklevel=2,
        )
    df[name] = 100 * df[value].astype(float) / bases
    return _out(df, name, was_series)


def growth(
    data,
    value: str = "value",
    date: str | None = None,
    kind: str = "yoy",
    by: str | Iterable[str] | None = None,
    name: str | None = None,
):
    """Percentage growth against the same series one month, one quarter or one year earlier.

    Rows are matched by date, not by position, so a missing month gives a missing growth rate
    instead of comparing with the wrong month.

    Parameters
    ----------
    kind : {"yoy", "mom", "qoq"}
        Year-on-year (12 months; one year for a year column), month-on-month, or
        quarter-on-quarter (3 months).
    by : str or list of str, optional
        Columns that identify separate series in a long table.
    name : str, optional
        New column name. Default ``"<value>_<kind>_pct"``.
    """
    if kind not in _KINDS:
        raise ValueError('kind must be "yoy", "mom" or "qoq"')
    df, was_series = _frame(data, value)
    dcol = _date_column(df, date)
    by = _groups(df, by, dcol)
    name = name or f"{value}_{kind}_pct"
    when = _as_dates(df[dcol])
    key = pd.DataFrame({c: df[c] for c in by})
    key["_when"] = when
    earlier = key.copy()
    earlier["_when"] = when + pd.DateOffset(months=_KINDS[kind])
    earlier["_prev"] = df[value].astype(float)
    merged = (
        key.rename_axis("_i")
        .reset_index()
        .merge(earlier, on=[*by, "_when"], how="left")
        .set_index("_i")
    )
    prev = merged["_prev"].reindex(df.index)
    df[name] = 100 * (df[value].astype(float) / prev - 1)
    return _out(df, name, was_series)


__all__ = ["deflate", "growth", "merge_states", "rebase", "state_name", "to_naira", "to_usd"]
