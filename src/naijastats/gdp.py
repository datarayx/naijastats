"""Gross domestic product by economic activity: NBS (2019 base) and CBN (2010 base).

Two official series, never joined together:

* ``base="2019"`` (default): the National Bureau of Statistics' current national accounts, rebased
  to 2019 prices in 2025. Read from the Excel tables of NBS's GDP releases (Microdata Catalog 147):
  annual from 2019, quarterly from Q1 2023, for 46 activities. naijastats adds up the groups
  (agriculture, industry, services, manufacturing, ...) from their activities.
* ``base="2010"``: the previous 2010-base series as published by the Central Bank of Nigeria,
  https://www.cbn.gov.ng/rates/RealGDP.html: annual from 1981 and quarterly from 2010 to 2024.

Values are in billions of naira (NBS publishes millions; naijastats divides by 1,000).
"""

from __future__ import annotations

import re

import pandas as pd

from naijastats import _mirror, nbs
from naijastats._dates import between
from naijastats._http import NaijaDataError, get_json, get_text
from naijastats._provenance import describe, used_release, with_source

URLS = {
    "real": "https://www.cbn.gov.ng/api/GetAllRealGDP",
    "nominal": "https://www.cbn.gov.ng/api/GetAllNominalGDP",
}

# The two series have different publishers
_NBS_SOURCE = {
    "publisher": "National Bureau of Statistics (NBS)",
    "terms": "Public NBS publications; cite NBS",
}
_CBN_SOURCE = {
    "publisher": "Central Bank of Nigeria (CBN)",
    # both pages, so that real and nominal tables have equal details and can be joined
    "source_url": "https://www.cbn.gov.ng/rates/RealGDP.html; "
    "https://www.cbn.gov.ng/rates/NominalGDP.html",
    "terms": "Public information published by CBN; cite CBN as the source",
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


# --------------------------------------------------------------------------- NBS, 2019 base

NBS_GDP_URL = "https://microdata.nigerianstat.gov.ng/index.php/catalog/147/related-materials"
FIRST_REBASED_QUARTER = pd.Timestamp("2023-01-01")  # earliest quarter in NBS's rebased tables
_FIRST_REBASED_RELEASE = (2025, 1)  # Q1 2025: the first release on the 2019 base

# Row label in the NBS tables -> naijastats sector (first match wins; order matters).
_NBS_LABELS = [
    (r"crop production", "crop_production"),
    (r"livestock", "livestock"),
    (r"forestry", "forestry"),
    (r"fishing", "fishing"),
    (r"crude petroleum", "crude_petroleum_and_natural_gas"),
    (r"coal mining", "coal_mining"),
    (r"metal ores", "metal_ores"),
    (r"quarrying and other", "quarrying_and_other_minerals"),
    (r"oil refining", "oil_refining"),
    (r"cement", "cement"),
    (r"food,? beverage", "food_beverage_and_tobacco"),
    (r"textile", "textile_apparel_and_footwear"),
    (r"wood and wood", "wood_and_wood_products"),
    (r"pulp", "pulp_paper_and_paper_products"),
    (r"chemical", "chemical_and_pharmaceutical_products"),
    (r"non.?metallic", "non_metallic_products"),
    (r"plastic", "plastic_and_rubber_products"),
    (r"electrical and electronics", "electrical_and_electronics"),
    (r"basic metal", "basic_metal_iron_and_steel"),
    (r"motor vehicles", "motor_vehicles_and_assembly"),
    (r"other manufacturing", "other_manufacturing"),
    (r"electricity", "electricity_gas_steam_and_air_con"),
    (r"water supply", "water_supply_sewage_waste"),
    (r"construction", "construction"),
    (r"^trade", "trade"),
    (r"accommodation", "accommodation_and_food_services"),
    (r"road transport", "road_transport"),
    (r"rail transport", "rail_transport_and_pipelines"),
    (r"water transport", "water_transport"),
    (r"air transport", "air_transport"),
    (r"transport services", "transport_services"),
    (r"post and courier", "post_and_courier_services"),
    (r"telecommunications", "telecommunications_and_information_services"),
    (r"publishing", "publishing"),
    (r"motion pictures", "motion_pictures_sound_recording_and_music_production"),
    (r"broadcasting", "broadcasting"),
    (r"arts,? entertainment", "arts_entertainment_and_recreation"),
    (r"financial institutions", "financial_institutions"),
    (r"^insurance", "insurance"),
    (r"real estate", "real_estate"),
    (r"professional", "professional_scientific_and_technical_services"),
    (r"administrative", "administrative_and_support_services_business_services"),
    (r"public administration", "public_administration"),
    (r"^education", "education"),
    (r"human health", "human_health_and_social_services"),
    (r"other services", "other_services"),
    (r"^gdp.*basic price", "gdp_basic_prices"),
    (r"net indirect taxes", "net_taxes_on_products"),
    (r"^gdp.*market\s+price", "gdp"),
]
# Group headings in the NBS tables carry no values: their totals are computed from children.
_NBS_GROUPS = {
    "agriculture",
    "mining and quarrying",
    "manufacturing",
    "transportation and storage",
    "information and communication",
    "financial and insurance",
}


def _nbs_sector(label) -> str | None:
    text = re.sub(r"^\s*\d+\s*\.\s*", "", nbs._text(label))
    text = re.sub(r"\s+", " ", text).strip().lower()
    if not text or text in _NBS_GROUPS:
        return None
    for pattern, sector in _NBS_LABELS:
        if re.search(pattern, text):
            return sector
    return None


def _nbs_periods(raw: pd.DataFrame) -> dict[int, tuple[pd.Timestamp, str]]:
    """Map column index -> (date, "annual" | "quarterly") from the year (and quarter) header rows."""
    year_row = quarter_row = None
    for i in range(min(len(raw), 15)):
        cells = [nbs._text(v) for v in raw.iloc[i, 1:]]
        if year_row is None and sum(bool(re.fullmatch(r"(19|20)\d\d", c)) for c in cells) >= 1:
            year_row = i
        elif year_row is not None and sum(bool(re.fullmatch(r"Q[1-4]", c)) for c in cells) >= 2:
            quarter_row = i
            break
    if year_row is None:
        raise NaijaDataError("NBS GDP table layout not recognised (no year header)")
    periods: dict[int, tuple[pd.Timestamp, str]] = {}
    year = None
    for j in range(1, raw.shape[1]):
        y = nbs._text(raw.iat[year_row, j])
        if re.fullmatch(r"(19|20)\d\d", y):
            year = int(y)
        if year is None:
            continue
        if quarter_row is None:
            if re.fullmatch(r"(19|20)\d\d", y):
                periods[j] = (pd.Timestamp(year=year, month=1, day=1), "annual")
            continue
        q = nbs._text(raw.iat[quarter_row, j])
        if re.fullmatch(r"Q[1-4]", q):
            periods[j] = (pd.Timestamp(year=year, month=3 * int(q[1]) - 2, day=1), "quarterly")
        elif q.lower() == "total":
            periods[j] = (pd.Timestamp(year=year, month=1, day=1), "annual")
    return periods


def _parse_nbs_gdp(raw: pd.DataFrame) -> pd.DataFrame:
    """One NBS GDP sheet -> long table: date, frequency, prices, sector, value (billions)."""
    periods = _nbs_periods(raw)
    records = []
    block = None
    for i in range(len(raw)):
        label = nbs._text(raw.iat[i, 0])
        low = label.lower()
        if "current basic prices" in low and "=n=" in low:
            block = "nominal"
            continue
        if "constant basic prices" in low and "=n=" in low:
            block = "real"
            continue
        if "deflator" in low or "percentage" in low or "distribution" in low:
            block = None
        if block is None:
            continue
        sector = _nbs_sector(label)
        if sector is None:
            continue
        for j, (date, freq) in periods.items():
            value = pd.to_numeric(raw.iat[i, j], errors="coerce")
            if not pd.isna(value):
                records.append((date, freq, block, sector, float(value) / 1000))
    df = pd.DataFrame(records, columns=["date", "frequency", "prices", "sector", "value"])
    if df.empty:
        raise NaijaDataError("No GDP values found in the NBS table")
    return df.drop_duplicates(["date", "frequency", "prices", "sector"], keep="first")


def _nbs_gdp_sheet(excel: bytes, name: str) -> pd.DataFrame:
    import io

    engine = "calamine" if name.lower().endswith(".xls") else "openpyxl"
    book = pd.ExcelFile(io.BytesIO(excel), engine=engine)
    for sheet in book.sheet_names:
        raw = pd.read_excel(book, sheet_name=sheet, header=None, dtype=object)
        first = " ".join(nbs._text(v) for v in raw.iloc[:5, 0]).lower()
        if "current basic prices" in first:
            return _parse_nbs_gdp(raw)
    raise NaijaDataError(f"No GDP table found in {name}")


@with_source("gdp", title="NBS GDP releases on the 2019 base", **_NBS_SOURCE)
def gdp_releases() -> pd.DataFrame:
    """NBS GDP releases on the 2019 base that include Excel tables, newest first."""
    html = get_text(NBS_GDP_URL, check=nbs._check_catalog)
    rows = []
    for m in nbs._BLOCK_RE.finditer(html):
        title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group("title"))).strip()
        ext = m.group("ext").lower()
        if ext not in ("zip", "xlsx", "xls") or "expenditure" in title.lower():
            continue
        if "rebasing" in title.lower():
            kind, quarter = "rebasing", None
        else:
            q = re.search(r"Q([1-4])\s*(\d{4})", title)
            if not q or (int(q.group(2)), int(q.group(1))) < _FIRST_REBASED_RELEASE:
                continue
            kind = "quarterly"
            quarter = pd.Timestamp(year=int(q.group(2)), month=3 * int(q.group(1)) - 2, day=1)
        rows.append(
            {
                "title": title,
                "kind": kind,
                "quarter": quarter,
                "filename": m.group("fname"),
                "url": m.group("href"),
                "resource_id": int(m.group("id")),
            }
        )
    if not rows:
        raise NaijaDataError(
            f"No rebased GDP releases found on {NBS_GDP_URL}. The NBS page layout may have changed; "
            "please open an issue at https://github.com/datarayx/naijastats/issues"
        )
    return pd.DataFrame(rows).sort_values("resource_id", ascending=False).reset_index(drop=True)


