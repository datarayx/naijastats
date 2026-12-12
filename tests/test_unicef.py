import csv
import importlib
import io

import pytest

import naijastats as ns
from naijastats._http import NaijaDataError

unicef = importlib.import_module("naijastats.unicef")


def _csv(rows: list[dict]) -> str:
    cols = []
    for r in rows:
        cols += [k for k in r if k not in cols]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def _nat(ind, label, period, value, sex="_T", lo="", hi="", src="UN_IGME", age="_T"):
    return {
        "REF_AREA": "NGA",
        "Geographic area": "Nigeria",
        "INDICATOR": ind,
        "Indicator": label,
        "SEX": sex,
        "TIME_PERIOD": period,
        "OBS_VALUE": value,
        "LOWER_BOUND": lo,
        "UPPER_BOUND": hi,
        "Unit of measure": "Deaths per 1,000 live births",
        "DATA_SOURCE": src,
        "AGE": age,
    }


NATIONAL = [
    _nat("CME_MRY0T4", "Under-five mortality rate", "2023", "105.6", lo="85.1", hi="130.2"),
    _nat("CME_MRY0T4", "Under-five mortality rate", "2024", "102.2"),
    _nat("CME_MRY0T4", "Under-five mortality rate", "2024", "108.0", sex="M"),
    _nat("NT_ANT_HAZ_NE2", "Stunting", "2018-10", "36.8", src="Nigeria DHS 2018"),
    _nat("NT_ANT_HAZ_NE2", "Stunting", "2018-03", "33.1", src="NNHS 2018"),
    _nat("PT_CHLD_5-17_LBR_ECON-HC", "Child labour", "2021", "", src="MICS 2021"),  # no value
]


def _cme(code, name, period, value, series_year="2021", series="UN_IGME"):
    return {
        "REF_AREA": code,
        "Geographic area": name,
        "INDICATOR": "MRY0T4",
        "Indicator": "Under-five mortality rate",
        "SEX": "_T",
        "SERIES_NAME": series,
        "SERIES_YEAR": series_year,
        "TIME_PERIOD": period,
        "OBS_VALUE": value,
        "LOWER_BOUND": "1",
        "UPPER_BOUND": "2",
        "Unit of measure": "Deaths per 1,000 live births",
    }


CME = [
    _cme("NGA-17_1", "Imo", "2020-01", "105.1"),
    _cme("NGA-17_1", "Imo", "2021-01", "103.8"),
    _cme("NGA-17_1", "Imo", "2021-01", "999", series_year="2019"),  # older round: dropped
    _cme("NGA-15_1", "Federal Capital Territory", "2021-01", "70.2"),
]


def _fls(name, value, geo="STATE", sex="_T", wq="_T", res="_T"):
    return {
        "REF_AREA": "NGA_SNG2_20_2021_MICS6" if geo else "_T",
        "Geographic area": name,
        "INDICATOR": "ED_FLS_READ",
        "Indicator": "Foundational Reading Skills",
        "SEX": sex,
        "WEALTH_QUINTILE": wq,
        "RESIDENCE": res,
        "SURVEY_ID": "NGA_2021_MICS6",
        "GEOGRAPHY_TYPE": geo,
        "AGE": "Y7T14",
        "TIME_PERIOD": "2021",
        "OBS_VALUE": value,
        "LOWER_BOUND": "5.8",
        "UPPER_BOUND": "15.6",
        "Unit of measure": "%",
    }


FLS = [
    _fls("Kano", "9.6"),
    _fls("Kano", "11.0", sex="F"),
    _fls("Kano", "5.0", wq="B40"),
    _fls("Kano", "20.0", res="U"),
    _fls("Total across the survey subnational units", "26.8", geo=""),
]


@pytest.fixture
def api(monkeypatch):
    calls = []

    def fake(url, timeout=30):
        calls.append(url)
        if "GLOBAL_DATAFLOW" in url:
            return _csv(NATIONAL)
        if "CME_SUBNATIONAL" in url:
            return _csv(CME)
        if "EDUCATION_FLS_SUBNATIONAL" in url:
            return _csv(FLS)
        raise AssertionError(url)

    monkeypatch.setattr(unicef, "get_text", fake)
    return calls


