"""Names changed in 0.14: the old functions and options still work, with a warning, until 2.0."""

import importlib
import warnings
from pathlib import Path

import pandas as pd
import pytest
from conftest import WB_SAMPLE

import naijastats as ns
from naijastats import website, worldbank

RATE = pd.Series(
    [500.0, 1500.0], index=pd.to_datetime(["2024-01-01", "2024-12-31"])
)  # the average for 2024 is 1000
CPI = pd.Series([100.0, 300.0], index=pd.to_datetime(["2024-01-01", "2024-12-01"]))
ANNUAL = pd.DataFrame({"date": pd.to_datetime(["2024-01-01"]), "value": [3000.0]})


def test_indicator_still_works(fake_get):
    calls = fake_get(worldbank, WB_SAMPLE)
    new = ns.world_bank("inflation", start=2020)
    for old in (lambda: ns.indicator("inflation", 2020), lambda: ns.indicator(name="inflation")):
        with pytest.warns(FutureWarning, match=r"ns\.world_bank\(\).*2\.0") as w:
            pd.testing.assert_frame_equal(old(), new)
        assert w[0].filename == __file__  # points at the user's own line
    assert calls[1][1]["date"] == calls[0][1]["date"]
    with pytest.warns(FutureWarning, match=r"indicator="):
        ns.world_bank(name="inflation")


def test_list_indicators_keeps_its_old_columns():
    with pytest.warns(FutureWarning, match="world_bank_indicators"):
        old = ns.list_indicators()
    assert list(old.columns) == ["alias", "code", "description"]


def test_load_still_works(monkeypatch):
    monkeypatch.setattr(website, "load_table", lambda name: name)
    with pytest.warns(FutureWarning, match=r"ns\.load_table\(\)"):
        assert ns.load("telecoms") == "telecoms"


def test_exchange_rates_value_is_now_rate(monkeypatch):
    cbn = importlib.import_module("naijastats.cbn")
    record = {
        "currency": "US DOLLAR",
        "ratedate": "2026-12-01",
        "buyingrate": "1",
        "centralrate": "2",
        "sellingrate": "3",
    }
    monkeypatch.setattr(cbn, "get_json", lambda *a, **k: [record])
    with pytest.warns(FutureWarning, match="rate="):
        wide = ns.exchange_rates("USD", wide=True, value="selling")
    assert wide.iloc[0, 0] == 3


def test_conversion_options():
    with pytest.warns(FutureWarning) as w:
        old = ns.to_usd(ANNUAL, fx=RATE, how="yearly")
    assert [str(x.message).split(". ")[0] for x in w] == [
        "to_usd(how=) is now frequency=",
        "to_usd(frequency='yearly') is now frequency='annual'",
    ]
    assert all(x.filename == __file__ for x in w)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        new = ns.to_usd(ANNUAL, fx=RATE, frequency="annual")
    assert old["value_usd"].item() == new["value_usd"].item() == pytest.approx(3.0)
    with pytest.warns(FutureWarning):
        assert ns.to_naira(ANNUAL, fx=RATE, how="monthly")["value_ngn"].item() == 1_500_000


@pytest.mark.parametrize("old, new", [("month", "monthly"), ("year", "annual")])
def test_deflate_period(old, new):
    expected = ns.deflate(ANNUAL, cpi=CPI, frequency=new)
    with pytest.warns(FutureWarning, match="frequency="):
        out = ns.deflate(ANNUAL, cpi=CPI, period=old)
    pd.testing.assert_frame_equal(out, expected)
    with pytest.warns(FutureWarning):  # by position
        out = ns.deflate(ANNUAL, "value", None, None, "headline", CPI, old)
    pd.testing.assert_frame_equal(out, expected)


def test_a_cpi_table_saved_before_the_change_still_works():
    table = CPI.rename_axis("date").reset_index(name="index")
    pd.testing.assert_frame_equal(ns.deflate(ANNUAL, cpi=table), ns.deflate(ANNUAL, cpi=CPI))


def test_sex_none_is_now_all():
    for f in (lambda s: ns.population(sex=s), lambda s: ns.jobs("state", sex=s)):
        with pytest.warns(FutureWarning, match="sex='all'"):
            old = f(None)
        pd.testing.assert_frame_equal(old, f("all"))
        assert len(old) == 111


def test_old_and_new_option_together_is_an_error():
    with pytest.raises(TypeError, match="both"):
        ns.to_usd(ANNUAL, fx=RATE, how="monthly", frequency="monthly")
    with pytest.raises(TypeError, match="to_usd"):
        ns.to_usd(ANNUAL, nonsense=1)


def test_warnings_from_the_tools_point_at_the_users_line():
    two = pd.DataFrame({"date": pd.to_datetime(["2023-01-01", "2024-01-01"]), "value": 1.0})
    for call in (lambda: ns.to_usd(two, fx=RATE), lambda: ns.deflate(two, cpi=CPI)):
        with pytest.warns(UserWarning) as w:
            call()
        assert len(w) == 2 and {x.filename for x in w} == {__file__}


def test_monthly_faac_in_january_is_not_taken_for_annual(recwarn):
    df = pd.DataFrame({"date": pd.to_datetime(["2023-01-01", "2024-01-01"]), "value": 1500.0})
    df.attrs["frequency"] = "monthly"
    fx = pd.Series([500.0, 1500.0], index=df["date"])
    assert ns.to_usd(df, fx=fx)["value_usd"].tolist() == [3.0, 1.0]
    assert not recwarn.list


def test_backup_keeps_the_names_older_versions_read(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / "scripts"))
    monkeypatch.setenv("NAIJASTATS_MIRROR", "0")
    http = importlib.import_module("naijastats._http")
    monkeypatch.setattr(http, "_get", http._get)  # the script replaces it; put it back after
    build = importlib.import_module("build_nbs_mirror")
    national = pd.DataFrame({"date": [1], "measure": ["food"], "cpi": [1.0], "cpi_12m_avg": [1.0]})
    monkeypatch.setattr(ns, "inflation", lambda: national)
    assert list(build.build("inflation", None).columns) == [
        "date",
        "measure",
        "index",
        "index_12m_avg",
    ]
    new = pd.DataFrame(
        {"date": pd.to_datetime(["2026-11-01"]), "state": "Kano", "measure": "food", "cpi": [2.0]}
    )
    old = new.rename(columns={"cpi": "index"}).assign(index=1.0, date=pd.Timestamp("2026-10-01"))
    monkeypatch.setattr(ns, "state_inflation", lambda start: new)
    both = build.build("state_inflation", old)
    assert list(both.columns) == ["date", "state", "measure", "index"]
    assert both["index"].tolist() == [2.0, 1.0]


def test_additions():
    assert issubclass(ns.NaijaDataError, RuntimeError)
    assert "m2" in ns.money_supply_series()["series"].tolist()
    assert "mpr" in ns.interest_rate_series()["series"].tolist()
    assert callable(ns.gdp_releases)
    pd.testing.assert_frame_equal(ns.states("south-south"), ns.states("South South"))