def _nbs_release_frame(release: pd.Series) -> pd.DataFrame:
    from naijastats.food import _excels

    content = nbs._download(release["url"])
    parts = [_nbs_gdp_sheet(x, n) for x, n in _excels(content, release["filename"])]
    return pd.concat(parts, ignore_index=True).assign(_rid=release["resource_id"])


def _nbs_frame() -> pd.DataFrame:
    """All rebased GDP figures NBS publishes in Excel, newest release winning on overlaps."""
    releases = gdp_releases()
    parts = []
    for _, rel in releases[releases["kind"] == "rebasing"].head(1).iterrows():
        parts.append(_nbs_release_frame(rel))
    quarterly = releases[releases["kind"] == "quarterly"].sort_values("quarter")
    if not quarterly.empty:
        # The newest release has the latest quarters; the first rebased release goes back to
        # Q1 2023. Releases in between are read only if a quarter would otherwise be missing.
        chosen = [quarterly.iloc[-1]] + ([quarterly.iloc[0]] if len(quarterly) > 1 else [])
        frames = [_nbs_release_frame(r) for r in chosen]
        middle = list(quarterly.iloc[1:-1].itertuples(index=False))
        while middle and _quarter_gap(pd.concat(frames)):
            frames.append(_nbs_release_frame(pd.Series(middle.pop(0)._asdict())))
        parts.extend(frames)
    df = pd.concat(parts, ignore_index=True)
    df = df.sort_values("_rid", ascending=False).drop_duplicates(
        ["date", "frequency", "prices", "sector"], keep="first"
    )
    titles = releases.set_index("resource_id")["title"]
    used_release(*titles[df["_rid"].unique()])
    return _add_groups(df.drop(columns="_rid"))