def test_national(api):
    df = ns.unicef(["under5_mortality", "stunting", "child_labour"])
    assert "NGA.CME_MRY0T4+NT_ANT_HAZ_NE2+PT_CHLD_5-17_LBR_ECON-HC." in api[0]
    assert "format=csv" in api[0] and "labels=both" in api[0]
    assert list(df.columns) == unicef.COLUMNS
    u5 = df[df["indicator"] == "under5_mortality"]
    assert u5["value"].tolist() == [105.6, 102.2]  # totals only by default
    assert u5.iloc[0][["ci_low", "ci_high"]].tolist() == [85.1, 130.2]
    assert set(df["area"]) == {"Nigeria"} and set(df["level"]) == {"national"}
    # same indicator and year from two sources: both kept, labelled
    st = df[df["indicator"] == "stunting"]
    assert st["period"].tolist() == ["2018-03", "2018-10"] and st["year"].tolist() == [2018, 2018]
    assert set(st["source"]) == {"Nigeria DHS 2018", "NNHS 2018"}
    assert "child_labour" not in set(df["indicator"])  # blank value dropped


def test_sex_and_years(api):
    df = ns.unicef("under5_mortality", sex="all", start=2024)
    assert sorted(df["sex"]) == ["male", "total"]
    assert ns.unicef("CME_MRY0T4", sex="male")["value"].tolist() == [108.0]
    with pytest.raises(ValueError):
        ns.unicef("under5_mortality", sex="girls")


def test_states_mortality(api):
    df = ns.unicef("under5_mortality", level="state")
    url = api[0]
    assert "NGA-1_1+" in url and "NGA-37_1." in url and ".MRY0T4.._T.UN_IGME..." in url
    assert set(df["area"]) == {"Imo", "Federal Capital Territory"}
    assert 999 not in df["value"].tolist()  # only the latest round of estimates
    imo = df[df["area"] == "Imo"]
    assert imo["year"].tolist() == [2020, 2021] and imo["value"].tolist() == [105.1, 103.8]
    assert set(df["source"]) == {"UN IGME estimate"} and set(df["level"]) == {"state"}


def test_states_learning(api):
    df = ns.unicef("foundational_reading", level="state")
    assert df[["area", "value", "sex", "age", "source"]].values.tolist() == [
        ["Kano", 9.6, "total", "Y7T14", "MICS 2021"]
    ]
    girls = ns.unicef("foundational_reading", level="state", sex="female")
    assert girls["value"].tolist() == [11.0]


def test_state_level_unsupported(api):
    with pytest.raises(ValueError, match="ns.dhs"):
        ns.unicef("child_labour", level="state")
    with pytest.raises(ValueError):
        ns.unicef("under5_mortality", level="zone")


def test_bad_response(monkeypatch):
    monkeypatch.setattr(unicef, "get_text", lambda url, timeout=30: "<html>error</html>")
    with pytest.raises(NaijaDataError):
        ns.unicef("under5_mortality")
    monkeypatch.setattr(unicef, "get_text", lambda url, timeout=30: "NoResultsFound")
    with pytest.raises(NaijaDataError):
        ns.unicef("under5_mortality")


def test_indicators_list():
    df = ns.unicef_indicators()
    assert {"indicator", "code", "state_level"} <= set(df.columns)
    assert df.set_index("indicator").loc["foundational_reading", "state_level"]
    assert not df.set_index("indicator").loc["child_labour", "state_level"]
    assert ns.unicef_indicators("mortality")["indicator"].str.contains("mortality").all()


def test_no_results_is_empty(monkeypatch):
    import requests

    def fake(url, timeout=30):
        resp = requests.Response()
        resp.status_code = 404
        err = requests.HTTPError("404", response=resp)
        raise NaijaDataError("Could not fetch") from err

    monkeypatch.setattr(unicef, "get_text", fake)
    df = ns.unicef("NO_SUCH_CODE")
    assert df.empty and list(df.columns) == unicef.COLUMNS
