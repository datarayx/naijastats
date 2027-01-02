"""World Bank indicators for Nigeria, with friendly names.

Source: World Bank Indicators API v2, https://api.worldbank.org/v2/ .
Any World Bank indicator code works; the aliases below are shortcuts.
"""

from __future__ import annotations

import pandas as pd

from naijastats._deprecated import renamed_options, warn_renamed
from naijastats._http import NaijaDataError, get_json
from naijastats._provenance import with_source

WB_URL = "https://api.worldbank.org/v2/country/{country}/indicator/{code}"

# alias -> (World Bank code, short description)
INDICATORS: dict[str, tuple[str, str]] = {
    "inflation": ("FP.CPI.TOTL.ZG", "Inflation, consumer prices (annual %)"),
    "cpi": ("FP.CPI.TOTL", "Consumer price index (2010 = 100)"),
    "gdp": ("NY.GDP.MKTP.CD", "GDP (current US$)"),
    "gdp_growth": ("NY.GDP.MKTP.KD.ZG", "GDP growth (annual %)"),
    "gdp_per_capita": ("NY.GDP.PCAP.CD", "GDP per capita (current US$)"),
    "population": ("SP.POP.TOTL", "Population, total"),
    "unemployment": ("SL.UEM.TOTL.ZS", "Unemployment (% of labour force, modelled ILO)"),
    "poverty_headcount": ("SI.POV.DDAY", "Poverty headcount at international poverty line (%)"),
    "life_expectancy": ("SP.DYN.LE00.IN", "Life expectancy at birth (years)"),
    "under5_mortality": ("SH.DYN.MORT", "Under-5 mortality rate (per 1,000 live births)"),
    "official_exchange_rate": (
        "PA.NUS.FCRF",
        "Official exchange rate (LCU per US$, period average)",
    ),
    "school_enrolment_primary": (
        "SE.PRM.ENRR",
        "School enrollment, primary (% gross)",
    ),
    "literacy_rate": (
        "SE.ADT.LITR.ZS",
        "Literacy rate, adult total (% of people ages 15 and above)",
    ),
    "maternal_mortality": (
        "SH.STA.MMRT",
        "Maternal mortality ratio (modeled estimate, per 100,000 live births)",
    ),
    "cereal_yield": (
        "AG.YLD.CREL.KG",
        "Cereal yield (kg per hectare)",
    ),
    "access_electricity": (
        "EG.ELC.ACCS.ZS",
        "Access to electricity (% of population)",
    ),
}


def world_bank_indicators() -> pd.DataFrame:
    """List the World Bank series that have short names in naijastats.

    Returns
    -------
    pandas.DataFrame
        ``indicator, code, label``: the short name, the World Bank code and what it measures.
    """
    return pd.DataFrame(
        [(name, code, label) for name, (code, label) in INDICATORS.items()],
        columns=["indicator", "code", "label"],
    )


def _resolve(name: str) -> str:
    return INDICATORS[name][0] if name in INDICATORS else name


@renamed_options({"name": "indicator"})
@with_source("world_bank")
def world_bank(
    indicator: str,
    start: int | None = None,
    end: int | None = None,
    country: str = "NGA",
) -> pd.DataFrame:
    """Annual World Bank series for Nigeria (or another ISO3 country code).

    Parameters
    ----------
    indicator : str
        A short name such as ``"inflation"`` (see :func:`world_bank_indicators`) or any World
        Bank code such as ``"FP.CPI.TOTL.ZG"``.
    start, end : int, optional
        Year bounds (inclusive).
    country : str, default "NGA"
        ISO3 code, so Nigeria can be compared with peers (e.g. ``"GHA"``).

    Returns
    -------
    pandas.DataFrame
        Columns ``year, value, indicator, code, country``, sorted by year, missing years dropped.
    """
    code = _resolve(indicator)
    params: dict[str, object] = {"format": "json", "per_page": 20000}
    if start is not None or end is not None:
        params["date"] = f"{start or 1960}:{end or 2100}"

    payload = get_json(WB_URL.format(country=country, code=code), params=params)

    if not isinstance(payload, list) or len(payload) < 2:
        msg = payload[0].get("message") if isinstance(payload, list) and payload else payload
        raise NaijaDataError(f"World Bank API returned no data for {code!r}: {msg}")
    rows = payload[1] or []

    df = pd.DataFrame(
        {
            "year": [int(r["date"]) for r in rows],
            "value": [r["value"] for r in rows],
            "indicator": [r["indicator"]["value"] for r in rows],
            "code": code,
            "country": [r.get("countryiso3code") or country for r in rows],
        }
    )
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return df.dropna(subset=["value"]).sort_values("year").reset_index(drop=True)


# --------------------------------------------------------------------------- old names


def indicator(
    name: str, start: int | None = None, end: int | None = None, country: str = "NGA"
) -> pd.DataFrame:
    """Old name of :func:`world_bank`. Works until naijastats 2.0."""
    warn_renamed("ns.indicator()", "ns.world_bank()")
    return world_bank(name, start=start, end=end, country=country)


def list_indicators() -> pd.DataFrame:
    """Old name of :func:`world_bank_indicators`, with its old column names. Works until 2.0."""
    warn_renamed("ns.list_indicators()", "ns.world_bank_indicators()")
    return world_bank_indicators().rename(columns={"indicator": "alias", "label": "description"})