def _quarter_gap(df: pd.DataFrame) -> bool:
    """True if a quarter is missing between the earliest and latest quarter in df."""
    q = df.loc[df["frequency"] == "quarterly", "date"].drop_duplicates()
    if q.empty:
        return False
    expected = pd.date_range(q.min(), q.max(), freq="QS")
    return len(expected) > len(q)


def _add_groups(df: pd.DataFrame) -> pd.DataFrame:
    """Add group totals (agriculture, industry, services, ...) by summing their children."""
    keys = ["date", "frequency", "prices"]
    wide = df.pivot_table(index=keys, columns="sector", values="value", aggfunc="first")
    # deepest groups first, so parents can use the sums of their children
    groups = [
        s
        for s in reversed(list(HIERARCHY))
        if s not in wide.columns and s in set(HIERARCHY.values())
    ]
    for g in groups:
        kids = [s for s, p in HIERARCHY.items() if p == g and s in wide.columns]
        if kids:
            wide[g] = wide[kids].sum(axis=1, min_count=len(kids))
    return (
        wide.reset_index()
        .melt(keys, var_name="sector", value_name="value")
        .dropna(subset=["value"])
    )


# --------------------------------------------------------------------------- CBN, 2010 base


def _cbn_frame(prices: str, frequency: str) -> pd.DataFrame:
    url = URLS[prices]
    data = get_json(url, timeout=60)
    if not isinstance(data, list):
        raise NaijaDataError(f"Unexpected CBN response from {url}: expected a list of records")
    if not data:
        return pd.DataFrame(columns=["date", "sector", "value"])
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
    return wide_df.melt("date", var_name="sector", value_name="value").dropna(subset=["value"])


