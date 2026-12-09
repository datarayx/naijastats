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
from functools import lru_cache

import pandas as pd

from naijastats._http import NaijaDataError, get_json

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


@lru_cache(maxsize=1)
def _archive() -> pd.DataFrame:
    return _to_frame(get_json(CBN_ARCHIVE_URL, params={"format": "json"}, timeout=120))


def exchange_rates(
    currency: str | Iterable[str] | None = None,
    start: str | None = None,
    end: str | None = None,
    wide: bool = False,
    value: str = "central",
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
        If True, return one column per currency (dates as index) holding ``value``.
    value : {"buying", "central", "selling"}
        Which rate to use when ``wide=True``.

    Returns
    -------
    pandas.DataFrame
        Long format: ``date, currency, buying, central, selling, suspect``. ``suspect`` is True
        where CBN's published figures look like a keying error (buying/central/selling out of
        order, or a one-day spike); the values themselves are left as published.
    """
    if value not in {"buying", "central", "selling"}:
        raise ValueError("value must be 'buying', 'central' or 'selling'")

    df = _to_frame(get_json(CBN_RATES_URL))
    window_start = df["date"].min() if not df.empty else pd.Timestamp.max
    if (start is not None and pd.Timestamp(start) < window_start) or (
        end is not None and pd.Timestamp(end) < window_start
    ):
        df = _archive()

    if currency is not None:
        wanted = [currency] if isinstance(currency, str) else list(currency)
        wanted = [_normalise_currency(c) for c in wanted]
        df = df[df["currency"].isin(wanted)]
    if start is not None:
        df = df[df["date"] >= pd.Timestamp(start)]
    if end is not None:
        df = df[df["date"] <= pd.Timestamp(end)]
    df = df.reset_index(drop=True)

    if wide:
        return df.pivot(index="date", columns="currency", values=value).sort_index()
    return df
