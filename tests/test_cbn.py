import pandas as pd
import pytest
from conftest import CBN_SAMPLE

import naijastats as ns
from naijastats import cbn
from naijastats._http import NaijaDataError


def test_long_format_and_types(fake_get):
    fake_get(cbn, CBN_SAMPLE)
    df = ns.exchange_rates()
    assert list(df.columns) == ["date", "currency", "buying", "central", "selling"]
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
