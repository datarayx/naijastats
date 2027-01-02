"""Jobs, poverty and population for Nigeria's states, from National Bureau of Statistics reports.

NBS publishes these as PDF reports every year or so, not as data files, so the tables were read from
the reports once, checked, and bundled with naijastats. They work offline and only change when
naijastats is updated. The checks: every rate agrees with the counts it is made from, men and women
add up to the total, and the states add up to NBS's national figure.

For yearly national series use :func:`naijastats.world_bank`, for example ``ns.world_bank("population")``.
"""

from __future__ import annotations

from importlib import resources

import pandas as pd

from naijastats._deprecated import renamed_options
from naijastats._provenance import describe, used_release, with_source
from naijastats.states import states as _states
from naijastats.tools import state_name

__all__ = ["jobs", "population", "poverty"]

_DATA = resources.files("naijastats") / "data"
_SEX = ("total", "male", "female", "all")
_OLD_SEX = {"sex": {None: "all"}}  # sex=None was the way to ask for all three
_SOURCE = {
    "jobs_quarterly": (
        "Nigeria Labour Force Survey Q2 2024",
        "https://nigerianstat.gov.ng/pdfuploads/NLFS_Q2_2024.pdf",
    ),
    "jobs_state": (
        "Nigeria Labour Force Survey, Annual Report 2023",
        "https://nigerianstat.gov.ng/pdfuploads/Annual_Nigerian_Labour_Force_Survey_Report.pdf",
    ),
    "poverty_state": (
        "Nigeria Multidimensional Poverty Index 2022, Table D6",
        "https://nigerianstat.gov.ng/download/1241254",
    ),
    "population_state": (
        "Demographic Bulletin 2023, Annex 3 (National Population Commission projections)",
        "https://microdata.nigerianstat.gov.ng/index.php/catalog/182/related-materials",
    ),
}


def _read(name: str) -> pd.DataFrame:
    with (_DATA / f"{name}.csv").open("r", encoding="utf-8") as f:
        return pd.read_csv(f)


def _finish(df: pd.DataFrame, name: str, state, sex: str = "total") -> pd.DataFrame:
    if state is not None:
        asked = [state] if isinstance(state, str) else list(state)
        known = set(_states()["state"])
        names = [state_name(s) for s in asked]
        wrong = [str(a) for a, n in zip(asked, names) if n not in known]
        if wrong:
            raise ValueError(f"Unknown state: {', '.join(wrong)}. ns.states() lists them all.")
        df = df[df["state"].isin(names)]
    if "sex" in df:
        if sex not in _SEX:
            raise ValueError(f"sex must be one of {', '.join(_SEX)}")
        if sex != "all":
            df = df[df["sex"] == sex]
    report, url = _SOURCE[name]
    describe(title=report, source_url=url)
    used_release(report)
    return df.reset_index(drop=True)


@renamed_options(values=_OLD_SEX)
@with_source("jobs")
def jobs(level: str = "national", state=None, sex: str = "total") -> pd.DataFrame:
    """Unemployment and other job figures from the Nigeria Labour Force Survey. Works offline.

    Parameters
    ----------
    level : {"national", "state"}
        ``"national"``: quarterly, October 2022 to June 2024, the latest quarter NBS has reported.
        ``"state"``: each state in 2023.
    state : str or list of str, optional
        Only these states (implies ``level="state"``).
    sex : {"total", "male", "female", "all"}
        State figures only. ``"all"`` returns all three.

    Returns
    -------
    pandas.DataFrame
        Rates are in percent. National: ``date`` (first day of the quarter) and nine rates. State:
        ``year, state, sex, labour_force, employed, unemployed`` (people) and six rates.

    Notes
    -----
    Anyone who did an hour of paid work in the week counts as employed. NBS adopted this method in
    2023, so do not compare these with the 33.3% of 2020. There is no separate figure for the last
    quarter of 2023. The state figures come from a sample; those for young people rest on few
    interviews in some states.

    Examples
    --------
    >>> import naijastats as ns
    >>> float(ns.jobs().iloc[-1]["unemployment_rate"])
    4.3
    >>> float(ns.jobs(state="Lagos")["unemployment_rate"].iloc[0])
    5.5
    """
    if level not in ("national", "state"):
        raise ValueError('level must be "national" or "state"')
    if level == "state" or state is not None:
        return _finish(_read("jobs_state"), "jobs_state", state, sex)
    df = _read("jobs_quarterly")
    df["date"] = pd.to_datetime(df["date"])
    return _finish(df, "jobs_quarterly", None)


@with_source("poverty")
def poverty(state=None) -> pd.DataFrame:
    """People in each state who lack several basics at once, 2022. Works offline.

    This is NBS's multidimensional poverty index. It counts what people lack (health, education,
    living standards, work), not their income, so do not compare it with the national poverty line:
    ``ns.world_bank("SI.POV.NAHC")``.

    Parameters
    ----------
    state : str or list of str, optional
        Only these states.

    Returns
    -------
    pandas.DataFrame
        ``year, state, headcount_pct`` with its 95% interval (``headcount_low, headcount_high``),
        ``intensity_pct`` (average share of deprivations among the poor), ``mpi`` and
        ``poor_millions``. NBS says Borno's figure does not represent the whole state.

    Examples
    --------
    >>> import naijastats as ns
    >>> float(ns.poverty("Sokoto")["headcount_pct"].iloc[0])
    90.5
    """
    return _finish(_read("poverty_state"), "poverty_state", state)


@renamed_options(values=_OLD_SEX)
@with_source("population")
def population(state=None, sex: str = "total") -> pd.DataFrame:
    """Projected population of each state in 2023. Works offline.

    National Population Commission projections from the 2006 census, published by NBS. They are
    estimates: no state has been counted since 2006.

    Parameters
    ----------
    state : str or list of str, optional
        Only these states.
    sex : {"total", "male", "female", "all"}
        ``"all"`` returns all three.

    Returns
    -------
    pandas.DataFrame
        ``year, state, sex, population``.

    Examples
    --------
    >>> import naijastats as ns
    >>> int(ns.population()["population"].sum())
    221250127
    """
    return _finish(_read("population_state"), "population_state", state, sex)
