"""Every table says where it came from, in ``df.attrs``."""

import importlib
import io
import json
import os
import time
from datetime import datetime, timezone

import food_fixtures
import gdp_fixtures
import nbs_fixtures
import pandas as pd
import pytest
from conftest import CBN_SAMPLE, WB_SAMPLE
from test_dhs import NATIONAL as DHS_NATIONAL
from test_faac import _state_table
from test_gdp import NOMINAL, REAL
from test_monetary import INTERBANK, MONEY, RATES
from test_nfem import NFEM
from test_oil import DAILY, MONTHLY
from test_reserves import RECORDS
from test_unicef import NATIONAL as UNICEF_NATIONAL
from test_unicef import _csv
from test_website import CATALOG, FILES

import naijastats as ns
from naijastats import _http

NBS = "https://microdata.nigerianstat.gov.ng/index.php/catalog"
CBN = "https://www.cbn.gov.ng/api/"
MIRROR = "https://raw.githubusercontent.com/datarayx/naijastats/data-mirror/nbs/"
FAAC_FILE = f"{NBS}/156/download/900"


def _faac_page() -> str:
    block = food_fixtures._block(900, "FAAC Disbursement June 2026", "faac_june.xlsx", "xlsx")
    return block.replace(food_fixtures.BASE + "900", FAAC_FILE)


def _faac_xlsx() -> bytes:
    buf = io.BytesIO()
    _state_table().to_excel(buf, sheet_name="State Details", header=False, index=False)
    return buf.getvalue()


def _pages() -> dict[str, object]:
    """Start of an address -> what the publisher sends. The longest match wins."""
    dhs_indicator = {"IndicatorId": "X", "Label": "x", "Definition": "x", "Level1": "x"}
    return {
        CBN + "GetAllExchangeRates": CBN_SAMPLE,
        CBN + "GetAllNFEM_Rates": NFEM,
        CBN + "GetAllReserves": RECORDS,
        CBN + "GetAllMoneyAndCreditStats": MONEY,
        CBN + "GetAllMoneyMarketIndicators": RATES,
        CBN + "GetAllInterbankRates": INTERBANK,
        CBN + "GetAllRealGDP": REAL,
        CBN + "GetAllNominalGDP": NOMINAL,
        CBN + "GetAllCrudeOilPrices": MONTHLY,
        CBN + "GetAllDailyCrude": DAILY,
        "https://api.worldbank.org/": WB_SAMPLE,
        "https://api.dhsprogram.com/rest/dhs/data": {"Data": DHS_NATIONAL},
        "https://api.dhsprogram.com/rest/dhs/indicators": {"Data": [dhs_indicator]},
        "https://sdmx.data.unicef.org/": _csv(UNICEF_NATIONAL),
        "https://naijastats.com/data/catalog.json": CATALOG,
        "https://naijastats.com/data/treasury_bills.csv": FILES["treasury_bills.csv"],
        f"{NBS}/154/": nbs_fixtures.RELEASES_HTML,
        f"{NBS}/154/download/1441": nbs_fixtures.make_zip(
            nbs_fixtures.make_xlsx(), "cpi_1New_October2026.xlsx"
        ),
        f"{NBS}/154/download/1394": nbs_fixtures.make_zip(
            nbs_fixtures.make_xls(), "cpi_1New_March2026.xls"
        ),
        f"{NBS}/162/": food_fixtures.RELEASES_HTML,
        **food_fixtures.release_files(),
        f"{NBS}/147/": gdp_fixtures.RELEASES_HTML,
        **gdp_fixtures.files(),
        f"{NBS}/156/": _faac_page(),
        FAAC_FILE: _faac_xlsx(),
    }


@pytest.fixture(scope="module")
def pages():
    return _pages()


@pytest.fixture(autouse=True)
def web(monkeypatch, pages):
    """The publishers' websites. Anything in ``down`` does not answer."""
    down: set[str] = set()

    def fake_get(url, params=None, timeout=30):
        if any(url.startswith(d) for d in down):
            raise _http.SourceUnreachableError(f"Could not fetch {url}: offline")
        body = pages[max((p for p in pages if url.startswith(p)), key=len)]
        if not isinstance(body, (bytes, str)):
            body = json.dumps(body)
        content = body if isinstance(body, bytes) else body.encode()
        return type("Response", (), {"content": content})

    saved = dict(_http._cache)
    monkeypatch.setattr(_http, "_get", fake_get)
    _http._cache.update({"dir": None, "max_age_hours": 24.0})
    _forget_session_downloads()
    yield down
    _forget_session_downloads()
    _http._cache.update(saved)


