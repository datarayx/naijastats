"""Gross domestic product by economic activity, from the Central Bank of Nigeria (CBN).

Sources: the public JSON feeds behind CBN's GDP pages,
https://www.cbn.gov.ng/rates/RealGDP.html and https://www.cbn.gov.ng/rates/NominalGDP.html.
They carry NBS's national accounts (2010 base year): annual from 1981, quarterly from 2010,
in billions of naira, for about 55 activities that add up to total GDP.

NBS rebased GDP to 2019 prices in 2025; that series is not in these CBN feeds yet.
"""

from __future__ import annotations

import re

import pandas as pd

from naijastats._http import NaijaDataError, get_json

URLS = {
    "real": "https://www.cbn.gov.ng/api/GetAllRealGDP",
    "nominal": "https://www.cbn.gov.ng/api/GetAllNominalGDP",
}

# Totals: CBN's field names say "current" for both feeds; for real GDP they are constant prices.
_TOTALS = {
    "gdPatCurrentMarketPrices": "gdp",
    "gdPatCurrentBasicPrices": "gdp_basic_prices",
    "netTaxesOnProducts": "net_taxes_on_products",
}

# sector -> parent (None = top level). Children add up to their parent.
HIERARCHY = {
    "gdp": None,
    "gdp_basic_prices": "gdp",
    "net_taxes_on_products": "gdp",
    "agriculture": "gdp_basic_prices",
    "industry": "gdp_basic_prices",
    "services": "gdp_basic_prices",
    **dict.fromkeys(["crop_production", "livestock", "forestry", "fishing"], "agriculture"),
    **dict.fromkeys(
        [
            "mining_and_quarrying",
            "manufacturing",
            "electricity_gas_steam_and_air_con",
            "water_supply_sewage_waste",
            "construction",
        ],
        "industry",
    ),
    **dict.fromkeys(
        [
            "crude_petroleum_and_natural_gas",
            "coal_mining",
            "metal_ores",
            "quarrying_and_other_minerals",
        ],
        "mining_and_quarrying",
    ),
    **dict.fromkeys(
        [
            "oil_refining",
            "cement",
            "food_beverage_and_tobacco",
            "textile_apparel_and_footwear",
            "wood_and_wood_products",
            "pulp_paper_and_paper_products",
            "chemical_and_pharmaceutical_products",
            "non_metallic_products",
            "plastic_and_rubber_products",
            "electrical_and_electronics",
            "basic_metal_iron_and_steel",
            "motor_vehicles_and_assembly",
            "other_manufacturing",
        ],
        "manufacturing",
    ),
    **dict.fromkeys(
        [
            "trade",
            "accommodation_and_food_services",
            "transportation_and_storage",
            "information_and_communication",
            "arts_entertainment_and_recreation",
            "finance_and_insurance",
            "real_estate",
            "professional_scientific_and_technical_services",
            "administrative_and_support_services_business_services",
            "public_administration",
            "education",
            "human_health_and_social_services",
            "other_services",
        ],
        "services",
    ),
    **dict.fromkeys(
        [
            "road_transport",
            "rail_transport_and_pipelines",
            "water_transport",
            "air_transport",
            "transport_services",
            "post_and_courier_services",
        ],
        "transportation_and_storage",
    ),
    **dict.fromkeys(
        [
            "telecommunications_and_information_services",
            "publishing",
            "motion_pictures_sound_recording_and_music_production",
            "broadcasting",
        ],
        "information_and_communication",
    ),
    **dict.fromkeys(["financial_institutions", "insurance"], "finance_and_insurance"),
}

_QUARTER = {"Q1": 1, "Q2": 4, "Q3": 7, "Q4": 10}


def _snake(field: str) -> str:
    if field in _TOTALS:
        return _TOTALS[field]
    return re.sub(r"(?<=[a-z0-9])([A-Z])", r"_\1", field).lower()


def gdp_sectors() -> pd.DataFrame:
    """The sectors available in :func:`gdp`, with the sector each is part of.

    Returns
    -------
    pandas.DataFrame
        ``sector, parent, level``. Level 0 is total GDP; children add up to their parent.
    """

    def level(s):
        n = 0
        while HIERARCHY[s] is not None:
            s, n = HIERARCHY[s], n + 1
        return n

    return pd.DataFrame(
        [{"sector": s, "parent": p, "level": level(s)} for s, p in HIERARCHY.items()]
    )


