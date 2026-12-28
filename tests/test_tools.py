"""Analysis helpers, with CPI and exchange rates passed in so nothing touches the network."""

import importlib

import numpy as np
import pandas as pd
import pytest

import naijastats as ns

tools = importlib.import_module("naijastats.tools")

CPI = pd.Series(
    [100.0, 110.0, 120.0, 132.0],
    index=pd.to_datetime(["2025-01-01", "2025-02-01", "2025-03-01", "2025-04-01"]),
)


# --------------------------------------------------------------------------- state names


def test_state_name_spellings():
    raw = ["NASSARAWA", "FCT Abuja", "Akwa-Ibom", "cross river state", " Lagos ", "FCT", "Soku"]
    assert list(ns.state_name(raw)) == [
        "Nasarawa",
        "Federal Capital Territory",
        "Akwa Ibom",
        "Cross River",
        "Lagos",
        "Federal Capital Territory",
        "Soku",
    ]
    assert ns.state_name("abuja") == "Federal Capital Territory"
    assert pd.isna(ns.state_name("Soku", errors="coerce"))
    with pytest.raises(ValueError, match="Soku"):
        ns.state_name("Soku", errors="raise")
    s = pd.Series(["kano", "KANO STATE"], index=[7, 9])
    assert ns.state_name(s).index.tolist() == [7, 9]


def test_merge_states_adds_reference_columns_and_warns():
    df = pd.DataFrame({"state": ["KANO", "FCT", "Soku"], "value": [1, 2, 3]})
    with pytest.warns(UserWarning, match="not states: Soku"):
        out = ns.merge_states(df)
    assert out.loc[out["state"] == "Kano", "zone"].item() == "North West"
    assert out.loc[out["state"] == "Federal Capital Territory", "iso_code"].item() == "NG-FC"
    assert pd.isna(out.loc[out["state"] == "Soku", "zone"].item())


def test_merge_states_different_columns():
    left = pd.DataFrame({"area": ["Nassarawa", "Kano"], "stunting": [30.0, 50.0]})
    right = pd.DataFrame({"state": ["NASARAWA", "KANO"], "faac": [5.0, 9.0]})
    out = ns.merge_states(left, right, left_on="area", right_on="state", how="inner")
    assert out.set_index("area")["faac"].to_dict() == {"Nasarawa": 5.0, "Kano": 9.0}
    with pytest.warns(UserWarning, match="no match on the right: Lagos"):
        ns.merge_states(pd.DataFrame({"state": ["Lagos"]}), right)
    with pytest.raises(KeyError, match="left_on"):
        ns.merge_states(left, right)


# --------------------------------------------------------------------------- deflate


def test_deflate_default_base_is_latest_month():
    df = pd.DataFrame(
        {"month": pd.to_datetime(["2025-01-01", "2025-03-01"]), "value": [100.0, 120.0]}
    )
    out = ns.deflate(df, cpi=CPI)
    assert out["value_real"].tolist() == pytest.approx([132.0, 132.0])
    assert "value_real" not in df.columns  # the input is not changed


def test_deflate_base_month_year_and_mid_month_dates():
    df = pd.DataFrame(
        {"date": pd.to_datetime(["2025-02-14", "2025-04-30"]), "price": [550.0, 660.0]}
    )
    out = ns.deflate(df, value="price", base="2025-01", cpi=CPI, name="real")
    assert out["real"].tolist() == pytest.approx([500.0, 500.0])
    out = ns.deflate(df, value="price", base="2025", cpi=CPI)
    assert out["price_real"].iloc[0] == pytest.approx(550 * 115.5 / 110)


def test_deflate_outside_cpi_warns_and_leaves_missing():
    df = pd.DataFrame({"date": pd.to_datetime(["2024-12-01", "2025-01-01"]), "value": [1.0, 1.0]})
    with pytest.warns(UserWarning, match="1 row"):
        out = ns.deflate(df, cpi=CPI)
    assert np.isnan(out["value_real"].iloc[0])
    with pytest.raises(ValueError, match="base month 2030-01"):
        ns.deflate(df.iloc[[1]], cpi=CPI, base="2030-01")


def test_deflate_annual_with_world_bank_style_table():
    wb = pd.DataFrame({"year": [2020, 2021, 2022], "value": [100.0, 120.0, 150.0]})
    budget = pd.DataFrame({"year": [2020, 2022], "value": [10.0, 15.0]})
    out = ns.deflate(budget, cpi=wb, frequency="annual", base="2020")
    assert out["value_real"].tolist() == pytest.approx([10.0, 10.0])


def test_deflate_uses_nbs_cpi_by_default(monkeypatch):
    nbs = importlib.import_module("naijastats.nbs")
    seen = {}

    def fake_inflation(measure=None, start=None, end=None):
        seen["measure"] = measure
        return pd.DataFrame({"date": CPI.index, "measure": measure, "cpi": CPI.to_numpy()})

    monkeypatch.setattr(nbs, "inflation", fake_inflation)
    s = pd.Series([100.0], index=pd.to_datetime(["2025-02-01"]))
    out = ns.deflate(s, measure="food")
    assert seen["measure"] == "food"
    assert out.iloc[0] == pytest.approx(120.0)


