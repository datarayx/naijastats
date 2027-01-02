"""Smoke tests against the real APIs. Run with: pytest -m live"""

import importlib

import pandas as pd
import pytest

import naijastats as ns

pytestmark = pytest.mark.live


def test_cbn_live():
    df = ns.exchange_rates(currency="USD")
    assert not df.empty and (df["central"] > 0).all()


def test_cbn_archive_live():
    # Figures checked by hand against the CBN archive
    usd = ns.exchange_rates("USD", start="2001-12-10").set_index("date")
    assert usd.index.min() <= pd.Timestamp("2001-12-31")
    assert usd.loc["2002-01-02", "central"] == pytest.approx(112.95)
    assert usd.loc["2016-06-21", "central"] == pytest.approx(283.5)
    assert usd.loc["2003-12-09", "suspect"]
    assert usd["suspect"].mean() < 0.01
    assert not usd.index.duplicated().any()


def test_nfem_live():
    df = ns.nfem_rates()
    assert df["date"].min() <= pd.Timestamp("2024-12-31")
    assert not df["date"].duplicated().any()
    assert df["nfem_rate"].between(500, 5000).all()
    # checked by hand against the CBN page
    day = df.set_index("date").loc["2026-12-08"]
    assert day["nfem_rate"] == pytest.approx(1389.9583, abs=0.0001)
    assert day["total_deals"] == 286


def test_money_supply_live():
    m2 = ns.money_supply("m2").set_index("date")["value"]
    assert m2.index.min() == pd.Timestamp("1993-01-01")
    # An older month, because CBN revises recent ones (October 2026 changed by 1 January 2027).
    # N78,831.1bn is CBN's figure as saved in ns.datasets.load("macro_monthly") on 13 December 2026.
    assert m2.loc["2023-12-01"] == pytest.approx(78_831_100, abs=60)
    assert ns.money_supply("m2", frequency="annual")["date"].min() == pd.Timestamp("1960-01-01")


def test_interest_rates_live():
    mpr = ns.interest_rates("mpr").set_index("date")["value"]
    assert mpr.index.min() == pd.Timestamp("2006-12-01")
    assert mpr.between(5, 35).all()


def test_interbank_rates_live():
    df = ns.interbank_rates()
    assert {"call", "obb"} <= set(df["rate"])
    assert not df.duplicated(["date", "rate"]).any()
    assert df["suspect"].mean() < 0.01
    v = df.set_index(["date", "rate"])["value"]
    assert v[(pd.Timestamp("2026-12-08"), "obb")] == pytest.approx(19.99)


def test_cache_live(tmp_path):
    from naijastats import _http

    saved = dict(_http._cache)
    try:
        ns.set_cache_dir(tmp_path)
        first = ns.interest_rates("mpr")
        second = ns.interest_rates("mpr")
        assert first.equals(second)
        assert len(ns.cache_info()) == 1
        assert ns.clear_cache() == 1
    finally:
        _http._cache.update(saved)


def test_gdp_live():
    tree = ns.gdp_sectors()
    hierarchy = dict(zip(tree["sector"], tree["parent"]))
    real = ns.gdp(start=1981, base=2010)
    assert real["date"].dt.year.min() == 1981
    tot = real[real["sector"] == "gdp"].set_index("date")["value"]
    assert tot.loc["2024-01-01"] == pytest.approx(80606.53)  # checked against the CBN page
    # children add up to their parent (within rounding) for every year
    v = real.pivot(index="date", columns="sector", values="value")
    for parent in {p for p in hierarchy.values() if pd.notna(p)}:
        kids = [s for s, p in hierarchy.items() if p == parent]
        gap = (v[kids].sum(axis=1) - v[parent]).abs() / v[parent]
        assert gap.max() < 0.01, parent
    q = ns.gdp("gdp", frequency="quarterly", base=2010)
    assert q["date"].min() == pd.Timestamp("2010-01-01")
    assert q[q["date"].dt.year == 2023]["value"].sum() == pytest.approx(
        tot.loc["2023-01-01"], rel=1e-4
    )


