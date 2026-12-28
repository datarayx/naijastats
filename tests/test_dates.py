"""start= and end= mean the same thing in every function: a year or month covers all of it."""

import datetime as dt

import pandas as pd
import pytest

import naijastats as ns
from naijastats import cbn, monetary, oil
from naijastats._dates import bounds

DAYS = pd.date_range("2023-12-30", "2025-01-02")


@pytest.mark.parametrize("end", [2024, "2024", "2024-12", "Dec 2024", "2024-12-31"])
def test_end_covers_the_whole_period(end):
    lo, hi = bounds(2024, end)
    inside = DAYS[(DAYS >= lo) & (DAYS <= hi)]
    assert (inside[0], inside[-1]) == (pd.Timestamp("2024-01-01"), pd.Timestamp("2024-12-31"))


def test_dates_timestamps_and_no_bound():
    for day in (dt.date(2024, 6, 5), pd.Timestamp("2024-06-05"), "2024-06-05"):
        lo, hi = bounds(day, day)
        assert lo == pd.Timestamp("2024-06-05")
        assert pd.Timestamp("2024-06-05") <= hi < pd.Timestamp("2024-06-06")
    assert bounds() == (None, None)


@pytest.mark.parametrize("bad", [20240605, "June-ish"])
def test_bad_dates_raise(bad):
    with pytest.raises(ValueError):
        bounds(bad)


def _rates():
    return [
        {
            "currency": "US DOLLAR",
            "ratedate": f"{d:%Y-%m-%d}",
            "buyingrate": "1",
            "centralrate": "1",
            "sellingrate": "1",
        }
        for d in DAYS
    ]


@pytest.mark.parametrize(("start", "end"), [(2024, 2024), ("2024-01", "2024-12")])
def test_daily_functions_return_the_whole_year(fake_get, start, end):
    fake_get(cbn, _rates())
    assert len(ns.exchange_rates("USD", start=start, end=end)) == 366

    fake_get(
        cbn,
        [
            {"moveDate": f"{d:%d/%m/%Y}", "gross": "4e10", "liquid": "3e10", "blocked": "1e10"}
            for d in DAYS
        ],
    )
    assert len(ns.reserves(start=start, end=end)) == 366

    fake_get(oil, [{"postDate": f"{d:%d/%m/%Y}", "crudeOilPrice": "80"} for d in DAYS])
    assert len(ns.crude_oil(start=start, end=end, frequency="daily")) == 366

    fake_get(
        monetary,
        [
            {
                "ratedate": f"{d:%B-%d-%Y}",
                "ratetype": "Call",
                "range": "10 - 12",
                "weightedaverage": "11",
            }
            for d in DAYS
        ],
    )
    assert len(ns.interbank_rates("call", start=start, end=end)) == 366


def test_unknown_names_raise(fake_get):
    fake_get(cbn, _rates())
    with pytest.raises(ValueError, match=r"Unknown currency \['ZZZ'\].*US DOLLAR"):
        ns.exchange_rates(["USD", "zzz"])
    assert ns.exchange_rates("GBP").empty  # a real currency with no rows here
    fake_get(
        monetary,
        [{"ratedate": "May-05-2024", "ratetype": "Call", "range": "1", "weightedaverage": "1"}],
    )
    with pytest.raises(ValueError, match=r"Unknown rate \['cal'\].*call"):
        ns.interbank_rates("cal")