# --------------------------------------------------------------------------- public API


@with_source("gdp")
def gdp(
    sector=None,
    prices: str = "real",
    frequency: str = "annual",
    start=None,
    end=None,
    wide=False,
    base: str = "2019",
):
    """GDP by economic activity, in billions of naira.

    Parameters
    ----------
    sector : str or list of str, optional
        e.g. ``"gdp"`` (total, at market prices), ``"agriculture"``, ``["industry", "services"]``,
        ``"crude_petroleum_and_natural_gas"``. Default: every sector. See
        :func:`gdp_sectors` for all names and how they nest.
    prices : {"real", "nominal"}
        ``"real"``: constant prices of the base year. ``"nominal"``: current prices.
    frequency : {"annual", "quarterly"}
    start, end : str or int, optional
        Inclusive bounds, e.g. ``2020`` or ``"2024-01"``.
    wide : bool, default False
        If True, one column per sector with dates as the index.
    base : {"2019", "2010"}
        ``"2019"`` (default): NBS's current series, annual from 2019 and quarterly from Q1 2023.
        ``"2010"``: the previous series via CBN, annual 1981-2024 and quarterly 2010-2024.
        The two bases measure GDP differently: do not join them into one series.

    Returns
    -------
    pandas.DataFrame
        ``date, sector, parent, value``. ``value`` is in billions of naira; ``parent`` is the
        sector it is part of (children add up to their parent). ``date`` is the first day of the
        year or quarter.
    """
    base = str(base)
    if base not in ("2019", "2010"):
        raise ValueError("base must be '2019' (NBS, current) or '2010' (CBN, previous)")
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

    cols = ["date", "sector", "parent", "value"]
    if base == "2010":
        describe(**_CBN_SOURCE)
        df = _cbn_frame(prices, frequency)
    else:
        try:
            df = _nbs_frame()
        except NaijaDataError as exc:  # NBS down or unreadable: use the nightly backup
            df = _mirror.load("gdp_2019", exc)
        describe(**_NBS_SOURCE)
        df = df[(df["prices"] == prices) & (df["frequency"] == frequency)][
            ["date", "sector", "value"]
        ]
    if df.empty:
        return pd.DataFrame(columns=cols)
    df = df.assign(parent=df["sector"].map(HIERARCHY))
    if wanted is not None:
        df = df[df["sector"].isin(wanted)]
    df = between(df, start, end)
    order = {s: i for i, s in enumerate(HIERARCHY)}
    df = df.assign(_o=df["sector"].map(order)).sort_values(["_o", "date"]).drop(columns="_o")
    df = df[cols].reset_index(drop=True)
    if wide:
        df = df.pivot(index="date", columns="sector", values="value")[
            [s for s in HIERARCHY if s in set(df["sector"])]
        ].sort_index()
    df.attrs["frequency"] = frequency  # read by to_usd() and deflate()
    return df