def test_gdp_2019_base_live():
    # Figures checked by hand against NBS's Excel tables (billions of naira)
    nom = ns.gdp("gdp", prices="nominal").set_index("date")["value"]
    assert nom.index.min() == pd.Timestamp("2019-01-01")
    assert nom.loc["2024-01-01"] == pytest.approx(372822.83, abs=0.01)
    assert nom.loc["2025-01-01"] == pytest.approx(441535.41, abs=0.01)
    real = ns.gdp("gdp").set_index("date")["value"]
    assert real.loc["2025-01-01"] == pytest.approx(226519.40, abs=0.01)
    crop = ns.gdp("crop_production", prices="nominal", frequency="quarterly").set_index("date")[
        "value"
    ]
    assert crop.index.min() == pd.Timestamp("2023-01-01")
    assert crop.loc["2023-01-01"] == pytest.approx(10188.0, abs=0.01)
    # no missing quarter from Q1 2023 to the latest
    expected = pd.date_range("2023-01-01", crop.index.max(), freq="QS")
    assert list(crop.index) == list(expected)
    # computed groups match NBS's own total: agriculture + industry + services = GDP at basic prices
    w = ns.gdp(
        ["agriculture", "industry", "services", "gdp_basic_prices"], prices="nominal", wide=True
    )
    gap = (w[["agriculture", "industry", "services"]].sum(axis=1) / w["gdp_basic_prices"] - 1).abs()
    assert gap.max() < 0.001


def test_crude_oil_live():
    m = ns.crude_oil().set_index("date")
    assert m.index.min() == pd.Timestamp("2006-01-01")
    assert list(m.index) == list(pd.date_range("2006-01-01", m.index.max(), freq="MS"))  # no gaps
    assert m.loc["2006-01-01"].tolist() == [63.85, 2.59, 2.14]  # checked against the CBN page
    assert m["production"].between(0.5, 3.5).all()
    d = ns.crude_oil(frequency="daily").set_index("date")
    assert d.index.is_unique and d.index.min() <= pd.Timestamp("2009-12-31")
    assert d.loc["2022-12-28", "suspect"]
    assert d["suspect"].mean() < 0.01


def test_dhs_live():
    # Figures checked by hand against the DHS API
    u5 = ns.dhs("under5_mortality").set_index("survey")
    assert u5.loc["NG1990DHS", "value"] == 193 and u5.loc["NG2024DHS", "value"] == 110
    assert u5.loc["NG2024DHS", ["ci_low", "ci_high"]].tolist() == [103, 117]
    st = ns.dhs("stunting", level="state", survey="NG2024DHS")
    assert len(st) == 37 and set(st["state"]) == set(ns.states()["state"])
    zones = ns.dhs("stunting", level="zone", survey="NG2024DHS")
    assert len(zones) == 6
    assert ns.dhs("fertility_rate", survey="NG2025DHS")["value"].item() == 4.2
    allind = ns.dhs_indicators(all_indicators=True)
    missing = set(ns.dhs_indicators()["code"]) - set(allind["code"])
    assert not missing, missing  # every friendly name maps to a real indicator for Nigeria


def test_unicef_live():
    # Figures checked by hand against the UNICEF SDMX API (Dec 2026)
    u5 = ns.unicef("under5_mortality")
    assert u5["year"].max() >= 2024 and u5["year"].min() <= 1970
    assert u5["value"].between(50, 500).all()  # peaks at ~407 in 1968 (civil war)
    assert not u5.duplicated(["year", "source"]).any()
    lab = ns.unicef("child_labour")
    assert (lab["source"].str.contains("MICS 2021") & (lab["year"] == 2021)).any()
    st = ns.unicef("under5_mortality", level="state")
    assert set(st["state"]) == set(ns.states()["state"])
    assert st["year"].min() == 2000 and st["year"].max() >= 2021
    imo = st[(st["state"] == "Imo") & (st["year"] == 2021)]
    assert round(imo["value"].item(), 1) == 103.8
    fls = ns.unicef("foundational_reading", level="state")
    assert len(fls) == 37 and fls.set_index("state").loc["Kano", "value"] == 9.6
    allind = ns.unicef_indicators(all_indicators=True)
    missing = set(importlib.import_module("naijastats.unicef").INDICATORS.values()) - set(
        allind["code"]
    )
    assert not missing, missing  # every friendly name maps to a real indicator for Nigeria


def test_reserves_live():
    df = ns.reserves(start="2026-01-01")
    assert df["gross"].between(20, 100).all() and not df["suspect"].any()
    full = ns.reserves()
    assert full["date"].min() <= pd.Timestamp("2006-04-30")
    bad = full[full["suspect"]]
    assert pd.Timestamp("2007-11-20") in set(bad["date"])  # the known keying error


def test_worldbank_live():
    df = ns.world_bank("population", start=2015, end=2020)
    assert len(df) >= 5 and (df["value"] > 1e8).all()


def test_nbs_inflation_live():
    df = ns.inflation(measure="headline")
    latest = df.iloc[-1]
    assert df["date"].min() <= pd.Timestamp("2023-01-01")
    assert 0 < latest["yoy_pct"] < 100 and latest["cpi"] > 100


def test_nbs_state_inflation_live():
    df = ns.state_inflation(measure="headline")
    assert df["state"].nunique() == 37
    assert set(df["state"]) <= set(ns.states()["state"])


