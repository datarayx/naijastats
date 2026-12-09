import pandas as pd
import pytest
from conftest import CBN_SAMPLE

import naijastats as ns
from naijastats import cbn
from naijastats._http import NaijaDataError


def test_long_format_and_types(fake_get):
    fake_get(cbn, CBN_SAMPLE)
    df = ns.exchange_rates()
    assert list(df.columns) == ["date", "currency", "buying", "central", "selling", "suspect"]
    assert not df["suspect"].any()
    assert pd.api.types.is_datetime64_any_dtype(df["date"])
    assert df["central"].dtype.kind == "f"
    assert len(df) == 4  # duplicate removed


def test_iso_alias_filter(fake_get):
    fake_get(cbn, CBN_SAMPLE)
    df = ns.exchange_rates(currency="usd")
    assert set(df["currency"]) == {"US DOLLAR"}
    assert df["central"].tolist() == [1355.3036, 1362.7331]


def test_date_bounds(fake_get):
    fake_get(cbn, CBN_SAMPLE)
    df = ns.exchange_rates(start="2026-11-18")
    assert df["date"].min() == pd.Timestamp("2026-11-18")


def test_wide(fake_get):
    fake_get(cbn, CBN_SAMPLE)
    wide = ns.exchange_rates(currency=["USD", "EUR"], wide=True, value="selling")
    assert list(wide.columns) == ["EURO", "US DOLLAR"]
    assert wide.loc[pd.Timestamp("2026-11-18"), "US DOLLAR"] == 1363.2331


def test_bad_value_arg():
    with pytest.raises(ValueError):
        ns.exchange_rates(value="mid")


def test_malformed_response(fake_get):
    fake_get(cbn, [{"currency": "US DOLLAR"}])
    with pytest.raises(NaijaDataError):
        ns.exchange_rates()


def test_empty_response(fake_get):
    fake_get(cbn, [])
    assert ns.exchange_rates().empty


# ---------------------------------------------------------------- archive


def _row(i, cur, date, b, c, s):
    return {
        "id": i,
        "currency": cur,
        "ratedate": date,
        "buyingrate": str(b),
        "centralrate": str(c),
        "sellingrate": str(s),
    }


ARCHIVE = [
    _row(1, "US DOLLAR", "2003-12-08", 136.3, 136.8, 137.3),
    _row(
        2, "US DOLLAR", "2003-12-09", 136.3, 1376.8, 137.3
    ),  # keying error, as in the real archive
    _row(3, "US DOLLAR", "2003-12-10", 136.13, 136.63, 137.13),
    _row(4, "US DOLLAR ", "2012-08-09", 156.5, 157.0, 157.5),  # trailing space
    _row(5, "EURO\t", "2012-08-07", 190.0, 191.0, 192.0),  # tab
    _row(6, "DANISH KRONER", "2012-08-28", 25.0, 25.1, 25.2),  # old name
    _row(7, "NAIRA", "2010-07-08", 0.26, 0.27, 0.28),  # not a currency rate
    _row(9, "US DOLLAR", "2024-02-22", 1439.621, 1440.121, 1440.621),
    _row(8, "US DOLLAR", "2024-02-22", 1488.396, 1488.896, 1489.396),  # superseded (lower id)
    _row(10, "US DOLLAR", "2016-06-17", 196.0, 196.5, 197.0),
    _row(11, "US DOLLAR", "2016-06-20", 279.0, 279.5, 280.0),  # real devaluation: not suspect
    _row(12, "US DOLLAR", "2016-06-21", 283.0, 283.5, 284.0),
    _row(13, "US DOLLAR", "2016-01-25", 196.0, 197.5, 197.0),  # central above selling
    # wrong, right, wrong on consecutive days (DKK, June 2025): only the wrong days are flagged
    *[
        _row(20 + i, "DANISH KRONA", f"2025-06-{d}", v - 0.1, v, v + 0.1)
        for i, (d, v) in enumerate(
            [
                ("13", 239.1),
                ("16", 239.4),
                ("17", 239.39),
                ("18", 1782.25),
                ("19", 238.42),
                ("20", 1781.37),
                ("23", 238.84),
                ("24", 240.87),
                ("25", 240.1),
            ]
        )
    ],
] + [
    _row(100 + i, r["currency"], r["ratedate"], r["buyingrate"], r["centralrate"], r["sellingrate"])
    for i, r in enumerate(CBN_SAMPLE)
]


@pytest.fixture
def two_feeds(monkeypatch):
    calls = []

    def fake(url, params=None, timeout=30):
        calls.append(url)
        return ARCHIVE if url == cbn.CBN_ARCHIVE_URL else CBN_SAMPLE

    monkeypatch.setattr(cbn, "get_json", fake)
    cbn._archive.cache_clear()
    yield calls
    cbn._archive.cache_clear()


def test_recent_window_does_not_download_archive(two_feeds):
    ns.exchange_rates("USD", start="2026-11-18")
    assert cbn.CBN_ARCHIVE_URL not in two_feeds


def test_old_start_uses_archive_once(two_feeds):
    df = ns.exchange_rates("USD", start="2003-01-01")
    ns.exchange_rates("EUR", start="2003-01-01")
    assert two_feeds.count(cbn.CBN_ARCHIVE_URL) == 1  # cached for the session
    assert df["date"].min() == pd.Timestamp("2003-12-08")
    assert df["date"].max() == pd.Timestamp("2026-11-18")


def test_archive_cleaning(two_feeds):
    df = ns.exchange_rates(start="2001-12-10")
    assert "NAIRA" not in set(df["currency"])
    assert {"US DOLLAR", "EURO", "DANISH KRONA"} <= set(df["currency"])
    assert not df.duplicated(["date", "currency"]).any()
    dup = df[(df["currency"] == "US DOLLAR") & (df["date"] == "2024-02-22")]
    assert dup["central"].item() == 1440.121  # CBN's later entry


def test_suspect_flags_keying_errors_not_real_moves(two_feeds):
    usd = ns.exchange_rates("USD", start="2001-12-10").set_index("date")
    assert usd.loc["2003-12-09", "suspect"]
    assert usd.loc["2003-12-09", "central"] == 1376.8  # value kept as published
    assert usd.loc["2016-01-25", "suspect"]  # central above selling
    assert not usd.loc["2016-06-20", "suspect"]  # devaluation is real
    assert not usd.loc["2003-12-08", "suspect"]
    dkk = ns.exchange_rates("DKK", start="2025-06-01").set_index("date")["suspect"]
    assert dkk[dkk].index.strftime("%d").tolist() == ["18", "20"]


def test_end_before_window_uses_archive(two_feeds):
    df = ns.exchange_rates("USD", end="2004-01-01")
    assert len(df) == 3


def test_xdr_alias(two_feeds):
    assert cbn._normalise_currency("xdr") == "SDR"