# --------------------------------------------------------------------------- naira and dollars

FX = pd.DataFrame(
    {
        "date": pd.to_datetime(["2025-01-02", "2025-01-03", "2025-01-31", "2025-02-03"]),
        "rate": [1500.0, 1600.0, 1700.0, 1400.0],
    }
)


def test_to_usd_daily_uses_last_rate_before_weekend():
    df = pd.DataFrame(
        {"date": pd.to_datetime(["2025-01-03", "2025-01-05"]), "value": [3200.0, 3200.0]}
    )
    out = ns.to_usd(df, fx=FX)
    assert out["value_usd"].tolist() == pytest.approx([2.0, 2.0])


def test_to_usd_monthly_average_and_to_naira():
    df = pd.DataFrame(
        {"month": pd.to_datetime(["2025-01-01", "2025-02-01"]), "value": [1600.0, 1400.0]}
    )
    out = ns.to_usd(df, fx=FX)
    assert out["value_usd"].tolist() == pytest.approx([1.0, 1.0])
    back = ns.to_naira(out, value="value_usd", fx=FX)
    assert back["value_usd_ngn"].tolist() == pytest.approx([1600.0, 1400.0])


def test_to_usd_fetches_cbn_rates_and_drops_suspect_days(monkeypatch):
    cbn = importlib.import_module("naijastats.cbn")
    calls = {}

    def fake_rates(currency=None, start=None, end=None, wide=False, rate="central"):
        calls.update(currency=currency, start=start, end=end)
        return pd.DataFrame(
            {
                "date": pd.to_datetime(["2025-03-03", "2025-03-04"]),
                "currency": "US DOLLAR",
                "central": [1500.0, 15000.0],
                "suspect": [False, True],
            }
        )

    monkeypatch.setattr(cbn, "exchange_rates", fake_rates)
    df = pd.DataFrame({"date": pd.to_datetime(["2025-03-04"]), "value": [3000.0]})
    out = ns.to_usd(df, frequency="daily")
    assert out["value_usd"].item() == pytest.approx(2.0)  # Monday's rate, not the 10x typo
    assert calls["currency"] == "USD" and calls["start"] == "2025-02-17"


def test_to_usd_bad_arguments():
    df = pd.DataFrame({"date": pd.to_datetime(["2025-01-03"]), "value": [1.0]})
    with pytest.raises(ValueError):
        ns.to_usd(df, fx=FX, rate="mid")
    with pytest.raises(KeyError, match="amount"):
        ns.to_usd(df, value="amount", fx=FX)


# --------------------------------------------------------------------------- rebase and growth


def _long():
    months = pd.date_range("2024-01-01", periods=14, freq="MS")
    a = pd.DataFrame({"date": months, "state": "Kano", "value": np.arange(100, 114, dtype=float)})
    b = pd.DataFrame(
        {"date": months, "state": "Lagos", "value": np.arange(200, 228, 2, dtype=float)}
    )
    return pd.concat([a, b], ignore_index=True)


def test_rebase_by_group_month_and_year():
    df = _long()
    out = ns.rebase(df, by="state")
    first = out.groupby("state")["value_index"].first()
    assert first.tolist() == pytest.approx([100.0, 100.0])
    out = ns.rebase(df, by="state", base="2024")
    kano = out[out["state"] == "Kano"].set_index("date")["value_index"]
    assert kano.iloc[0] == pytest.approx(100 * 100 / 105.5)
    with pytest.raises(ValueError, match="by="):
        ns.rebase(df)


def test_growth_matches_by_date_not_position():
    df = _long()
    df = df.drop(df[(df["state"] == "Kano") & (df["date"] == "2024-03-01")].index)
    out = ns.growth(df, kind="mom", by="state")
    kano = out[out["state"] == "Kano"].set_index("date")["value_mom_pct"]
    assert np.isnan(kano["2024-04-01"])  # March is missing, so no month-on-month for April
    assert kano["2024-02-01"] == pytest.approx(1.0)
    yoy = ns.growth(df, by="state").set_index(["state", "date"])["value_yoy_pct"]
    assert yoy[("Lagos", pd.Timestamp("2025-01-01"))] == pytest.approx(100 * (224 / 200 - 1))
    assert np.isnan(yoy[("Lagos", pd.Timestamp("2024-12-01"))])


def test_growth_annual_int_years_and_series():
    wb = pd.DataFrame({"year": [2020, 2021, 2023], "value": [100.0, 110.0, 121.0]})
    out = ns.growth(wb)
    assert out["value_yoy_pct"].iloc[1] == pytest.approx(10.0)
    assert np.isnan(out["value_yoy_pct"].iloc[2])  # 2022 missing
    s = pd.Series([1.0, 2.0], index=pd.to_datetime(["2025-01-01", "2025-02-01"]))
    assert ns.growth(s, kind="mom").iloc[1] == pytest.approx(100.0)
    with pytest.raises(ValueError):
        ns.growth(wb, kind="weekly")