def test_nbs_state_inflation_early_2025_tables_live():
    # Feb-Jun 2025 were published as standalone Excel "CPI Tables" files, not ZIPs
    df = ns.state_inflation(month="2025-02", measure="headline")
    assert df["state"].nunique() == 37 and df["yoy_pct"].notna().all()


@pytest.mark.live
def test_food_prices_latest_live():
    df = ns.food_prices()
    assert df["date"].nunique() == 1
    assert len(df) >= 35
    assert df["price"].gt(0).all()
    assert set(df["highest_state"].dropna()) <= set(ns.states()["state"])
    zones = ns.food_prices(level="zone")
    assert zones["zone"].nunique() == 6


@pytest.mark.live
def test_food_prices_history_live():
    # Figures checked by hand against the NBS Excel tables
    df = ns.food_prices(
        item=["Agric hen eggs", "Beans Brown"], start="2025-01", end="2025-09"
    ).set_index(["date", "item"])["price"]
    assert df[(pd.Timestamp("2025-01-01"), "Beans Brown")] == pytest.approx(2458.53, abs=0.01)
    assert df[(pd.Timestamp("2025-02-01"), "Beans Brown")] == pytest.approx(2465.96, abs=0.01)
    assert df[(pd.Timestamp("2025-04-01"), "Beans Brown")] == pytest.approx(2429.39, abs=0.01)
    assert df[(pd.Timestamp("2025-03-01"), "Beans Brown")] == pytest.approx(2616.26, abs=0.01)
    assert df[(pd.Timestamp("2025-08-01"), "Agric hen eggs")] == pytest.approx(254.70, abs=0.01)
    assert df[(pd.Timestamp("2025-09-01"), "Agric hen eggs")] == pytest.approx(248.22, abs=0.01)


@pytest.mark.live
def test_food_prices_late_2024_live():
    # Nov/Dec 2024 tables use "Items Label" / "Row Labels" and NBS's older item names
    df = ns.food_prices(item="beans brown", start="2024-11", end="2024-12").set_index("date")[
        "price"
    ]
    assert df[pd.Timestamp("2024-11-01")] == pytest.approx(2720.96, abs=0.01)
    assert df[pd.Timestamp("2024-12-01")] == pytest.approx(2501.32, abs=0.01)
    zones = ns.food_prices(level="zone", start="2024-12", end="2024-12")
    assert zones["zone"].nunique() == 6


@pytest.mark.live
def test_faac_live():
    df = ns.faac(item="total_net")
    states = df[df["state"] != "Soku"]
    assert 36 <= states["state"].nunique() <= 37
    assert df["date"].nunique() == 1 and (df["shared"] > df["date"]).all()
    assert states["value"].gt(0).all()
    councils = ns.faac(level="lgc", item="total_net")
    assert councils["lgc"].count() == 774
    assert councils.groupby("state").size().get("Kano") == 44


@pytest.mark.live
def test_helpers_live():
    faac = ns.faac(item="total_net")
    faac = faac[faac["state"] != "Soku"]
    out = ns.to_usd(ns.deflate(faac, base=faac["date"].max().strftime("%Y-%m")))
    # at the base month, real terms equal nominal
    assert (out["value_real"] - out["value"]).abs().max() < 1
    usd_bn = out["value_usd"].sum() / 1e9
    assert 0.2 < usd_bn < 5  # states' monthly FAAC share, in US$ billions
    merged = ns.merge_states(out)
    assert merged["zone"].notna().all()
    daily = pd.DataFrame({"date": pd.to_datetime(["2025-06-02"]), "value": [1_000_000.0]})
    assert 400 < ns.to_usd(daily)["value_usd"].item() < 1000


def test_website_tables_live():
    names = ns.catalog()["name"].tolist()
    assert {"treasury_bills", "telecoms", "fuel_prices", "faac_national", "faac_lgc_2019"} <= set(
        names
    )
    for name in names:
        df = ns.load_table(name)
        assert len(df) > 5, name
        assert pd.api.types.is_datetime64_any_dtype(df["date"]), name
        assert df.attrs["publisher"] and df.attrs["source_url"].startswith("http"), name
    assert ns.load_table("faac_lgc_2019")["date"].min() == pd.Timestamp("2019-07-01")
    assert ns.load_table("fuel_prices")["product"].isin(["Petrol", "Cooking gas"]).all()


def test_source_details_live():
    today = pd.Timestamp.now("UTC").strftime("%Y-%m-%d")
    for df in (ns.inflation(), ns.gdp(), ns.faac(), ns.food_prices(), ns.reserves()):
        assert df.attrs["publisher"] and df.attrs["retrieved"] <= today
    assert "CPI" in ns.inflation().attrs["release"]
