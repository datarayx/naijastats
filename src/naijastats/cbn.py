"""Central Bank of Nigeria (CBN) official exchange rates.

Sources: the public JSON feeds behind the CBN website's exchange-rate page.

* https://www.cbn.gov.ng/api/GetAllExchangeRatesGRAPH - the latest few weeks (small, fast).
* https://www.cbn.gov.ng/api/GetAllExchangeRates?format=json - the full archive of daily
  official rates from December 2001 (about 8 MB; fetched only when you ask for older dates,
  then kept for the rest of the session).

Rates are naira per unit of foreign currency, as published. naijastats tidies the archive's
labels (stray spaces and tabs, a few old currency names) and keeps CBN's latest entry when a
date appears twice, but never changes a published rate: rows that look like keying errors are
flagged in the ``suspect`` column instead.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

import pandas as pd

from naijastats._dates import between, bounds
from naijastats._deprecated import renamed_options
from naijastats._http import NaijaDataError, get_json
from naijastats._provenance import remembered, with_source

CBN_RATES_URL = "https://www.cbn.gov.ng/api/GetAllExchangeRatesGRAPH"
CBN_ARCHIVE_URL = "https://www.cbn.gov.ng/api/GetAllExchangeRates"

# Friendly aliases -> the currency labels CBN uses.
CURRENCY_ALIASES = {
    "USD": "US DOLLAR",
    "GBP": "POUNDS STERLING",
    "EUR": "EURO",
    "CHF": "SWISS FRANC",
    "JPY": "YEN",
    "CNY": "YUAN/RENMINBI",
    "ZAR": "SOUTH AFRICAN RAND",
    "SAR": "RIYAL",
    "AED": "UAE DIRHAM",
    "DKK": "DANISH KRONA",
    "XOF": "CFA",
    "XDR": "SDR",
}

# Old or variant labels in the CBN archive -> the label CBN uses today.
LABEL_FIXES = {
    "POUND STERLING": "POUNDS STERLING",
    "DANISH KRONER": "DANISH KRONA",
    "JAPANESE YEN": "YEN",
}
# Rows in the archive that are not exchange rates for a foreign currency.
DROP_LABELS = {"NAIRA", "POESO"}

# A rate is flagged as a likely keying error when it differs by more than this factor from the
# median of the surrounding week (3 published days either side), e.g. 1376.80 among days at
# about 136.80. A median is unaffected by a genuine step change such as a devaluation.
SPIKE_FACTOR = 1.3
_SPIKE_WINDOW = 7

_COLUMNS = ["date", "currency", "buying", "central", "selling", "suspect"]


def _normalise_currency(name: str) -> str:
    key = name.strip().upper()
    return CURRENCY_ALIASES.get(key, key)


def _clean_label(name) -> str:
    label = re.sub(r"\s+", " ", str(name)).strip().upper()
    return LABEL_FIXES.get(label, label)


def _flag_suspect(df: pd.DataFrame) -> pd.Series:
    """True where buying/central/selling are out of order, or central is far from the local median."""
    out_of_order = ~((df["buying"] <= df["central"]) & (df["central"] <= df["selling"]))
    local = df.groupby("currency")["central"].transform(
        lambda x: x.rolling(_SPIKE_WINDOW, center=True, min_periods=3).median()
    )
    ratio = df["central"] / local
    spike = (ratio > SPIKE_FACTOR) | (ratio < 1 / SPIKE_FACTOR)
    return (out_of_order | spike).fillna(False).astype(bool)


def _to_frame(records: list[dict]) -> pd.DataFrame:
    if not isinstance(records, list):
        raise NaijaDataError("Unexpected CBN response: expected a list of rate records")
    if not records:
        return pd.DataFrame(columns=_COLUMNS)
    df = pd.DataFrame.from_records(records)
    missing = {"currency", "ratedate", "buyingrate", "centralrate", "sellingrate"} - set(df.columns)
    if missing:
        raise NaijaDataError(f"Unexpected CBN response: missing fields {sorted(missing)}")
    if "id" in df.columns:
        # when a date appears twice, CBN's later entry (higher id) is its correction
        df = df.assign(_id=pd.to_numeric(df["id"], errors="coerce")).sort_values(
            "_id", kind="stable"
        )
    out = pd.DataFrame(
        {
            "date": pd.to_datetime(df["ratedate"], errors="coerce"),
            "currency": df["currency"].map(_clean_label),
            "buying": pd.to_numeric(df["buyingrate"], errors="coerce"),
            "central": pd.to_numeric(df["centralrate"], errors="coerce"),
            "selling": pd.to_numeric(df["sellingrate"], errors="coerce"),
        }
    )
    out = out[~out["currency"].isin(DROP_LABELS)]
    out = out.dropna(subset=["date"]).drop_duplicates(subset=["date", "currency"], keep="last")
    out = out.sort_values(["currency", "date"]).reset_index(drop=True)
    out["suspect"] = _flag_suspect(out)
    return out


@remembered(maxsize=1)
def _archive() -> pd.DataFrame:
    return _to_frame(get_json(CBN_ARCHIVE_URL, params={"format": "json"}, timeout=120))


@renamed_options({"value": "rate"})
@with_source("exchange_rates")
def exchange_rates(
    currency: str | Iterable[str] | None = None,
    start: str | None = None,
    end: str | None = None,
    wide: bool = False,
    rate: str = "central",
) -> pd.DataFrame:
    """Official CBN exchange rates (naira per unit of foreign currency).

    Parameters
    ----------
    currency : str or list of str, optional
        CBN label (e.g. ``"US DOLLAR"``) or ISO code alias (e.g. ``"USD"``).
        Defaults to all currencies.
    start, end : str, optional
        Inclusive date bounds, e.g. ``"2026-11-01"``. Without ``start`` you get the latest few
        weeks. A ``start`` before that window (as early as ``"2001-12-10"``) reads the full CBN
        archive (about 8 MB, downloaded once per session).
    wide : bool, default False
        If True, return one column per currency (dates as index) holding ``rate``.
    rate : {"buying", "central", "selling"}
        Which rate to use when ``wide=True``.

    Returns
    -------
    pandas.DataFrame
        Long format: ``date, currency, buying, central, selling, suspect``. ``suspect`` is True
        where CBN's published figures look like a keying error (buying/central/selling out of
        order, or a one-day spike); the values themselves are left as published.
    """
    if rate not in {"buying", "central", "selling"}:
        raise ValueError("rate must be 'buying', 'central' or 'selling'")

    df = _to_frame(get_json(CBN_RATES_URL))
    window_start = df["date"].min() if not df.empty else pd.Timestamp.max
    lo, hi = bounds(start, end)
    if (lo is not None and lo < window_start) or (hi is not None and hi < window_start):
        df = _archive()

    if currency is not None:
        wanted = [currency] if isinstance(currency, str) else list(currency)
        wanted = [_normalise_currency(c) for c in wanted]
        known = set(df["currency"])
        unknown = sorted(set(wanted) - known - set(CURRENCY_ALIASES.values()))
        if unknown and known:
            raise ValueError(
                f"Unknown currency {unknown}. Choose from: {', '.join(sorted(known))}. "
                "For a currency CBN no longer publishes, give a start date."
            )
        df = df[df["currency"].isin(wanted)]
    df = between(df, start, end)
    df = df.reset_index(drop=True)

    if wide:
        return df.pivot(index="date", columns="currency", values=rate).sort_index()
    return df


# --------------------------------------------------------------------------- NFEM

CBN_NFEM_URL = "https://www.cbn.gov.ng/api/GetAllNFEM_Rates"

# CBN field -> naijastats column, in the order CBN's page shows them
_NFEM_FIELDS = {
    "weightedAvgRate": "nfem_rate",
    "highestrate": "high",
    "lowestrate": "low",
    "closingrate": "close",
    "simpleAvgRate": "simple_avg",
    "interBank_Total_Turnover": "interbank_turnover_usd",
    "noOfDeals_InterBank": "interbank_deals",
    "nfeM_Total_Turnover": "total_turnover_usd",
    "noOfDeals": "total_deals",
}
NFEM_COLUMNS = ["date", *_NFEM_FIELDS.values()]


@with_source("nfem_rates")
def nfem_rates(start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """Daily Nigerian Foreign Exchange Market (NFEM) rates for the US dollar, from CBN.

    The NFEM rate is the official market rate CBN publishes each business day (a
    volume-weighted average of the day's trades), with the day's high, low, close, simple
    average, number of deals and turnover.

    Parameters
    ----------
    start, end : str, optional
        Inclusive date bounds, e.g. ``"2025-06-01"``. Default: everything CBN publishes
        (from December 2024).

    Returns
    -------
    pandas.DataFrame
        ``date, nfem_rate, high, low, close, simple_avg, interbank_turnover_usd,
        interbank_deals, total_turnover_usd, total_deals``. Rates are naira per US dollar;
        turnover is in US dollars. Deals and turnover are missing (NaN) on days CBN did not
        report them (before March 2026), rather than the placeholder 0 in the CBN feed.
    """
    records = get_json(CBN_NFEM_URL)
    if not isinstance(records, list):
        raise NaijaDataError("Unexpected CBN NFEM response: expected a list of records")
    if not records:
        return pd.DataFrame(columns=NFEM_COLUMNS)
    df = pd.DataFrame.from_records(records)
    missing = {"ratedate", *_NFEM_FIELDS} - set(df.columns)
    if missing:
        raise NaijaDataError(f"Unexpected CBN NFEM response: missing fields {sorted(missing)}")
    if "id" in df.columns:
        df = df.assign(_id=pd.to_numeric(df["id"], errors="coerce")).sort_values(
            "_id", kind="stable"
        )
    out = pd.DataFrame({"date": pd.to_datetime(df["ratedate"], format="%B-%d-%Y", errors="coerce")})
    for field, col in _NFEM_FIELDS.items():
        out[col] = pd.to_numeric(df[field].replace("", None), errors="coerce").to_numpy()
    # the feed shows 0 deals on days when deals and turnover were not reported
    unreported = out["total_turnover_usd"].isna()
    out.loc[unreported, "total_deals"] = float("nan")
    out = out.dropna(subset=["date"]).drop_duplicates("date", keep="last")
    out = between(out, start, end)
    return out.sort_values("date").reset_index(drop=True)


# --------------------------------------------------------------------------- external reserves

CBN_RESERVES_URL = "https://www.cbn.gov.ng/api/GetAllReserves"
RESERVES_COLUMNS = ["date", "gross", "liquid", "blocked", "suspect"]
_RESERVE_FIELDS = {"gross": "gross", "liquid": "liquid", "blocked": "blocked"}


@with_source("reserves")
def reserves(
    start: str | None = None, end: str | None = None, frequency: str = "daily"
) -> pd.DataFrame:
    """Nigeria's external reserves from CBN, daily since April 2006.

    Parameters
    ----------
    start, end : str, optional
        Inclusive date bounds, e.g. ``"2023-01-01"``. Default: everything (from April 2006).
    frequency : {"daily", "monthly"}
        ``"monthly"`` gives the last published day of each month, skipping days flagged as
        suspect.

    Returns
    -------
    pandas.DataFrame
        ``date, gross, liquid, blocked, suspect``, in **billions of US dollars**. ``gross`` is
        the total CBN reports; ``liquid`` is the part readily usable; ``blocked`` is the part
        committed or not available. ``suspect`` is True for a day whose gross figure differs by
        more than a factor of 1.3 from the median of the surrounding week, almost certainly a
        keying error (e.g. US$509bn on 20 November 2007, among days at about US$51bn). The
        published value is kept; filter with ``df[~df["suspect"]]``.

    Notes
    -----
    CBN's own page shows a 30-day moving average; this is the underlying daily series. When a
    date appears twice in the feed, CBN's later entry is kept.
    """
    if frequency not in ("daily", "monthly"):
        raise ValueError("frequency must be 'daily' or 'monthly'")
    records = get_json(CBN_RESERVES_URL, params={"format": "json"}, timeout=90)
    if not isinstance(records, list):
        raise NaijaDataError("Unexpected CBN reserves response: expected a list of records")
    if not records:
        return pd.DataFrame(columns=RESERVES_COLUMNS)
    df = pd.DataFrame.from_records(records)
    missing = {"moveDate", *_RESERVE_FIELDS} - set(df.columns)
    if missing:
        raise NaijaDataError(f"Unexpected CBN reserves response: missing fields {sorted(missing)}")
    if "id" in df.columns:  # later entries win on duplicate dates
        df = df.assign(_id=pd.to_numeric(df["id"], errors="coerce")).sort_values(
            "_id", kind="stable"
        )
    out = pd.DataFrame({"date": pd.to_datetime(df["moveDate"], format="%d/%m/%Y", errors="coerce")})
    for field, col in _RESERVE_FIELDS.items():
        out[col] = pd.to_numeric(df[field].replace("", None), errors="coerce").to_numpy() / 1e9
    out = out.dropna(subset=["date", "gross"]).drop_duplicates("date", keep="last")
    out = out.sort_values("date").reset_index(drop=True)
    med = out["gross"].rolling(_SPIKE_WINDOW, center=True, min_periods=3).median()
    ratio = out["gross"] / med
    out["suspect"] = ((ratio > SPIKE_FACTOR) | (ratio < 1 / SPIKE_FACTOR)).fillna(False)
    out = between(out, start, end)
    if frequency == "monthly":
        ok = out[~out["suspect"]]
        out = (
            ok.groupby(ok["date"].dt.to_period("M"))
            .tail(1)
            .assign(date=lambda d: d["date"].dt.to_period("M").dt.to_timestamp())
        )
    return out[RESERVES_COLUMNS].reset_index(drop=True)