# --------------------------------------------------------------------------- annual and quarterly

DAILY = pd.date_range("2023-01-01", "2024-12-31")
# 500 naira in January 2023, 100 more each quarter
RATE = pd.Series([500.0 + 100 * ((d.year - 2023) * 4 + d.quarter - 1) for d in DAILY], index=DAILY)
CPI2 = RATE.resample("MS").mean()


def _gdp(dates, frequency=None):
    df = pd.DataFrame({"date": pd.to_datetime(dates), "value": 1e6})
    if frequency:
        df.attrs["frequency"] = frequency
    return df


@pytest.fixture
def gdp_table(monkeypatch):
    gdp = importlib.import_module("naijastats.gdp")
    rows = [("annual", f"{y}-01-01") for y in (2023, 2024)]
    rows += [("quarterly", d) for d in pd.date_range("2023-01-01", periods=8, freq="QS")]
    frame = pd.DataFrame(rows, columns=["frequency", "date"]).assign(
        date=lambda d: pd.to_datetime(d["date"]), prices="nominal", sector="gdp", value=1e6
    )
    monkeypatch.setattr(gdp, "_nbs_frame", lambda: frame)


def test_gdp_uses_the_average_of_its_year_or_quarter(gdp_table, recwarn):
    year = RATE.groupby(RATE.index.year).mean()
    annual = ns.gdp("gdp", prices="nominal")
    assert ns.to_usd(annual, fx=RATE)["value_usd"].tolist() == pytest.approx(list(1e6 / year))
    # still known after filtering to one year, and for one column of a wide table
    one = annual[annual["date"] == "2023-01-01"]
    assert ns.to_usd(one, fx=RATE)["value_usd"].item() == pytest.approx(1e6 / year[2023])
    wide = ns.gdp("gdp", prices="nominal", wide=True)["gdp"]
    assert ns.to_usd(wide, fx=RATE).tolist() == pytest.approx(list(1e6 / year))
    back = ns.to_naira(ns.to_usd(annual, fx=RATE), value="value_usd", fx=RATE)
    assert back["value_usd_ngn"].tolist() == pytest.approx([1e6, 1e6])

    quarterly = ns.gdp("gdp", prices="nominal", frequency="quarterly")
    expected = [1e6 / (500 + 100 * i) for i in range(8)]
    assert ns.to_usd(quarterly, fx=RATE)["value_usd"].tolist() == pytest.approx(expected)
    assert not recwarn.list


def test_deflate_gdp_and_year_columns(gdp_table):
    cpi = CPI2.groupby(CPI2.index.year).mean()
    out = ns.deflate(ns.gdp("gdp", prices="nominal"), cpi=CPI2)
    assert out["value_real"].tolist() == pytest.approx([1e6 * cpi[2024] / cpi[2023], 1e6])
    table = pd.DataFrame({"year": [2023, 2024], "value": 1e6})
    assert ns.deflate(table, cpi=CPI2)["value_real"].tolist() == pytest.approx(
        out["value_real"].tolist()
    )
    q = ns.deflate(ns.gdp("gdp", prices="nominal", frequency="quarterly"), cpi=CPI2, base="2023-01")
    assert q["value_real"].tolist() == pytest.approx(
        [1e6 * 500 / (500 + 100 * i) for i in range(8)]
    )


def test_other_tables_that_look_annual_or_quarterly_warn():
    annual = _gdp(["2023-01-01", "2024-01-01"])
    with pytest.warns(UserWarning, match='look annual.*frequency="annual"'):
        out = ns.to_usd(annual, fx=RATE)
    assert out["value_usd"].iloc[0] == pytest.approx(1e6 / 500)  # unchanged unless asked
    assert ns.to_usd(annual, fx=RATE, frequency="annual")["value_usd"].iloc[0] < 1e6 / 600
    with pytest.warns(UserWarning, match='look quarterly.*frequency="quarterly"'):
        ns.deflate(_gdp(["2023-01-01", "2023-04-01", "2023-07-01"]), cpi=CPI2)


def test_a_label_that_does_not_fit_the_dates_is_ignored():
    df = _gdp(["2023-02-01", "2023-03-01"], "annual")
    assert ns.to_usd(df, fx=RATE)["value_usd"].tolist() == pytest.approx([2000.0, 2000.0])


def test_half_covered_year_warns():
    with pytest.warns(UserWarning, match="covers only part of 2023"):
        ns.to_usd(_gdp(["2023-01-01"], "annual"), fx=RATE["2023-10":])
    # one rate a year is already an average
    yearly = pd.DataFrame({"year": [2023], "rate": [645.0]})
    assert ns.to_usd(_gdp(["2023-01-01"], "annual"), fx=yearly)["value_usd"].item() == (
        pytest.approx(1e6 / 645)
    )
