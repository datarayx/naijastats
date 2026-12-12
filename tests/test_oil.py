import pandas as pd
import pytest

import naijastats as ns
from naijastats import oil
from naijastats._http import NaijaDataError


def _m(i, year, month, price, prod, exp):
    return {
        "id": i,
        "tyear": year,
        "tmonth": month,
        "period": f"{month}/{year}",
        "crudeOilPrice": price,
        "domProd": prod,
        "crudeOilExp": exp,
    }


MONTHLY = [
    _m(261, 2026, 10, "127.27", "1.51", "1.06"),
    _m(244, 2025, 5, "65.90", "1.45", "1.00"),
    _m(172, 2020, 4, "14.28", "1.78", "1.33"),
    _m(1, 2006, 1, "63.85", "2.59", "2.14"),
]


def _d(i, date, price):
    return {"id": i, "postDate": date, "crudeOilPrice": price}


DAILY = [
    # a normal week around a keying error (28.11 for about 82, 28 Dec 2022)
    _d(100, "21/12/2022", "81.90"),
    _d(101, "22/12/2022", "82.30"),
    _d(102, "23/12/2022", "82.10"),
    _d(103, "27/12/2022", "82.00"),
    _d(104, "28/12/2022", "28.1100"),
    _d(105, "29/12/2022", "82.0400"),
    _d(106, "29/12/2022", "84.6500"),  # listed twice: the later entry is kept
    _d(107, "30/12/2022", "83.00"),
    _d(108, "03/01/2023", "82.50"),
    _d(109, "04/01/2023", "81.70"),
    # the April 2020 crash fell over several days: not flagged
    _d(50, "27/03/2020", "24.10"),
    _d(51, "30/03/2020", "20.50"),
    _d(52, "31/03/2020", "17.80"),
    _d(53, "01/04/2020", "11.03"),
    _d(54, "02/04/2020", "12.40"),
    _d(55, "03/04/2020", "15.26"),
    _d(56, "06/04/2020", "16.10"),
]


@pytest.fixture
def feeds(monkeypatch):
    data = {oil.MONTHLY_URL: MONTHLY, oil.DAILY_URL: DAILY}
    monkeypatch.setattr(oil, "get_json", lambda url, params=None, timeout=30: data[url])


def test_monthly(feeds):
    df = ns.crude_oil()
    assert list(df.columns) == ["date", "price", "production", "exports"]
    assert df["date"].is_monotonic_increasing
    assert df["date"].min() == pd.Timestamp("2006-01-01")
    row = df.set_index("date").loc["2026-10-01"]
    assert row.tolist() == [127.27, 1.51, 1.06]


def test_monthly_bounds(feeds):
    df = ns.crude_oil(start="2020-01", end="2025-12")
    assert df["date"].dt.strftime("%Y-%m").tolist() == ["2020-04", "2025-05"]


def test_daily_dates_duplicates_and_suspect(feeds):
    d = ns.crude_oil(frequency="daily").set_index("date")
    assert list(d.columns) == ["price", "suspect"]
    assert d.loc["2022-12-29", "price"] == 84.65  # later entry kept
    assert d.loc["2022-12-28", "suspect"] and d.loc["2022-12-28", "price"] == 28.11
    assert d.loc["2020-04-01", "price"] == 11.03 and not d.loc["2020-04-01", "suspect"]
    assert d["suspect"].sum() == 1
    assert d.index.is_unique


def test_bad_args_and_response(feeds, monkeypatch):
    with pytest.raises(ValueError):
        ns.crude_oil(frequency="weekly")
    monkeypatch.setattr(
        oil, "get_json", lambda url, params=None, timeout=30: [{"postDate": "01/01/2020"}]
    )
    with pytest.raises(NaijaDataError, match="missing fields"):
        ns.crude_oil(frequency="daily")
