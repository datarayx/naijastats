"""UNICEF Data Warehouse: child and women's indicators for Nigeria, nationally and by state.

Source: the UNICEF Data Warehouse SDMX API, https://sdmx.data.unicef.org (no key needed). It holds
the published results of Nigeria's Multiple Indicator Cluster Surveys (MICS 2007, 2011, 2016-17,
2021) alongside DHS results and UN inter-agency estimates (child mortality from UN IGME,
vaccination coverage from WUENIC, malnutrition from the Joint Malnutrition Estimates, water and
sanitation from the JMP, maternal mortality from the MMEIG, population from UN DESA).

Some topics are measured in Nigeria only by MICS: child labour, violent discipline, early
childhood development, children with functional difficulties (disabilities) and foundational
reading and numeracy skills.

By state:
- under-5 and neonatal mortality: UN IGME model estimates for every year from 2000 to 2021, with
  90% uncertainty intervals (``CME_SUBNATIONAL`` dataflow);
- foundational reading and numeracy skills of children aged 7-14: MICS 2021
  (``EDUCATION_FLS_SUBNATIONAL`` dataflow).

Terms: UNICEF datasets are licensed CC BY 3.0 IGO. Cite UNICEF and the original source (the
``source`` column), for example: "UNICEF Data Warehouse, data.unicef.org, accessed <date>".
The full MICS microdata are not used here; they need registration at mics.unicef.org.
"""

from __future__ import annotations

import io
from urllib.parse import urlencode

import pandas as pd

from naijastats._http import NaijaDataError, get_text
from naijastats._provenance import with_source

API = "https://sdmx.data.unicef.org/ws/public/sdmxapi/rest/data"
CITATION = "UNICEF Data Warehouse, United Nations Children's Fund, data.unicef.org (CC BY 3.0 IGO)."

# Friendly name -> UNICEF indicator code (national, GLOBAL_DATAFLOW). Any other code also works.
INDICATORS = {
    # child and maternal mortality (UN IGME and MMEIG estimates, yearly)
    "under5_mortality": "CME_MRY0T4",
    "infant_mortality": "CME_MRY0",
    "neonatal_mortality": "CME_MRM0",
    "under5_deaths": "CME_TMY0T4",
    "stillbirth_rate": "CME_SBR",
    "maternal_mortality": "MNCH_MMR",
    # vaccination (WHO/UNICEF estimates, yearly)
    "dtp3_vaccination": "IM_DTP3",
    "measles_vaccination": "IM_MCV1",
    "bcg_vaccination": "IM_BCG",
    # nutrition
    "stunting": "NT_ANT_HAZ_NE2",
    "stunting_modelled": "NT_ANT_HAZ_NE2_MOD",
    "wasting": "NT_ANT_WHZ_NE2",
    "overweight_children": "NT_ANT_WHZ_PO2",
    "exclusive_breastfeeding": "NT_BF_EXBF",
    "minimum_acceptable_diet": "NT_CF_MAD",
    # water, sanitation and hygiene (JMP, yearly)
    "basic_water": "WS_PPL_W-ALB",
    "basic_sanitation": "WS_PPL_S-ALB",
    "open_defecation": "WS_PPL_S-OD",
    "basic_handwashing": "WS_PPL_H-B",
    # child protection
    "child_marriage_18": "PT_F_20-24_MRD_U18_TND",
    "child_marriage_15": "PT_F_20-24_MRD_U15_TND",
    "birth_registration": "PT_CHLD_Y0T4_REG",
    "fgm": "PT_F_15-49_FGM",
    "child_labour": "PT_CHLD_5-17_LBR_ECON-HC",
    "violent_discipline": "PT_CHLD_1-14_PS-PSY-V_CGVR",
    # early childhood and disability (MICS 2021)
    "early_childhood_development": "ECD_CHLD_LMPSL",
    "early_childhood_education": "ECD_CHLD_36-59M_EDU-PGM",
    "children_with_disabilities": "FD_FUNC_DIFFICULTY",
    # population (UN DESA)
    "population_under5": "DM_POP_U5",
    "population_under18": "DM_POP_U18",
    "life_expectancy": "DM_LIFE_EXP",
}
_NAMES = {v: k for k, v in INDICATORS.items()}

# State-level series: friendly name -> (dataflow, indicator code)
STATE_INDICATORS = {
    "under5_mortality": ("CME_SUBNATIONAL", "MRY0T4"),
    "neonatal_mortality": ("CME_SUBNATIONAL", "MRM0"),
    "foundational_reading": ("EDUCATION_FLS_SUBNATIONAL", "ED_FLS_READ"),
    "foundational_numeracy": ("EDUCATION_FLS_SUBNATIONAL", "ED_FLS_NUM"),
}
# UNICEF's admin-1 codes for Nigeria's 36 states and the FCT (alphabetical, FCT is 15)
STATE_CODES = [f"NGA-{i}_1" for i in range(1, 38)]

