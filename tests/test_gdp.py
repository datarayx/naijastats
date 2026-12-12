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
    df = ns.gdp("gdp", base="2010")
    assert list(df.columns) == ["date", "sector", "parent", "value"]
    assert df["date"].dt.year.tolist() == [1981, 2024]
    assert df.set_index("date").loc["2024-01-01", "value"] == pytest.approx(80606.53)


def test_quarterly_dates_and_sum(feeds):
    q = ns.gdp("gdp_basic_prices", frequency="quarterly", base="2010")
    assert q["date"].dt.strftime("%Y-%m").tolist() == ["2024-01", "2024-04", "2024-07", "2024-10"]
    assert q["value"].sum() == pytest.approx(
        ns.gdp("gdp_basic_prices", start=2024, base="2010")["value"].item()
    )


def test_hierarchy_and_parents(feeds):
    df = ns.gdp(start=2024, base="2010")
    parents = df.set_index("sector")["parent"].to_dict()
    assert pd.isna(parents["gdp"]) and parents["agriculture"] == "gdp_basic_prices"
    assert parents["crop_production"] == "agriculture"
    w = ns.gdp(
        ["agriculture", "industry", "services", "gdp_basic_prices"],
        start=2024,
        wide=True,
        base="2010",
    )
    assert list(w.columns) == ["gdp_basic_prices", "agriculture", "industry", "services"]
    row = w.iloc[0]
    assert row[["agriculture", "industry", "services"]].sum() == pytest.approx(
        row["gdp_basic_prices"]
    )


def test_nominal_and_end_year(feeds):
    assert ns.gdp("gdp", prices="nominal", base="2010")["value"].item() == pytest.approx(277493.78)
    assert ns.gdp("gdp", end=1990, base="2010")["date"].dt.year.tolist() == [1981]
    assert ns.gdp("gdp", end=2024, base="2010")["date"].dt.year.tolist() == [1981, 2024]


def test_gdp_sectors():
    tree = ns.gdp_sectors()
    assert list(tree.columns) == ["sector", "parent", "level"]
    t = tree.set_index("sector")
    assert t.loc["gdp", "level"] == 0 and t.loc["crude_petroleum_and_natural_gas", "level"] == 4
    assert len(tree) == 57


def test_bad_args(feeds):
    with pytest.raises(ValueError, match="base"):
        ns.gdp(base="2015")
    with pytest.raises(ValueError, match="Unknown sector"):
        ns.gdp("oil", base="2010")
    with pytest.raises(ValueError):
        ns.gdp(prices="ppp", base="2010")
    with pytest.raises(ValueError):
        ns.gdp(frequency="monthly", base="2010")


def test_malformed(monkeypatch):
    monkeypatch.setattr(
        gdp_mod, "get_json", lambda url, params=None, timeout=30: [{"tyear": "2024"}]
    )
    with pytest.raises(NaijaDataError, match="missing fields"):
        ns.gdp(base="2010")


# ------------------------------------------------------------------ NBS, 2019 base

from gdp_fixtures import BASE, LEAVES, RELEASES_HTML, files


@pytest.fixture
def nbs_feed(monkeypatch):
    from naijastats import nbs

    data = files()
    calls = []
    monkeypatch.setattr(gdp_mod, "get_text", lambda url, timeout=30: RELEASES_HTML)

    def fake_bytes(url, timeout=120):
        calls.append(url)
        return data[url]

    monkeypatch.setattr(nbs, "get_bytes", fake_bytes)
    nbs._download.cache_clear()
    yield calls
    nbs._download.cache_clear()


def test_nbs_downloads_only_what_is_needed(nbs_feed):
    ns.gdp("gdp")
    assert sorted(nbs_feed) == sorted([BASE + "1442", BASE + "1259", BASE + "1257"])


def test_nbs_annual_and_quarterly_coverage(nbs_feed):
    ann = ns.gdp("gdp", prices="nominal")
    assert ann["date"].dt.year.tolist() == [2019, 2020, 2021, 2022, 2023, 2024, 2025]
    q = ns.gdp("gdp", prices="nominal", frequency="quarterly")
    assert q["date"].min() == pd.Timestamp("2023-01-01")
    assert q["date"].max() == pd.Timestamp("2026-07-01")
    assert len(q) == 15  # 2023Q1-2026Q3, no gaps


def test_nbs_units_and_newest_wins(nbs_feed):
    q = ns.gdp("crop_production", prices="nominal", frequency="quarterly").set_index("date")[
        "value"
    ]
    first_leaf = LEAVES[0][1]
    # 2024Q1 comes from the newest release (offset 0), in billions
    assert q.loc["2024-01-01"] == pytest.approx(first_leaf / 1000)
    # 2023Q1 only exists in the Q1 2025 tables (offset 100)
    assert q.loc["2023-01-01"] == pytest.approx(first_leaf * 1.01**100 / 1000)
    # 2024 annual: newest quarterly release ("Total" column) beats the rebasing file
    ann = ns.gdp("crop_production", prices="nominal").set_index("date")["value"]
    assert ann.loc["2024-01-01"] == pytest.approx(first_leaf * 1.01**4 / 1000)
    assert ann.loc["2019-01-01"] == pytest.approx(first_leaf / 1000)


def test_nbs_groups_add_up_and_deflators_ignored(nbs_feed):
    w = ns.gdp(prices="real", frequency="quarterly", wide=True)
    row = w.loc["2025-01-01"]
    assert row["agriculture"] == pytest.approx(row["crop_production"] + row["livestock"])
    assert row["industry"] == pytest.approx(
        row["mining_and_quarrying"] + row["manufacturing"] + row["construction"]
    )
    assert row["gdp_basic_prices"] == pytest.approx(
        row["agriculture"] + row["industry"] + row["services"]
    )
    assert row["gdp"] == pytest.approx(row["gdp_basic_prices"] + row["net_taxes_on_products"])
    assert not (w == 999 / 1000).any().any()  # the 999 deflator rows never leak in


def test_nbs_telecoms_label_variant(nbs_feed):
    t = ns.gdp("telecommunications_and_information_services", frequency="quarterly")
    assert t["date"].min() == pd.Timestamp("2023-01-01")  # from the "Telecommunications" file
