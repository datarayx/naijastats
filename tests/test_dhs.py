import importlib

import pytest

import naijastats as ns
from naijastats._http import NaijaDataError

dhs = importlib.import_module("naijastats.dhs")


def _rec(survey, year, ind, label, value, *, char="Total", pref=1, total=1, lo="", hi="", den=""):
    return {
        "SurveyId": survey,
        "SurveyYear": year,
        "IndicatorId": ind,
        "Indicator": label,
        "Value": value,
        "CharacteristicLabel": char,
        "IsPreferred": pref,
        "IsTotal": total,
        "CILow": lo,
        "CIHigh": hi,
        "DenominatorWeighted": den,
    }


U5 = ("CM_ECMR_C_U5M", "Under-five mortality rate")
ST = ("CN_NUTS_C_HA2", "Children stunted")
NATIONAL = [
    _rec("NG1990DHS", 1990, *U5, 193, lo=171, hi=214),
    _rec("NG2024DHS", 2024, *U5, 110, lo=103, hi=117),
    _rec("NG2024DHS", 2024, *U5, 103, pref=0),  # 10-year estimate: not preferred
    _rec("NG2024DHS", 2024, *ST, 39.5, den=10396),
    _rec("NG2025DHS", 2025, *ST, 41.1, den=10012),
]
SUBNATIONAL = [
    _rec("NG1990DHS", 1990, *ST, 50.1, char="Northeast - 1990", total=0),
    _rec("NG2024DHS", 2024, *ST, 47.0, char="North West", total=0),
    _rec("NG2024DHS", 2024, *ST, 22.0, char="South South", total=0),
    _rec("NG2024DHS", 2024, *ST, 30.2, char="..FCT Abuja", total=0),
    _rec("NG2024DHS", 2024, *ST, 61.3, char="..Kebbi", total=0),
    _rec("NG2024DHS", 2024, *ST, 12.4, char="..Akwa Ibom", total=0),
]


@pytest.fixture
def api(monkeypatch):
    calls = []

    def fake(url, params=None, timeout=30):
        calls.append((url, dict(params or {})))
        if url.endswith("/indicators"):
            data = [
                {
                    "IndicatorId": "CN_ANMC_C_ANY",
                    "Label": "Children with any anemia",
                    "Definition": "...",
                    "Level1": "Anemia",
                },
                {
                    "IndicatorId": "CN_NUTS_C_HA2",
                    "Label": "Children stunted",
                    "Definition": "...",
                    "Level1": "Nutrition",
                },
            ]
        elif params.get("breakdown") == "national":
            data = NATIONAL
        else:
            data = SUBNATIONAL
        wanted = set((params or {}).get("indicatorIds", "").split(",")) - {""}
        if wanted:
            data = [d for d in data if d["IndicatorId"] in wanted]
        return {"Data": data, "TotalPages": 1, "RecordCount": len(data)}

    monkeypatch.setattr(dhs, "get_json", fake)
    return calls


def test_national_preferred_with_ci(api):
    df = ns.dhs("under5_mortality")
    assert list(df.columns) == dhs.COLUMNS
    assert df["year"].tolist() == [1990, 2024]
    row = df.set_index("year").loc[2024]
    assert (row["value"], row["ci_low"], row["ci_high"]) == (110, 103, 117)
    assert row["indicator"] == "under5_mortality" and row["area"] == "Nigeria"
    assert api[0][1]["indicatorIds"] == "CM_ECMR_C_U5M" and api[0][1]["countryIds"] == "NG"


def test_states_names_and_fct(api):
    df = ns.dhs("stunting", level="state")
    assert set(df["level"]) == {"state"}
    assert "Federal Capital Territory" in set(df["area"])
    assert set(df["area"]) <= set(ns.states()["state"])


def test_zones_and_old_regions(api):
    df = ns.dhs("stunting", level="zone")
    assert set(df["level"]) == {"zone", "region"}
    assert set(df[df["level"] == "zone"]["area"]) == {"North West", "South South"}
    assert df[df["level"] == "region"]["area"].tolist() == ["Northeast - 1990"]


def test_dhs_ids_and_lists_and_filters(api):
    df = ns.dhs(["CN_NUTS_C_HA2", "under5_mortality"], survey="NG2024DHS", start=2020)
    assert set(df["indicator"]) == {"stunting", "under5_mortality"}
    params = api[-1][1]
    assert params["surveyIds"] == "NG2024DHS" and params["surveyYearStart"] == 2020


def test_indicator_lists(api):
    head = ns.dhs_indicators()
    assert {"stunting", "under5_mortality", "fertility_rate"} <= set(head["indicator"])
    assert len(api) == 0  # the headline list needs no download
    allind = ns.dhs_indicators("anemia", all_indicators=True)
    assert allind["dhs_id"].tolist() == ["CN_ANMC_C_ANY"]


def test_bad_level_and_response(api, monkeypatch):
    with pytest.raises(ValueError):
        ns.dhs("stunting", level="lga")
    monkeypatch.setattr(dhs, "get_json", lambda url, params=None, timeout=30: {"oops": 1})
    with pytest.raises(NaijaDataError):
        ns.dhs("stunting")
