import pandas as pd
import pytest

import naijastats as ns

EXPECTED = {
    "states",
    "child_mortality_panel",
    "macro_monthly",
    "inflation_monthly",
    "food_prices",
    "peers_annual",
}


def test_list():
    df = ns.datasets.list_datasets()
    assert set(df["name"]) == EXPECTED
    assert {"title", "rows", "columns", "unit", "snapshot"} <= set(df.columns)


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_load_matches_documentation(name):
    df = ns.datasets.load(name)
    meta = ns.datasets.info(name)
    assert list(df.columns) == list(meta["columns"])  # every column documented, in order
    assert len(df) == meta["rows"] > 0
    assert meta["sources"] and meta["exercises"]
    if "date" in df.columns:
        assert pd.api.types.is_datetime64_any_dtype(df["date"])
        assert df["date"].is_monotonic_increasing and df["date"].is_unique
    text = ns.datasets.describe(name)
    assert meta["title"] in text and "Exercises" in text


def test_states_dataset():
    df = ns.datasets.load("states")
    assert len(df) == 37 and df["state"].is_unique
    assert set(df["state"]) == set(ns.states()["state"])
    assert set(df["region"]) == {"North", "South"}
    for col in ["stunting", "skilled_births", "reading", "numeracy", "vaccination"]:
        assert df[col].between(0, 100).all(), col
    assert df["under5_mortality"].between(20, 400).all()


def test_panel_is_balanced():
    df = ns.datasets.load("child_mortality_panel")
    assert df.groupby("state")["year"].nunique().eq(df["year"].nunique()).all()
    assert (df["under5_low"] <= df["under5_mortality"]).all()
    assert (df["under5_mortality"] <= df["under5_high"]).all()


def test_unknown_dataset():
    with pytest.raises(ValueError, match="Available"):
        ns.datasets.load("nope")


def test_load_returns_a_fresh_copy():
    a = ns.datasets.load("states")
    a.loc[0, "stunting"] = -1
    assert ns.datasets.load("states").loc[0, "stunting"] != -1
