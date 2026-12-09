import pytest
from conftest import WB_SAMPLE

import naijastats as ns
from naijastats import worldbank
from naijastats._http import NaijaDataError


def test_alias_resolves_and_drops_missing(fake_get):
    calls = fake_get(worldbank, WB_SAMPLE)
    df = ns.indicator("inflation")
    assert "FP.CPI.TOTL.ZG" in calls[0][0]
    assert "/country/NGA/" in calls[0][0]
    assert df["year"].tolist() == [2024, 2025]  # sorted, 2023 (None) dropped
    assert list(df.columns) == ["year", "value", "indicator", "code", "country"]


def test_raw_code_and_year_range(fake_get):
    calls = fake_get(worldbank, WB_SAMPLE)
    ns.indicator("SP.POP.TOTL", start=2010, end=2020, country="GHA")
    url, params = calls[0]
    assert "SP.POP.TOTL" in url and "/country/GHA/" in url
    assert params["date"] == "2010:2020"


def test_api_error_message(fake_get):
    fake_get(worldbank, [{"message": [{"key": "Invalid value"}]}])
    with pytest.raises(NaijaDataError):
        ns.indicator("NOT.A.CODE")


def test_list_indicators():
    tbl = ns.list_indicators()
    assert {"alias", "code", "description"} <= set(tbl.columns)
    assert "inflation" in tbl["alias"].values
