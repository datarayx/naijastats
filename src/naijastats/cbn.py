"""Central Bank of Nigeria (CBN) official exchange rates.

Source: the public JSON feed behind the CBN website's exchange-rate page,
https://www.cbn.gov.ng/api/GetAllExchangeRatesGRAPH . It returns the
recent window of daily official rates (naira per unit of foreign currency).
For long historical series, see the roadmap in the README.
"""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

from naijastats._http import NaijaDataError, get_json

CBN_RATES_URL = "https://www.cbn.gov.ng/api/GetAllExchangeRatesGRAPH"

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
}

_COLUMNS = ["date", "currency", "buying", "central", "selling"]


def _normalise_currency(name: str) -> str:
    key = name.strip().upper()
    return CURRENCY_ALIASES.get(key, key)


def _to_frame(records: list[dict]) -> pd.DataFrame:
    if not isinstance(records, list):
        raise NaijaDataError("Unexpected CBN response: expected a list of rate records")
    if not records:
        return pd.DataFrame(columns=_COLUMNS)
    df = pd.DataFrame.from_records(records)
    missing = {"currency", "ratedate", "buyingrate", "centralrate", "sellingrate"} - set(df.columns)
    if missing:
        raise NaijaDataError(f"Unexpected CBN response: missing fields {sorted(missing)}")
    out = pd.DataFrame(
        {
            "date": pd.to_datetime(df["ratedate"], errors="coerce"),
            "currency": df["currency"].astype(str).str.strip().str.upper(),
            "buying": pd.to_numeric(df["buyingrate"], errors="coerce"),
            "central": pd.to_numeric(df["centralrate"], errors="coerce"),
            "selling": pd.to_numeric(df["sellingrate"], errors="coerce"),
        }
    )
    out = out.dropna(subset=["date"]).drop_duplicates(subset=["date", "currency"], keep="last")
    return out.sort_values(["currency", "date"]).reset_index(drop=True)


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
        Inclusive date bounds, e.g. ``"2026-11-01"``.
    wide : bool, default False
        If True, return one column per currency (dates as index) holding ``value``.
    value : {"buying", "central", "selling"}
        Which rate to use when ``wide=True``.

    Returns
    -------
    pandas.DataFrame
        Long format: ``date, currency, buying, central, selling``.
    """
    if value not in {"buying", "central", "selling"}:
        raise ValueError("value must be 'buying', 'central' or 'selling'")

    df = _to_frame(get_json(CBN_RATES_URL))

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
