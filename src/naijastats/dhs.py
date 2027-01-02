"""Demographic and Health Surveys (DHS): headline health and household indicators for Nigeria.

Source: The DHS Program Indicator Data API, https://api.dhsprogram.com . It serves the published
indicators (not the survey microdata) from Nigeria's DHS rounds (1990, 2003, 2008, 2013, 2018,
2024, 2025) and Malaria Indicator Surveys (2010, 2015, 2021): nationally, by geopolitical zone
(from 2003) and by state (from 2013), with confidence intervals where DHS publishes them.

Terms: the DHS Program asks every tool that uses the API to cite it. The citation is in
``ns.sources()`` and the docs; please include it in your work:

    The DHS Program Indicator Data API, The Demographic and Health Surveys (DHS) Program. ICF.
    Originally funded by the United States Agency for International Development (USAID).
    Available from api.dhsprogram.com.
"""

from __future__ import annotations

import pandas as pd

from naijastats._http import NaijaDataError, get_json
from naijastats._provenance import with_source

API = "https://api.dhsprogram.com/rest/dhs"
CITATION = (
    "The DHS Program Indicator Data API, The Demographic and Health Surveys (DHS) Program. ICF. "
    "Originally funded by the United States Agency for International Development (USAID). "
    "Available from api.dhsprogram.com."
)

# Friendly name -> DHS indicator ID. Any other DHS indicator ID can be used directly.
INDICATORS = {
    "under5_mortality": "CM_ECMR_C_U5M",
    "infant_mortality": "CM_ECMR_C_IMR",
    "neonatal_mortality": "CM_ECMR_C_NNR",
    "fertility_rate": "FE_FRTR_W_TFR",
    "adolescent_birth_rate": "FE_FRTR_W_A15",
    "modern_contraception": "FP_CUSA_W_MOD",
    "unmet_need_family_planning": "FP_NADA_W_UNT",
    "antenatal_care_4plus": "RH_ANCN_W_N4P",
    "skilled_birth_attendance": "RH_DELA_C_SKP",
    "facility_delivery": "RH_DELP_C_DHF",
    "basic_vaccination": "CH_VACC_C_BAS",
    "zero_dose": "CH_VACC_C_NON",
    "stunting": "CN_NUTS_C_HA2",
    "wasting": "CN_NUTS_C_WH2",
    "underweight": "CN_NUTS_C_WA2",
    "exclusive_breastfeeding": "CN_BRFS_C_EXB",
    "child_anaemia": "CN_ANMC_C_ANY",
    "women_anaemia": "AN_ANEM_W_ANY",
    "itn_use_children": "ML_NETC_C_ITN",
    "malaria_prevalence_rdt": "ML_PMAL_C_RDT",
    "improved_water": "WS_SRCE_H_IMP",
    "electricity": "HC_ELEC_H_ELC",
    "women_literacy": "ED_LITR_W_LIT",
}
_NAMES = {v: k for k, v in INDICATORS.items()}
LEVELS = ("national", "zone", "state")
ZONES = {"North Central", "North East", "North West", "South East", "South South", "South West"}
STATE_NAMES = {"FCT Abuja": "Federal Capital Territory"}
COLUMNS = [
    "survey",
    "year",
    "level",
    "indicator",
    "label",
    "value",
    "ci_low",
    "ci_high",
    "denominator",
]


def _columns(level: str) -> list[str]:
    """Output columns: figures for zones or states also name the zone or state."""
    return COLUMNS if level == "national" else [*COLUMNS[:3], level, *COLUMNS[3:]]


def _data(url: str, params: dict) -> list[dict]:
    """All records from a DHS API query (follows pages)."""
    out, page = [], 1
    while True:
        res = get_json(
            url, params={**params, "f": "json", "perpage": 5000, "page": page}, timeout=60
        )
        if not isinstance(res, dict) or "Data" not in res:
            raise NaijaDataError(f"Unexpected DHS API response from {url}")
        out.extend(res["Data"])
        if page >= int(res.get("TotalPages") or 1):
            return out
        page += 1


def _ids(indicator) -> list[str]:
    items = [indicator] if isinstance(indicator, str) else list(indicator)
    ids = []
    for item in items:
        key = str(item).strip()
        ids.append(INDICATORS.get(key.lower(), key.upper()))
    return ids


def _num(raw: pd.DataFrame, col: str):
    """A numeric column as an array; all-missing if DHS did not send it (blanks become NaN)."""
    if col not in raw:
        return [float("nan")] * len(raw)
    return pd.to_numeric(raw[col].replace("", None), errors="coerce").to_numpy()


def _area(label: str) -> tuple[str, str]:
    """DHS characteristic label -> (level, area name)."""
    s = str(label).strip()
    if s.startswith(".."):
        name = s.lstrip(".").strip()
        return "state", STATE_NAMES.get(name, name)
    if s in ZONES:
        return "zone", s
    return "region", s  # e.g. the 1990 survey's four old regions ("Northeast - 1990")


