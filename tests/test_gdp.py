import importlib

import pandas as pd
import pytest

import naijastats as ns
from naijastats._http import NaijaDataError

gdp_mod = importlib.import_module("naijastats.gdp")


def _rec(year, period, agri, ind, serv, taxes):
    basic = agri + ind + serv
    return {
        "id": 1,
        "tyear": str(year),
        "period": period,
        "agriculture": f"{agri:.2f}",
        "cropProduction": f"{agri * 0.9:.2f}",
        "livestock": f"{agri * 0.1:.2f}",
        "industry": f"{ind:.2f}",
        "services": f"{serv:.2f}",
        "gdPatCurrentBasicPrices": f"{basic:.2f}",
        "netTaxesOnProducts": f"{taxes:.2f}",
        "gdPatCurrentMarketPrices": f"{basic + taxes:.2f}",
    }


REAL = [
    _rec(2024, "Q1", 3851.89, 3817.77, 10608.55, 218.96),
    _rec(2024, "Q2", 4000.0, 3600.0, 11000.0, 300.0),
    _rec(2024, "Q3", 5500.0, 3500.0, 11300.0, 350.0),
    _rec(2024, "Q4", 6183.99, 3730.33, 12196.86, 448.18),
    _rec(2024, "Annual", 19535.88, 14648.10, 45105.41, 1317.14),
    _rec(1981, "Annual", 2364.37, 11753.40, 5431.79, 198.97),
]
NOMINAL = [_rec(2024, "Annual", 56478.98, 82272.01, 130539.36, 8203.43)]


@pytest.fixture
def feeds(monkeypatch):
    data = {gdp_mod.URLS["real"]: REAL, gdp_mod.URLS["nominal"]: NOMINAL}
    monkeypatch.setattr(gdp_mod, "get_json", lambda url, params=None, timeout=30: data[url])


def test_annual_total(feeds):
    df = ns.gdp("gdp")
    assert list(df.columns) == ["date", "sector", "parent", "value"]
    assert df["date"].dt.year.tolist() == [1981, 2024]
    assert df.set_index("date").loc["2024-01-01", "value"] == pytest.approx(80606.53)


def test_quarterly_dates_and_sum(feeds):
    q = ns.gdp("gdp_basic_prices", frequency="quarterly")
    assert q["date"].dt.strftime("%Y-%m").tolist() == ["2024-01", "2024-04", "2024-07", "2024-10"]
    assert q["value"].sum() == pytest.approx(ns.gdp("gdp_basic_prices", start=2024)["value"].item())


def test_hierarchy_and_parents(feeds):
    df = ns.gdp(start=2024)
    parents = df.set_index("sector")["parent"].to_dict()
    assert pd.isna(parents["gdp"]) and parents["agriculture"] == "gdp_basic_prices"
    assert parents["crop_production"] == "agriculture"
    w = ns.gdp(["agriculture", "industry", "services", "gdp_basic_prices"], start=2024, wide=True)
    assert list(w.columns) == ["gdp_basic_prices", "agriculture", "industry", "services"]
    row = w.iloc[0]
    assert row[["agriculture", "industry", "services"]].sum() == pytest.approx(
        row["gdp_basic_prices"]
    )


def test_nominal_and_end_year(feeds):
    assert ns.gdp("gdp", prices="nominal")["value"].item() == pytest.approx(277493.78)
    assert ns.gdp("gdp", end=1990)["date"].dt.year.tolist() == [1981]
    assert ns.gdp("gdp", end=2024)["date"].dt.year.tolist() == [1981, 2024]


def test_gdp_sectors():
    tree = ns.gdp_sectors()
    assert list(tree.columns) == ["sector", "parent", "level"]
    t = tree.set_index("sector")
    assert t.loc["gdp", "level"] == 0 and t.loc["crude_petroleum_and_natural_gas", "level"] == 4
    assert len(tree) == 57


def test_bad_args(feeds):
    with pytest.raises(ValueError, match="Unknown sector"):
        ns.gdp("oil")
    with pytest.raises(ValueError):
        ns.gdp(prices="ppp")
    with pytest.raises(ValueError):
        ns.gdp(frequency="monthly")


def test_malformed(monkeypatch):
    monkeypatch.setattr(
        gdp_mod, "get_json", lambda url, params=None, timeout=30: [{"tyear": "2024"}]
    )
    with pytest.raises(NaijaDataError, match="missing fields"):
        ns.gdp()
