"""docs/reference.md is the list of names that 1.x keeps. It must match the package exactly."""

import inspect
import re
from pathlib import Path

import pytest
from test_provenance import LISTS, TABLES, pages, web  # noqa: F401 (pages and web are fixtures)

import naijastats as ns

TEXT = (Path(__file__).parent.parent / "docs" / "reference.md").read_text(encoding="utf-8")
# | `ns.name(option, option)` | what it gives | `column`, `column` |
ROWS = {
    m[1]: (m[2], re.findall(r"`(\w+)`", m[3]))
    for m in re.finditer(r"^\| `ns\.(\w+)\((.*?)\)` \|.*?\|(.*)\|$", TEXT, re.MULTILINE)
}
OLD_NAMES = {"indicator", "list_indicators", "load"}
FUNCTIONS = {n for n in ns.__all__ if inspect.isfunction(getattr(ns, n))} - OLD_NAMES
CALLS = {
    **TABLES,
    **LISTS,
    "money_supply_series": ns.money_supply_series,
    "interest_rate_series": ns.interest_rate_series,
    "gdp_sectors": ns.gdp_sectors,
    "world_bank_indicators": ns.world_bank_indicators,
    "sources": ns.sources,
    "catalog": ns.catalog,
    "dhs_indicators": ns.dhs_indicators,
    "unicef_indicators": ns.unicef_indicators,
}


def test_every_function_is_listed():
    assert set(ROWS) == FUNCTIONS


def test_other_public_names_are_listed():
    for name in set(ns.__all__) - FUNCTIONS:
        assert f"ns.{name}" in TEXT, name
    for name in ns.datasets.__all__:
        assert f"ns.datasets.{name}(" in TEXT, name


@pytest.mark.parametrize("name", sorted(FUNCTIONS))
def test_options_match(name):
    options = [
        f"**{p.name}" if p.kind is p.VAR_KEYWORD else p.name
        for p in inspect.signature(getattr(ns, name)).parameters.values()
    ]
    assert ROWS[name][0] == ", ".join(options)


@pytest.mark.parametrize("name", sorted(set(CALLS) - {"load_table"}))  # its columns vary by table
def test_columns_match(name):
    assert ROWS[name][1] == list(CALLS[name]().columns)
