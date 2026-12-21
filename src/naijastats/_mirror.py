"""Fallback for NBS outages: a nightly backup of the parsed NBS tables on GitHub.

The NBS website (microdata.nigerianstat.gov.ng) is sometimes slow or down for a day or two. A
scheduled GitHub Actions job (``.github/workflows/nbs-mirror.yml``) rebuilds the full tables
behind ``ns.inflation()``, ``ns.state_inflation()``, ``ns.food_prices()``, ``ns.gdp()``
(2019 base) and ``ns.faac()`` every night and saves them on the ``data-mirror`` branch of the naijastats
repository.

When NBS cannot be reached, and there is no copy in the user's disk cache, these functions load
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

from naijastats._http import NaijaDataError, StaleCacheWarning, get_bytes, get_text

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

# large tables are stored gzipped
GZIP = {"faac_state", "faac_lgc"}


class MirrorDataWarning(StaleCacheWarning):
    """NBS could not be reached, so naijastats' nightly backup of the NBS tables was used."""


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
    latest = info.get("latest")
    warnings.warn(
        f"NBS could not be reached ({type(cause).__name__}), so naijastats used its backup of "
        f"the NBS figures, taken {taken}"
        + (f" (latest period: {latest})" if latest else "")
        + ". The numbers are as NBS published them; anything released since is missing. "
        "Set NAIJASTATS_MIRROR=0 to turn this off.",
        MirrorDataWarning,
        stacklevel=3,
    )
    return df