SEXES = {"_T": "total", "F": "female", "M": "male"}
LEVELS = ("national", "state")
COLUMNS = [
    "year",
    "period",
    "level",
    "indicator",
    "label",
    "sex",
    "age",
    "value",
    "ci_low",
    "ci_high",
    "unit",
    "source",
]


def _columns(level: str) -> list[str]:
    """Output columns: state figures also name the state."""
    return COLUMNS if level == "national" else [*COLUMNS[:3], level, *COLUMNS[3:]]


def _csv(flow: str, key: str, **params) -> pd.DataFrame:
    """Download one SDMX query as CSV (codes and labels) into a frame of strings."""
    query = urlencode({"format": "csv", "labels": "both", **params})
    url = f"{API}/UNICEF,{flow},1.0/{key}?{query}"
    try:
        text = get_text(url, timeout=90)
    except NaijaDataError as exc:
        # the API answers 404 "No Results Found" when a query matches nothing
        if getattr(getattr(exc.__cause__, "response", None), "status_code", None) == 404:
            return pd.DataFrame()
        raise
    if not text.strip():
        return pd.DataFrame()
    if text.lstrip().startswith(("<", "{")):
        raise NaijaDataError(f"Unexpected UNICEF API response from {url}")
    df = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
    if "OBS_VALUE" not in df.columns or "INDICATOR" not in df.columns:
        raise NaijaDataError(f"Unexpected UNICEF API response from {url}")
    return df


def _col(raw: pd.DataFrame, col: str, default=""):
    return raw[col] if col in raw else pd.Series(default, index=raw.index)


def _num(raw: pd.DataFrame, col: str) -> pd.Series:
    return pd.to_numeric(_col(raw, col).replace("", None), errors="coerce")


def _codes(indicator) -> list[str]:
    items = [indicator] if isinstance(indicator, str) else list(indicator)
    return [INDICATORS.get(str(i).strip().lower(), str(i).strip()) for i in items]


def _tidy(raw: pd.DataFrame, level: str, names: dict, source) -> pd.DataFrame:
    period = _col(raw, "TIME_PERIOD").astype(str)
    df = pd.DataFrame(
        {
            "year": pd.to_numeric(period.str[:4], errors="coerce").astype("Int64"),
            "period": period,
            "level": level,
            "indicator": raw["INDICATOR"].map(lambda c: names.get(c, c)),
            "label": _col(raw, "Indicator"),
            "sex": _col(raw, "SEX", "_T").map(lambda s: SEXES.get(s, s)),
            "age": _col(raw, "AGE", "_T").replace({"_T": "total", "": "total"}),
            "value": _num(raw, "OBS_VALUE"),
            "ci_low": _num(raw, "LOWER_BOUND"),
            "ci_high": _num(raw, "UPPER_BOUND"),
            "unit": _col(raw, "Unit of measure"),
            "source": source,
        }
    )
    if level != "national":
        df[level] = _col(raw, "Geographic area")
    return df.dropna(subset=["value"])


def _filter(df: pd.DataFrame, sex: str, start, end) -> pd.DataFrame:
    if sex != "all":
        df = df[df["sex"] == sex]
    if start is not None:
        df = df[df["year"] >= int(start)]
    if end is not None:
        df = df[df["year"] <= int(end)]
    return df


def _national(codes: list[str]) -> pd.DataFrame:
    raw = _csv("GLOBAL_DATAFLOW", f"NGA.{'+'.join(codes)}.")
    if raw.empty:
        return pd.DataFrame(columns=COLUMNS)
    source = _col(raw, "DATA_SOURCE").str.strip()
    return _tidy(raw, "national", _NAMES, source)


def _states(name: str) -> pd.DataFrame:
    flow, code = STATE_INDICATORS[name]
    names = {code: name}
    if flow == "CME_SUBNATIONAL":
        raw = _csv(flow, f"{'+'.join(STATE_CODES)}.{code}.._T.UN_IGME...")
        if raw.empty:
            return pd.DataFrame(columns=_columns("state"))
        # keep the latest round of UN IGME estimates if more than one is published
        years = pd.to_numeric(_col(raw, "SERIES_YEAR"), errors="coerce")
        raw = raw[years == years.max()] if years.notna().any() else raw
        df = _tidy(raw, "state", names, "UN IGME estimate")
    else:
        raw = _csv(flow, f".NGA.{code}.....")
        if raw.empty:
            return pd.DataFrame(columns=_columns("state"))
        raw = raw[
            (_col(raw, "GEOGRAPHY_TYPE") == "STATE")
            & (_col(raw, "WEALTH_QUINTILE", "_T") == "_T")
            & (_col(raw, "RESIDENCE", "_T") == "_T")
        ]
        survey = _col(raw, "SURVEY_ID").str.replace(
            r"^NGA_(\d{4})_MICS\d*$", r"MICS \1", regex=True
        )
        df = _tidy(raw, "state", names, survey)
    df["state"] = df["state"].replace(
        {"FCT Abuja": "Federal Capital Territory", "FCT": "Federal Capital Territory"}
    )
    return df


