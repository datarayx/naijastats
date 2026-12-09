import pandas as pd
import pytest

import naijastats as ns
from naijastats import monetary
from naijastats._http import NaijaDataError


def _money(i, year, month, period, m2, m1, m3=""):
    rec = {f: "" for f in monetary.MONEY_SERIES}
    rec.update(
        {
            "id": i,
            "tyear": year,
            "tmonth": month,
            "period": period,
            "moneySupply_M2": m2,
            "narrowMoney": m1,
            "moneySupply_M3": m3,
        }
    )
    return rec


MONEY = [
    _money(440, 2026, 10, "October 2026", "141145348.31", "46362990.84", "148066733.91"),
    _money(439, 2026, 9, "September 2026", "141002818.10", "44047951.55", "146602412.15"),
    _money(242, 1993, 1, "January 1993", "132439.82", "80000.00"),
    _money(241, 1960, 1960, " 1960", "272.40", "217.61"),  # annual row: tmonth holds the year
]


def _mm(i, year, month, mpr, tb, call="20.00", mrr=""):
    rec = {f: "10.00" for f in monetary.RATE_SERIES}
    rec.update(
        {
            "id": i,
            "tyear": year,
            "tmonth": month,
            "period": f"{month}/{year}",
            "mpr": mpr,
            "treasuryBill": tb,
            "interBankCallRate": call,
            "mrr": mrr,
        }
    )
    return rec


RATES = [
    _mm(253, 2026, 10, "23.00", "15.47"),
    _mm(252, 2026, 9, "23.00", "16.24", call="22.00"),
    _mm(12, 2006, 12, "10.00", "9.00", mrr=""),
    _mm(1, 2006, 1, "0.00", "13.68", call="27.06", mrr="13.00"),  # MPR not yet introduced
]


def _ib(i, date, kind, rng, wa):
    return {"id": i, "ratedate": date, "ratetype": kind, "range": rng, "weightedaverage": wa}


INTERBANK = [
    _ib(20288, "December-08-2026", "Call Rate", "20.0000 - 20.0000", "20.0000"),
    _ib(20289, "December-08-2026", "OBB Rate", "19.0000 - 20.0000", "19.9900"),
    _ib(17675, "March-21-2025", "Call Rate", "31% - 32%", "31.50"),
    _ib(17676, "March-21-2025", "Call Rate", "31% - 33%", "32.25"),  # later entry wins
    _ib(17000, "January-31-2023", "Call Rate", "10%-11%", "1050"),  # keying error: suspect
    _ib(16000, "October-26-2022", "OBB Rate", "NIL", "16,27"),  # decimal comma
    _ib(9000, "September-04-2012", "OBB", "-", "12.00"),  # old label
    _ib(8000, "October-24-2017", "OBB Rate", "100 - 160", "131.0000"),  # real squeeze: kept
    _ib(500, "November-04-2002", "7-Day", "NIL", "0.0000"),  # no trades
    _ib(400, "June-12-2003", "Call Rate", "-", "17.\r\n17.6800%"),  # two numbers: not guessed
    _ib(300, "March-19-2003", "7-Day", "17%", "17.4500%\r\n17.4500%"),
    _ib(6, "August-29-2001", "Call Rate", "20.0000-50.0000", "32.5200"),
]


@pytest.fixture
def feeds(monkeypatch):
    data = {monetary.MONEY_URL: MONEY, monetary.RATES_URL: RATES, monetary.INTERBANK_URL: INTERBANK}
    monkeypatch.setattr(monetary, "get_json", lambda url, params=None, timeout=30: data[url])


# ------------------------------------------------------------------ money supply


def test_money_monthly_default(feeds):
    df = ns.money_supply()
    assert list(df.columns) == ["date", "series", "value"]
    assert df["date"].min() == pd.Timestamp("1993-01-01")
    m3 = df[df["series"] == "m3"]
    assert len(m3) == 2  # blank before December 2009 is left out


def test_money_annual_and_wide(feeds):
    ann = ns.money_supply("m2", frequency="annual")
    assert ann["date"].tolist() == [pd.Timestamp("1960-01-01")] and ann["value"].item() == 272.40
    wide = ns.money_supply(["m1", "m2"], start="2026-01", wide=True)
    assert list(wide.columns) == ["m1", "m2"]
    assert wide.loc["2026-10-01", "m2"] == pytest.approx(141145348.31)


def test_money_bad_args(feeds):
    with pytest.raises(ValueError, match="Unknown series"):
        ns.money_supply("m4")
    with pytest.raises(ValueError):
        ns.money_supply(frequency="weekly")


# ------------------------------------------------------------------ interest rates


def test_rates_mpr_placeholder_dropped(feeds):
    mpr = ns.interest_rates("mpr")
    assert mpr["date"].min() == pd.Timestamp("2006-12-01")  # Jan 2006 "0.00" left out
    assert mpr.set_index("date").loc["2026-10-01", "value"] == 23.0


def test_rates_wide_and_mrr(feeds):
    wide = ns.interest_rates(["mpr", "treasury_bill"], wide=True)
    assert wide.loc["2026-09-01", "treasury_bill"] == 16.24
    assert ns.interest_rates("mrr")["date"].tolist() == [pd.Timestamp("2006-01-01")]


# ------------------------------------------------------------------ interbank


def test_interbank_cleaning(feeds):
    df = ns.interbank_rates()
    assert list(df.columns) == ["date", "rate", "value", "low", "high", "suspect"]
    assert set(df["rate"]) == {"call", "obb", "7-day"}
    assert not df.duplicated(["date", "rate"]).any()
    v = df.set_index(["date", "rate"])
    assert v.loc[("2025-03-21", "call"), "value"] == 32.25  # later entry
    assert v.loc[("2022-10-26", "obb"), "value"] == 16.27
    assert v.loc[("2003-03-19", "7-day"), "value"] == 17.45
    assert ("2002-11-04", "7-day") not in v.index  # 0 = no trades
    assert ("2003-06-12", "call") not in v.index  # ambiguous entry
    assert v.loc[("2001-08-29", "call"), ["low", "high"]].tolist() == [20.0, 50.0]


def test_interbank_suspect(feeds):
    df = ns.interbank_rates("call").set_index("date")
    assert df.loc["2023-01-31", "suspect"] and df.loc["2023-01-31", "value"] == 1050
    obb = ns.interbank_rates("OBB Rate").set_index("date")
    assert not obb.loc["2017-10-24", "suspect"]  # real 2017 squeeze


def test_interbank_wide_dates(feeds):
    wide = ns.interbank_rates(["call", "obb"], start="2026-01-01", wide=True)
    assert wide.loc["2026-12-08"].tolist() == [20.0, 19.99]


def test_malformed(monkeypatch):
    monkeypatch.setattr(monetary, "get_json", lambda url, params=None, timeout=30: {"x": 1})
    with pytest.raises(NaijaDataError):
        ns.interbank_rates()
    monkeypatch.setattr(
        monetary, "get_json", lambda url, params=None, timeout=30: [{"tyear": 2026}]
    )
    with pytest.raises(NaijaDataError, match="missing fields"):
        ns.money_supply()
