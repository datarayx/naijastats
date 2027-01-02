"""Fallback for NBS outages: a nightly backup of the parsed NBS tables on GitHub.

The NBS website (microdata.nigerianstat.gov.ng) is sometimes slow or down for a day or two. A
scheduled GitHub Actions job (``.github/workflows/nbs-mirror.yml``) rebuilds the full tables
behind ``ns.inflation()``, ``ns.state_inflation()``, ``ns.food_prices()``, ``ns.gdp()``
(2019 base) and ``ns.faac()`` every night and saves them on the ``data-mirror`` branch of the naijastats
repository.

When NBS cannot be reached or its files cannot be read, and there is no copy in the user's disk cache, these functions load
the backup instead and warn with :class:`MirrorDataWarning`, naming the date the backup was
taken. The numbers are exactly those NBS published; the backup only stores naijastats' own
parsed output.

Switch it off with the environment variable ``NAIJASTATS_MIRROR=0`` (then an NBS outage
raises an error, as before).
"""

from __future__ import annotations

import io
import json
import os
import warnings

import pandas as pd

from naijastats import _provenance
from naijastats._http import (
    NaijaDataError,
    SourceUnreachableError,
    StaleCacheWarning,
    get_bytes,
    get_text,
)

MIRROR_BASE = "https://raw.githubusercontent.com/datarayx/naijastats/data-mirror/nbs"

# table name -> columns holding dates
TABLES = {
    "inflation": ["date"],
    "state_inflation": ["date"],
    "food_national": ["date"],
    "food_zone": ["date"],
    "gdp_2019": ["date"],
    "faac_state": ["date", "shared"],
    "faac_lgc": ["date", "shared"],
}

# The backup keeps the column names of naijastats 0.10 to 0.13, because those versions read it
# too. backup column -> name used by naijastats since 0.14
RENAMED = {
    "inflation": {"index": "cpi", "index_12m_avg": "cpi_12m_avg"},
    "state_inflation": {"index": "cpi"},
}

# large tables are stored gzipped
GZIP = {"faac_state", "faac_lgc"}


class MirrorDataWarning(StaleCacheWarning):
    """NBS was down or its files could not be read, so the nightly backup was used."""


def enabled() -> bool:
    return os.environ.get("NAIJASTATS_MIRROR", "1").strip().lower() not in (
        "0",
        "false",
        "no",
        "off",
    )


def _manifest() -> dict:
    return json.loads(get_text(f"{MIRROR_BASE}/manifest.json"))


def load(name: str, cause: Exception) -> pd.DataFrame:
    """Load one backed-up NBS table, or re-raise ``cause`` if the backup can't be used."""
    if name not in TABLES:
        raise ValueError(f"No backup table {name!r}")
    if not enabled():
        raise cause
    _provenance.start_again()
    try:
        info = _manifest().get(name, {})
        if name in GZIP:
            data = get_bytes(f"{MIRROR_BASE}/{name}.csv.gz")
            df = pd.read_csv(io.BytesIO(data), compression="gzip")
        else:
            df = pd.read_csv(io.StringIO(get_text(f"{MIRROR_BASE}/{name}.csv")))
    except (NaijaDataError, ValueError, KeyError) as exc:
        raise NaijaDataError(
            f"{cause}\nThe naijastats backup of the NBS data could not be used either: {exc}"
        ) from cause
    for col in TABLES[name]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col])
    if df.empty:
        raise cause
    taken = info.get("built", "an unknown date")
    _provenance.describe(backup=taken)
    latest = info.get("latest")
    if isinstance(cause, SourceUnreachableError):
        reason, advice = "NBS could not be reached", ""
    else:
        reason = f"NBS did not provide the data naijastats expected ({cause})"
        advice = (
            "The NBS site may be under maintenance, or NBS may have changed a page or file. If "
            "this continues, update naijastats or report it at "
            "https://github.com/datarayx/naijastats/issues. "
        )
    warnings.warn(
        f"{reason}, so naijastats used its backup of the NBS figures, taken {taken}"
        + (f" (latest period: {latest})" if latest else "")
        + ". The numbers are as NBS published them; anything released since is missing. "
        + advice
        + "Set NAIJASTATS_MIRROR=0 to turn this off.",
        MirrorDataWarning,
        stacklevel=4,
    )
    return df.rename(columns=RENAMED.get(name, {}))