@with_source("unicef")
def unicef(
    indicator, level: str = "national", sex: str = "total", start=None, end=None
) -> pd.DataFrame:
    """Child and women's indicators for Nigeria from the UNICEF Data Warehouse.

    Includes Nigeria's MICS survey results, the UN's yearly estimates of child mortality,
    vaccination, malnutrition and water and sanitation, and state-level child mortality and
    learning.

    Parameters
    ----------
    indicator : str or list of str
        A friendly name such as ``"under5_mortality"``, ``"child_labour"``, ``"dtp3_vaccination"``
        (see :func:`unicef_indicators`), or any UNICEF indicator code such as ``"IM_DTP3"``.
    level : {"national", "state"}
        ``"state"`` (36 states and the FCT) is available for ``under5_mortality`` and
        ``neonatal_mortality`` (UN IGME estimates, every year 2000-2021) and for
        ``foundational_reading`` and ``foundational_numeracy`` (MICS 2021). For other state
        figures see :func:`naijastats.dhs`.
    sex : {"total", "female", "male", "all"}
        Which breakdown to return, where UNICEF publishes one. Default: totals only.
    start, end : int, optional
        Years, inclusive.

    Returns
    -------
    pandas.DataFrame
        ``year, period, level, indicator, label, sex, age, value, ci_low, ci_high, unit, source``,
        with a ``state`` column after ``level`` for state figures. ``period`` is the
        reference period as UNICEF gives it (e.g. ``"2018-10"`` for a survey's midpoint).
        ``source`` names the survey or estimate behind each figure: the same
        indicator and year can come from more than one source (e.g. a survey and a model
        estimate), and both are kept. ``ci_low``/``ci_high`` are the published confidence or
        uncertainty bounds, where given.

    Notes
    -----
    UNICEF data are licensed CC BY 3.0 IGO; cite UNICEF and the original source.
    """
    if level not in LEVELS:
        raise ValueError(f"level must be one of {LEVELS}")
    if sex not in ("total", "female", "male", "all"):
        raise ValueError("sex must be 'total', 'female', 'male' or 'all'")
    if level == "national":
        df = _national(_codes(indicator))
    else:
        items = [indicator] if isinstance(indicator, str) else list(indicator)
        unknown = [i for i in items if str(i).lower() not in STATE_INDICATORS]
        if unknown:
            raise ValueError(
                f"State figures from UNICEF are available for {sorted(STATE_INDICATORS)}; "
                f"got {unknown}. For other state indicators, see ns.dhs(..., level='state')."
            )
        frames = [_states(str(i).lower()) for i in items]
        df = pd.concat(
            [f for f in frames if not f.empty] or [pd.DataFrame(columns=_columns(level))]
        )
    df = _filter(df, sex, start, end)
    place = [] if level == "national" else [level]
    return (
        df[_columns(level)]
        .drop_duplicates()
        .sort_values(["indicator", *place, "year", "period", "sex", "source"])
        .reset_index(drop=True)
    )


@with_source("unicef", title="UNICEF indicators available for Nigeria")
def unicef_indicators(search: str | None = None, all_indicators: bool = False) -> pd.DataFrame:
    """List UNICEF indicators available for Nigeria.

    Parameters
    ----------
    search : str, optional
        Case-insensitive text to look for in the name (or, with ``all_indicators``, the label).
    all_indicators : bool, default False
        False: the indicators with friendly names (a fixed list, no download).
        True: every indicator UNICEF has for Nigeria (about 300), with the latest year and its
        source, fetched from the API.

    Returns
    -------
    pandas.DataFrame
        ``indicator, code, state_level`` for the friendly list;
        ``code, label, latest_year, latest_value, unit, source`` for all.
    """
    if not all_indicators:
        df = pd.DataFrame(
            {
                "indicator": list(INDICATORS)
                + [k for k in STATE_INDICATORS if k not in INDICATORS],
                "code": list(INDICATORS.values())
                + [STATE_INDICATORS[k][1] for k in STATE_INDICATORS if k not in INDICATORS],
            }
        )
        df["state_level"] = df["indicator"].isin(list(STATE_INDICATORS))
        if search:
            df = df[df["indicator"].str.contains(search, case=False, regex=False)]
        return df.reset_index(drop=True)
    raw = _csv("GLOBAL_DATAFLOW", "NGA.._T", lastNObservations=1)
    df = pd.DataFrame(
        {
            "code": raw["INDICATOR"],
            "label": _col(raw, "Indicator"),
            "latest_year": pd.to_numeric(_col(raw, "TIME_PERIOD").str[:4], errors="coerce").astype(
                "Int64"
            ),
            "latest_value": _num(raw, "OBS_VALUE"),
            "unit": _col(raw, "Unit of measure"),
            "source": _col(raw, "DATA_SOURCE"),
        }
    ).drop_duplicates("code")
    if search:
        df = df[df["label"].str.contains(search, case=False, regex=False, na=False)]
    return df.sort_values("code").reset_index(drop=True)