def _forget_session_downloads():
    importlib.import_module("naijastats.nbs")._download.cache_clear()
    importlib.import_module("naijastats.cbn")._archive.cache_clear()


def today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


TABLES = {
    "exchange_rates": lambda: ns.exchange_rates("USD"),
    "nfem_rates": ns.nfem_rates,
    "reserves": ns.reserves,
    "money_supply": ns.money_supply,
    "interest_rates": ns.interest_rates,
    "interbank_rates": ns.interbank_rates,
    "crude_oil": ns.crude_oil,
    "gdp": ns.gdp,
    "faac": ns.faac,
    "inflation": ns.inflation,
    "state_inflation": ns.state_inflation,
    "food_prices": ns.food_prices,
    "jobs": ns.jobs,
    "poverty": ns.poverty,
    "population": ns.population,
    "states": ns.states,
    "world_bank": lambda: ns.world_bank("inflation"),
    "dhs": lambda: ns.dhs("under5_mortality"),
    "unicef": lambda: ns.unicef("under5_mortality"),
    "load_table": lambda: ns.load_table("treasury_bills"),
}
WIDE = {
    "wide exchange_rates": lambda: ns.exchange_rates(wide=True),
    "wide money_supply": lambda: ns.money_supply(wide=True),
    "wide interest_rates": lambda: ns.interest_rates(wide=True),
    "wide interbank_rates": lambda: ns.interbank_rates(wide=True),
    "wide gdp": lambda: ns.gdp(wide=True),
    "wide faac": lambda: ns.faac(wide=True),
}
LISTS = {
    "zones": ns.zones,
    "food_items": ns.food_items,
    "cpi_releases": ns.cpi_releases,
    "food_releases": ns.food_releases,
    "gdp_releases": ns.gdp_releases,
    "faac_releases": ns.faac_releases,
    "dhs_indicators": lambda: ns.dhs_indicators(all_indicators=True),
    "unicef_indicators": lambda: ns.unicef_indicators(all_indicators=True),
}
BUNDLED = {"jobs", "poverty", "population", "states", "zones"}


def test_every_dataset_is_covered_here():
    assert set(TABLES) == set(ns.SOURCES)  # a new dataset must join this test


@pytest.mark.parametrize("name", [*TABLES, *WIDE, *LISTS])
def test_every_table_names_its_source(name):
    df = (TABLES | WIDE | LISTS)[name]()
    assert len(df)
    for key in ("title", "publisher", "source_url", "terms"):
        assert isinstance(df.attrs[key], str) and df.attrs[key], key
    assert df.attrs["source_url"].startswith("https://")
    assert df.attrs["retrieved"] == (None if name in BUNDLED else today())
    json.dumps(df.attrs)  # so that the table can be saved as Parquet


@pytest.mark.parametrize("name", ns.datasets.list_datasets()["name"])
def test_teaching_datasets_give_their_snapshot_date(name):
    attrs = ns.datasets.load(name).attrs
    assert attrs["title"] == ns.datasets.info(name)["title"]
    assert attrs["retrieved"] == ns.datasets.info(name)["snapshot"]
    assert attrs["publisher"] and attrs["terms"]
    assert attrs["source_url"].startswith("https://")


def test_empty_tables_name_their_source_too(monkeypatch, pages):
    monkeypatch.setitem(pages, CBN + "GetAllNFEM_Rates", [])
    df = ns.nfem_rates()
    assert df.empty and df.attrs["publisher"].startswith("Central Bank")


def test_the_two_gdp_series_have_different_publishers():
    new, old = ns.gdp().attrs, ns.gdp(base="2010").attrs
    assert new["publisher"] == "National Bureau of Statistics (NBS)"
    assert old["publisher"] == "Central Bank of Nigeria (CBN)"
    assert "NominalGDP" in old["source_url"] and "NBS" not in old["terms"]
    assert "release" not in old


