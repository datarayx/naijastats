"""Ready-made tables from the NaijaStats website, https://naijastats.com.

The website checks each publisher several times a day and keeps the results as CSV files. ``ns.load_table()``
reads one of them. It is quick, and it includes data that has no function of its own in naijastats:
treasury bill rates, phone lines and internet use (NCC), petrol and cooking gas prices (NMDPRA).
Functions such as ``ns.inflation()`` still read the publisher directly.
"""

from __future__ import annotations

import difflib
import io
import json

import pandas as pd

from naijastats._deprecated import warn_renamed
from naijastats._http import NaijaDataError, get_text
from naijastats._provenance import describe, with_source

__all__ = ["catalog", "load", "load_table"]

BASE = "https://naijastats.com/data"
_COLS = ["name", "title", "publisher", "frequency", "first", "latest", "rows", "source_url"]

# Files on the website that are not part of its explorer, so not in catalog.json.
_MORE = {
    "fuel_prices": {
        "title": "Petrol and cooking gas prices in eight cities",
        "source": "Nigerian Midstream and Downstream Petroleum Regulatory Authority (NMDPRA)",
        "frequency": "monthly",
        "source_url": "https://www.nmdpra.gov.ng/OilGasData",
    },
    "faac_national": {
        "title": "FAAC: totals for the federal government, states, councils, derivation and FCT",
        "source": "Office of the Accountant General of the Federation (OAGF)",
        "frequency": "monthly",
        "source_url": "https://oagf.gov.ng/publications/faac-report/",
    },
    "faac_lgc_2019": {
        "title": "FAAC to each of the 774 councils since July 2019 (total received)",
        "source": "Office of the Accountant General of the Federation (OAGF)",
        "frequency": "monthly",
        "source_url": "https://oagf.gov.ng/publications/faac-report/",
    },
}


def _specs() -> dict[str, dict]:
    try:
        found = json.loads(get_text(f"{BASE}/catalog.json"))["datasets"]
        return {d["id"]: d for d in found} | _MORE
    except (ValueError, KeyError, TypeError) as err:
        raise NaijaDataError("The NaijaStats website's list of tables could not be read") from err


def catalog() -> pd.DataFrame:
    """The tables :func:`load_table` can open, with the publisher and dates of each.

    Returns
    -------
    pandas.DataFrame
        ``name, title, publisher, frequency, first, latest, rows, source_url``. Some rows have no
        dates or row count.
    """
    df = pd.DataFrame([{"name": k, "publisher": d.get("source"), **d} for k, d in _specs().items()])
    df = df.reindex(columns=_COLS)
    for c in ("first", "latest"):
        df[c] = pd.to_datetime(df[c])
    df["rows"] = df["rows"].astype("Int64")
    return df


@with_source("load_table", terms="Cite the publisher of the table as the source")
def load_table(name: str) -> pd.DataFrame:
    """One table from the NaijaStats website.

    Parameters
    ----------
    name : str
        A name from :func:`catalog`, such as ``"treasury_bills"``, ``"telecoms"`` or
        ``"fuel_prices"``.

    Returns
    -------
    pandas.DataFrame
        The table, with ``date`` as datetimes. ``df.attrs`` holds its title, publisher and source
        address. Cite the publisher, not NaijaStats, as the source of the figures.

    Examples
    --------
    >>> import naijastats as ns
    >>> bills = ns.load_table("treasury_bills")   # doctest: +SKIP
    >>> petrol = ns.load_table("fuel_prices")     # doctest: +SKIP
    """
    key = str(name).strip().lower().replace("-", "_").removesuffix(".csv")
    specs = _specs()
    if key not in specs:
        near = difflib.get_close_matches(key, specs, n=3, cutoff=0.5)
        hint = f" Did you mean {' or '.join(map(repr, near))}?" if near else ""
        raise ValueError(f"No table called {name!r}.{hint} ns.catalog() lists them all.")
    text = get_text(f"{BASE}/{key}.csv")
    if text.lstrip()[:1] == "<":  # a web page, not a table
        raise NaijaDataError(f"The NaijaStats website did not return the {key} table")
    df = pd.read_csv(io.StringIO(text))
    for c in ("date", "day", "shared"):
        if c in df:
            df[c] = pd.to_datetime(df[c])
    spec = specs[key]
    describe(
        name=key,
        title=spec["title"],
        publisher=spec["source"],
        source_url=spec["source_url"],
        frequency=spec.get("frequency"),
    )
    return df


def load(name: str) -> pd.DataFrame:
    """Old name of :func:`load_table`. Works until naijastats 2.0."""
    warn_renamed("ns.load()", "ns.load_table()")
    return load_table(name)
