"""Teaching datasets: small, cleaned snapshots of Nigerian statistics bundled with naijastats.

Unlike the other functions, these work **offline** and give **the same numbers every time**:
every student in a class, and every reader of a textbook exercise, sees identical data. Each
dataset was built from the official sources by ``scripts/build_datasets.py`` and is documented
with its sources, column definitions, caveats and exercises.

    >>> import naijastats as ns
    >>> ns.datasets.list_datasets()
    >>> df = ns.datasets.load("states")
    >>> print(ns.datasets.describe("states"))

For the latest figures, use the live functions (``ns.inflation()``, ``ns.dhs()`` and so on).
"""

from __future__ import annotations

import json
from functools import cache
from importlib import resources

import pandas as pd

from naijastats.sources import SOURCES

__all__ = ["describe", "info", "list_datasets", "load"]

_DATA = resources.files("naijastats.datasets") / "data"

# The functions each dataset was built with (scripts/build_datasets.py)
_BUILT_FROM = {
    "child_mortality_panel": ["unicef"],
    "food_prices": ["food_prices"],
    "inflation_monthly": ["inflation"],
    "macro_monthly": ["exchange_rates", "interest_rates", "money_supply", "crude_oil"],
    "peers_annual": ["world_bank"],
    "states": ["dhs", "unicef", "state_inflation"],
}


def _names() -> list[str]:
    return sorted(p.name[: -len(".json")] for p in _DATA.iterdir() if p.name.endswith(".json"))


def _check(name: str) -> str:
    names = _names()
    if name not in names:
        raise ValueError(f"Unknown dataset {name!r}. Available: {', '.join(names)}")
    return name


@cache
def info(name: str) -> dict:
    """The dataset's documentation as a dictionary.

    Keys include ``title``, ``description``, ``unit_of_observation``, ``columns`` (name ->
    definition), ``sources``, ``notes``, ``exercises``, ``rows`` and ``snapshot`` (the date
    the data were taken from the sources).
    """
    _check(name)
    return json.loads((_DATA / f"{name}.json").read_text(encoding="utf-8"))


def list_datasets() -> pd.DataFrame:
    """The bundled datasets, with their size, snapshot date and a one-line title."""
    rows = []
    for n in _names():
        m = info(n)
        rows.append(
            {
                "name": n,
                "title": m["title"],
                "rows": m["rows"],
                "columns": len(m["columns"]),
                "unit": m["unit_of_observation"],
                "snapshot": m["snapshot"],
            }
        )
    return pd.DataFrame(rows)


def load(name: str) -> pd.DataFrame:
    """Load a bundled dataset as a DataFrame. Works offline.

    Parameters
    ----------
    name : str
        One of :func:`list_datasets` (e.g. ``"states"``, ``"macro_monthly"``).

    Returns
    -------
    pandas.DataFrame
        ``date`` columns are parsed as datetimes. See :func:`describe` for the definitions.
        ``df.attrs`` holds the publishers, their addresses and the day the snapshot was taken.
    """
    _check(name)
    with (_DATA / f"{name}.csv").open("r", encoding="utf-8") as f:
        df = pd.read_csv(f)
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
    used = [SOURCES[f] for f in _BUILT_FROM[name]]

    def joined(key: str) -> str:
        return "; ".join(dict.fromkeys(s[key] for s in used))

    df.attrs = {
        "title": info(name)["title"],
        "publisher": joined("publisher"),
        "source_url": joined("url"),
        "terms": joined("terms"),
        "retrieved": info(name)["snapshot"],
    }
    return df


def describe(name: str) -> str:
    """A readable description of a dataset: what it is, its columns, sources, caveats and
    exercises. Print it: ``print(ns.datasets.describe("states"))``."""
    m = info(name)
    width = max(len(c) for c in m["columns"])
    lines = [
        m["title"],
        "=" * len(m["title"]),
        "",
        m["description"],
        "",
        (
            f"Rows: {m['rows']} ({m['unit_of_observation']}). Snapshot taken {m['snapshot']} "
            f"with naijastats {m['naijastats_version']}."
        ),
        "",
        "Columns",
        "-------",
        *(f"  {c:<{width}}  {d}" for c, d in m["columns"].items()),
        "",
        "Sources (please cite)",
        "---------------------",
        *(f"  - {s}" for s in m["sources"]),
    ]
    if m.get("notes"):
        lines += ["", "Things to know", "--------------", *(f"  - {n}" for n in m["notes"])]
    if m.get("exercises"):
        lines += [
            "",
            "Exercises",
            "---------",
            *(f"  {i}. {e}" for i, e in enumerate(m["exercises"], 1)),
        ]
    return "\n".join(lines)