@with_source("dhs")
def dhs(indicator, level: str = "national", survey=None, start=None, end=None) -> pd.DataFrame:
    """Headline indicators from Nigeria's Demographic and Health Surveys.

    Parameters
    ----------
    indicator : str or list of str
        A friendly name such as ``"stunting"``, ``"under5_mortality"``, ``"fertility_rate"``
        (see :func:`dhs_indicators`), or any DHS indicator ID such as ``"CN_NUTS_C_HA2"``.
    level : {"national", "zone", "state"}
        National totals; the six geopolitical zones (from 2003); or the 36 states and the FCT
        (from 2013). ``"zone"`` also returns the four old regions used in 1990, with
        ``"region"`` in the ``level`` column.
    survey : str or list of str, optional
        DHS survey IDs such as ``"NG2024DHS"`` or ``"NG2021MIS"``. Default: all.
    start, end : int, optional
        Survey years, inclusive.

    Returns
    -------
    pandas.DataFrame
        ``survey, year, level, indicator, label, value, ci_low, ci_high, denominator``, with a
        ``state`` or ``zone`` column after ``level`` for state or zone figures.
        ``indicator`` is the friendly name where there is one, else the DHS ID. Values are as
        DHS publishes them (percent, or a rate per 1,000 for mortality, or children per woman for
        fertility; see ``label``). Where DHS publishes several versions of an estimate (e.g. a
        mortality rate over 5 or 10 years), its preferred one is returned.

    Notes
    -----
    Please cite the DHS Program in any work that uses these figures; see
    ``from naijastats.dhs import CITATION``.
    """
    if level not in LEVELS:
        raise ValueError(f"level must be one of {LEVELS}")
    ids = _ids(indicator)
    params = {
        "countryIds": "NG",
        "indicatorIds": ",".join(ids),
        "breakdown": "national" if level == "national" else "subnational",
    }
    if survey is not None:
        params["surveyIds"] = ",".join([survey] if isinstance(survey, str) else list(survey))
    if start is not None:
        params["surveyYearStart"] = int(start)
    if end is not None:
        params["surveyYearEnd"] = int(end)
    records = _data(f"{API}/data", params)
    if not records:
        return pd.DataFrame(columns=_columns(level))
    raw = pd.DataFrame.from_records(records)
    missing = {"SurveyId", "SurveyYear", "IndicatorId", "Value", "CharacteristicLabel"} - set(
        raw.columns
    )
    if missing:
        raise NaijaDataError(f"Unexpected DHS API response: missing fields {sorted(missing)}")
    if "IsPreferred" in raw.columns:
        raw = raw[pd.to_numeric(raw["IsPreferred"], errors="coerce") == 1]

    if level == "national":
        if "IsTotal" in raw.columns:
            raw = raw[pd.to_numeric(raw["IsTotal"], errors="coerce") == 1]
        places = [("national", "Nigeria")] * len(raw)
    else:
        places = [_area(x) for x in raw["CharacteristicLabel"]]
    df = pd.DataFrame(
        {
            "survey": raw["SurveyId"].to_numpy(),
            "year": pd.to_numeric(raw["SurveyYear"], errors="coerce").astype("Int64").to_numpy(),
            "level": [lv for lv, _ in places],
            level: [a for _, a in places],
            "indicator": raw["IndicatorId"].map(lambda i: _NAMES.get(i, i)).to_numpy(),
            "label": raw["Indicator"].to_numpy() if "Indicator" in raw else None,
            "value": _num(raw, "Value"),
            "ci_low": _num(raw, "CILow"),
            "ci_high": _num(raw, "CIHigh"),
            "denominator": _num(raw, "DenominatorWeighted"),
        }
    )
    if level == "zone":
        df = df[df["level"].isin(["zone", "region"])]
    elif level == "state":
        df = df[df["level"] == "state"]
    place = [] if level == "national" else [level]
    df = df.dropna(subset=["value"]).drop_duplicates(["survey", "level", *place, "indicator"])
    return (
        df[_columns(level)]
        .sort_values(["indicator", "year", "survey", "level", *place])
        .reset_index(drop=True)
    )


@with_source("dhs", title="DHS indicators available for Nigeria")
def dhs_indicators(search: str | None = None, all_indicators: bool = False) -> pd.DataFrame:
    """List DHS indicators available for Nigeria.

    Parameters
    ----------
    search : str, optional
        Case-insensitive text to look for in the indicator's label, e.g. ``"anemia"``.
    all_indicators : bool, default False
        False: the headline indicators that have friendly names (a fixed list, no download).
        True: all ~4,000 DHS indicators for Nigeria, fetched from the DHS API.

    Returns
    -------
    pandas.DataFrame
        ``indicator, code`` for the headline list; ``code, label, definition, topic`` for all.
    """
    if not all_indicators:
        df = pd.DataFrame({"indicator": list(INDICATORS), "code": list(INDICATORS.values())})
        if search:
            df = df[df["indicator"].str.contains(search, case=False, regex=False)]
        return df.reset_index(drop=True)
    recs = _data(
        f"{API}/indicators",
        {"countryIds": "NG", "returnFields": "IndicatorId,Label,Definition,Level1"},
    )
    df = pd.DataFrame.from_records(recs).rename(
        columns={
            "IndicatorId": "code",
            "Label": "label",
            "Definition": "definition",
            "Level1": "topic",
        }
    )
    df = df.reindex(columns=["code", "label", "definition", "topic"])
    if search:
        df = df[df["label"].str.contains(search, case=False, regex=False, na=False)]
    return df.reset_index(drop=True)
