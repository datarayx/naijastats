import json

import pandas as pd
import pytest

import naijastats as ns
from naijastats import website
from naijastats._http import NaijaDataError

CATALOG = {
    "datasets": [
        {
            "id": "treasury_bills",
            "title": "Treasury bill rates",
            "source": "Central Bank of Nigeria (CBN)",
            "source_url": "https://www.cbn.gov.ng/",
            "frequency": "daily",
            "first": "2020-01-02",
            "latest": "2026-12-16",
            "rows": 2,
        }
    ]
}
FILES = {
    "catalog.json": json.dumps(CATALOG),
    "treasury_bills.csv": "date,tenor,value\n2026-12-09,364 days,17.75\n2026-12-16,364 days,17.85\n",
    "fuel_prices.csv": "<!DOCTYPE html><title>Page not found</title>",
}


@pytest.fixture(autouse=True)
def site(monkeypatch):
    monkeypatch.setattr(website, "get_text", lambda url, **k: FILES[url.rsplit("/", 1)[1]])


def test_load_parses_dates_and_names_the_publisher():
    df = ns.load_table("treasury_bills")
    assert list(df.columns) == ["date", "tenor", "value"]
    assert df["date"].iloc[-1] == pd.Timestamp("2026-12-16")
    assert df["value"].iloc[-1] == 17.85
    assert df.attrs["publisher"].startswith("Central Bank")


@pytest.mark.parametrize("name", ["Treasury-Bills", " treasury_bills.csv "])
def test_load_is_forgiving_about_spelling(name):
    assert len(ns.load_table(name)) == 2


def test_unknown_name_suggests_a_close_one():
    with pytest.raises(ValueError, match="Did you mean 'treasury_bills'"):
        ns.load_table("treasury_bill")


def test_a_web_page_is_not_mistaken_for_a_table():
    with pytest.raises(NaijaDataError, match="fuel_prices"):
        ns.load_table("fuel_prices")


def test_catalog_lists_extra_files_too():
    c = ns.catalog().set_index("name")
    assert c.loc["treasury_bills", "rows"] == 2
    assert {"fuel_prices", "faac_national", "faac_lgc_2019"} <= set(c.index)
    assert c["publisher"].notna().all() and c["source_url"].notna().all()


def test_unreadable_catalog(monkeypatch):
    monkeypatch.setattr(website, "get_text", lambda url, **k: "<html>")
    with pytest.raises(NaijaDataError):
        ns.catalog()