def test_daily_oil_price_gives_its_own_page():
    assert ns.crude_oil(frequency="daily").attrs["source_url"].endswith("DailyCrude.html")


def test_nbs_tables_name_the_release():
    assert "October 2026" in ns.inflation().attrs["release"]
    assert "March 2026" in ns.state_inflation("2026-03").attrs["release"]
    both = ns.state_inflation(start="2026-03").attrs["release"]
    assert "March 2026" in both and "October 2026" in both and "; " in both
    assert ns.food_prices().attrs["release"] == "Selected Food Price Watch May 2026"
    assert ns.food_items().attrs["release"] == "Selected Food Price Watch May 2026"
    assert ns.faac().attrs["release"] == "FAAC Disbursement June 2026"
    assert "Q3 2026" in ns.gdp().attrs["release"]


def test_the_survey_report_is_the_release():
    assert "Annual Report 2023" in ns.jobs("state").attrs["release"]


def test_a_saved_copy_keeps_the_date_it_was_downloaded(tmp_path, web):
    ns.set_cache_dir(tmp_path, max_age_hours=float("inf"))
    ns.reserves()
    three_days_ago = time.time() - 3 * 86400
    for f in tmp_path.glob("*.bin"):
        os.utime(f, (three_days_ago, three_days_ago))
    expected = datetime.fromtimestamp(three_days_ago, tz=timezone.utc).strftime("%Y-%m-%d")
    assert ns.reserves().attrs["retrieved"] == expected
    ns.set_cache_dir(tmp_path, max_age_hours=0)
    web.add(CBN)
    with pytest.warns(ns.StaleCacheWarning):
        assert ns.reserves().attrs["retrieved"] == expected


def test_a_file_kept_for_the_session_keeps_its_date(monkeypatch):
    provenance = importlib.import_module("naijastats._provenance")
    ns.inflation()
    monkeypatch.setattr(provenance, "_today", lambda: "2999-01-01")
    assert ns.nfem_rates().attrs["retrieved"] == "2999-01-01"
    assert ns.inflation().attrs["retrieved"] == today()  # the oldest download in the table


def test_backup_says_so(monkeypatch, pages, web):
    monkeypatch.setenv("NAIJASTATS_MIRROR", "1")
    manifest = {"inflation": {"built": "2026-12-20 04:10 UTC"}}
    monkeypatch.setitem(pages, MIRROR + "manifest.json", manifest)
    csv = "date,measure,index,index_12m_avg,mom_pct,yoy_pct,avg12m_pct\n2026-11-01,food,1,1,1,1,1\n"
    monkeypatch.setitem(pages, MIRROR + "inflation.csv", csv)
    web.add(f"{NBS}/154/download")  # the list of releases loads, but not the file
    with pytest.warns(ns.MirrorDataWarning) as w:
        attrs = ns.inflation().attrs
    assert w[0].filename == __file__  # the warning points at the user's own line
    assert attrs["backup"] == "2026-12-20 04:10 UTC"
    assert "release" not in attrs  # the release that failed is not the source
    assert "backup" not in ns.nfem_rates().attrs


def test_details_survive_the_tools():
    fx = pd.Series([500.0, 1500.0], index=pd.to_datetime(["2024-01-01", "2024-12-31"]))
    gdp = ns.gdp("gdp", base="2010", start=2024)
    for df in (ns.to_usd(gdp, fx=fx), ns.rebase(gdp, base="2024"), ns.growth(gdp)):
        assert df.attrs == gdp.attrs
    faac = ns.faac()
    assert ns.merge_states(faac).attrs == faac.attrs


def test_joined_annual_tables_are_still_known_to_be_annual():
    """pandas keeps attrs in concat only when they are all equal; to_usd() needs the frequency."""
    fx = pd.Series([500.0, 1500.0], index=pd.to_datetime(["2024-01-01", "2024-12-31"]))
    parts = [ns.gdp(s, base="2010", start=2024) for s in ("industry", "services")]
    usd = ns.to_usd(pd.concat(parts), fx=fx)
    assert usd["value_usd"].tolist() == pytest.approx((usd["value"] / 1000).tolist())
