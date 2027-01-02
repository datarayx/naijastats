"""Crude oil: Bonny Light price, Nigeria's production and exports, from the Central Bank of Nigeria.

Sources: the public JSON feeds behind CBN's pages
https://www.cbn.gov.ng/rates/crudeoil.html (monthly from January 2006: price, production, exports)
and https://www.cbn.gov.ng/rates/DailyCrude.html (daily price from October 2009).

Prices are Bonny Light in US dollars per barrel; production and exports are in million barrels per
day, as CBN labels them. naijastats never changes a published figure: when CBN lists a day twice,
its later entry is kept, and daily prices that look like keying errors are flagged in ``suspect``.
"""

from __future__ import annotations

import pandas as pd

from naijastats._dates import between
from naijastats._http import NaijaDataError, get_json
from naijastats._provenance import describe, with_source

MONTHLY_URL = "https://www.cbn.gov.ng/api/GetAllCrudeOilPrices"
DAILY_URL = "https://www.cbn.gov.ng/api/GetAllDailyCrude"
DAILY_PAGE = "https://www.cbn.gov.ng/rates/DailyCrude.html"

# A daily price is flagged when it is more than this factor away from the median of the
# surrounding week (3 published days either side). Catches entries such as 28.11 among days at
# about 82 (28 Dec 2022), without flagging the genuine April 2020 crash, when prices fell over weeks.
SPIKE_FACTOR = 1.5
_WINDOW = 7


def _records(url: str) -> pd.DataFrame:
    data = get_json(url, timeout=60)
    if not isinstance(data, list):
        raise NaijaDataError(f"Unexpected CBN response from {url}: expected a list of records")
    return pd.DataFrame.from_records(data)


def _require(df: pd.DataFrame, fields, url: str) -> None:
    missing = set(fields) - set(df.columns)
    if missing:
        raise NaijaDataError(
            f"Unexpected CBN response from {url}: missing fields {sorted(missing)}"
        )


@with_source("crude_oil")
def crude_oil(start=None, end=None, frequency: str = "monthly") -> pd.DataFrame:
    """Nigeria's crude oil price, production and exports, from CBN.

    Parameters
    ----------
    start, end : str, optional
        Inclusive date bounds, e.g. ``"2020-01"`` or ``"2024-06-30"``.
    frequency : {"monthly", "daily"}
        ``"monthly"`` (from January 2006): ``date, price, production, exports``.
        ``"daily"`` (from October 2009, price only): ``date, price, suspect``.

    Returns
    -------
    pandas.DataFrame
        ``price`` is Bonny Light in US$ per barrel. ``production`` and ``exports`` are in million
        barrels per day. For daily data, ``suspect`` is True where a price is more than 50% away
        from the median of the surrounding week (a likely keying error); values are kept as
        published.
    """
    if frequency not in ("monthly", "daily"):
        raise ValueError("frequency must be 'monthly' or 'daily'")

    if frequency == "monthly":
        cols = ["date", "price", "production", "exports"]
        raw = _records(MONTHLY_URL)
        if raw.empty:
            return pd.DataFrame(columns=cols)
        _require(raw, ["tyear", "tmonth", "crudeOilPrice", "domProd", "crudeOilExp"], MONTHLY_URL)
        df = pd.DataFrame(
            {
                "date": pd.to_datetime(
                    {
                        "year": pd.to_numeric(raw["tyear"], errors="coerce"),
                        "month": pd.to_numeric(raw["tmonth"], errors="coerce"),
                        "day": 1,
                    },
                    errors="coerce",
                ),
                "price": pd.to_numeric(raw["crudeOilPrice"].replace("", None), errors="coerce"),
                "production": pd.to_numeric(raw["domProd"].replace("", None), errors="coerce"),
                "exports": pd.to_numeric(raw["crudeOilExp"].replace("", None), errors="coerce"),
            }
        )
        if "id" in raw.columns:
            df = df.assign(_id=pd.to_numeric(raw["id"], errors="coerce").to_numpy())
            df = df.sort_values("_id", kind="stable").drop(columns="_id")
        df = df.dropna(subset=["date"]).drop_duplicates("date", keep="last")
    else:
        cols = ["date", "price", "suspect"]
        describe(source_url=DAILY_PAGE)
        raw = _records(DAILY_URL)
        if raw.empty:
            return pd.DataFrame(columns=cols)
        _require(raw, ["postDate", "crudeOilPrice"], DAILY_URL)
        if "id" in raw.columns:
            # when CBN lists a day twice, its later entry (higher id) is its correction
            raw = raw.assign(_id=pd.to_numeric(raw["id"], errors="coerce")).sort_values(
                "_id", kind="stable"
            )
        df = pd.DataFrame(
            {
                "date": pd.to_datetime(raw["postDate"], format="%d/%m/%Y", errors="coerce"),
                "price": pd.to_numeric(raw["crudeOilPrice"].replace("", None), errors="coerce"),
            }
        )
        df = df.dropna(subset=["date", "price"]).drop_duplicates("date", keep="last")
        df = df.sort_values("date").reset_index(drop=True)
        local = df["price"].rolling(_WINDOW, center=True, min_periods=3).median()
        ratio = df["price"] / local
        df["suspect"] = (
            ((ratio > SPIKE_FACTOR) | (ratio < 1 / SPIKE_FACTOR)).fillna(False).astype(bool)
        )

    df = between(df, start, end)
    return df[cols].sort_values("date").reset_index(drop=True)