def gdp(
    sector=None, prices: str = "real", frequency: str = "annual", start=None, end=None, wide=False
):
    """GDP by economic activity, in billions of naira (CBN, 2010 base year).

    Parameters
    ----------
    sector : str or list of str, optional
        e.g. ``"gdp"`` (total, at market prices), ``"agriculture"``, ``["industry", "services"]``,
        ``"crude_petroleum_and_natural_gas"``. Default: every sector. See
        :func:`gdp_sectors` for all names and how they nest.
    prices : {"real", "nominal"}
        ``"real"``: constant 2010 prices. ``"nominal"``: current prices.
    frequency : {"annual", "quarterly"}
        Annual from 1981; quarterly from 2010.
    start, end : str or int, optional
        Inclusive bounds, e.g. ``2000`` or ``"2015-01"``.
    wide : bool, default False
        If True, one column per sector with dates as the index.

    Returns
    -------
    pandas.DataFrame
        ``date, sector, parent, value``. ``value`` is in billions of naira; ``parent`` is the
        sector it is part of (children add up to their parent). ``date`` is the first day of the
        year or quarter.
    """
    if prices not in URLS:
        raise ValueError("prices must be 'real' or 'nominal'")
    if frequency not in ("annual", "quarterly"):
        raise ValueError("frequency must be 'annual' or 'quarterly'")
    wanted = None
    if sector is not None:
        wanted = [sector] if isinstance(sector, str) else list(sector)
        wanted = [str(s).strip().lower() for s in wanted]
        unknown = sorted(set(wanted) - set(HIERARCHY))
        if unknown:
            raise ValueError(f"Unknown sector {unknown}. See ns.gdp_sectors() for the list.")

    url = URLS[prices]
    data = get_json(url, timeout=60)
    if not isinstance(data, list):
        raise NaijaDataError(f"Unexpected CBN response from {url}: expected a list of records")
    cols = ["date", "sector", "parent", "value"]
    if not data:
        return pd.DataFrame(columns=cols)
    raw = pd.DataFrame.from_records(data)
    missing = {"tyear", "period", *_TOTALS} - set(raw.columns)
    if missing:
        raise NaijaDataError(
            f"Unexpected CBN response from {url}: missing fields {sorted(missing)}"
        )

    period = raw["period"].astype(str).str.strip()
    year = pd.to_numeric(raw["tyear"], errors="coerce")
    if frequency == "annual":
        keep = period.str.lower() == "annual"
        month = pd.Series(1, index=raw.index)
    else:
        keep = period.isin(_QUARTER)
        month = period.map(_QUARTER)
    raw, year, month = raw[keep], year[keep], month[keep]
    dates = pd.to_datetime({"year": year, "month": month, "day": 1}, errors="coerce")

    fields = [c for c in raw.columns if _snake(c) in HIERARCHY]
    wide_df = pd.DataFrame(
        {_snake(f): pd.to_numeric(raw[f], errors="coerce").to_numpy() for f in fields}
    )
    wide_df.insert(0, "date", dates.to_numpy())
    wide_df = wide_df.dropna(subset=["date"]).drop_duplicates("date", keep="last")
    df = wide_df.melt("date", var_name="sector", value_name="value").dropna(subset=["value"])
    df["parent"] = df["sector"].map(HIERARCHY)
    if wanted is not None:
        df = df[df["sector"].isin(wanted)]
    if start is not None:
        df = df[df["date"] >= pd.Timestamp(str(start))]
    if end is not None:
        e = pd.Timestamp(str(end))
        if re.fullmatch(r"\d{4}", str(end)):
            e = pd.Timestamp(year=int(end), month=12, day=31)
        df = df[df["date"] <= e]
    order = {s: i for i, s in enumerate(HIERARCHY)}
    df = df.assign(_o=df["sector"].map(order)).sort_values(["_o", "date"]).drop(columns="_o")
    df = df[cols].reset_index(drop=True)
    if wide:
        return df.pivot(index="date", columns="sector", values="value")[
            [s for s in HIERARCHY if s in set(df["sector"])]
        ].sort_index()
    return df
