"""National Bureau of Statistics (NBS): Selected Food Price Watch.

Source: the NBS Microdata Catalog, "Selected Food Price Watch" (NGA-NBS-FOODPW),
https://microdata.nigerianstat.gov.ng/index.php/catalog/162/related-materials

Each monthly release includes an Excel table with two sheets:

* the national table - average price of about 42 food items for the month, the same month a
  year earlier and the previous month, month-on-month and year-on-year change, and the
  highest- and lowest-priced state for each item;
* "Zone All item" - the average price of each item in the six geopolitical zones.

The Excel tables do not include every state's price for every item (that detail is only in
the PDF report), so naijastats provides national and zone prices plus the highest and lowest
state for each item.
"""

from __future__ import annotations

import io
import re
import warnings
import zipfile

import pandas as pd

from naijastats import _mirror, nbs
from naijastats._dates import bounds
from naijastats._http import NaijaDataError, get_text
from naijastats._provenance import used_release, with_source

CATALOG_URL = "https://microdata.nigerianstat.gov.ng/index.php/catalog/162/related-materials"

LEVELS = ("national", "zone")

_MONTH_NAMES = "|".join(sorted(nbs._MONTHS, key=len, reverse=True))
_TITLE_MONTHS_RE = re.compile(
    rf"\b(?P<m1>{_MONTH_NAMES})(?:\s*[-–]\s*(?P<m2>{_MONTH_NAMES}))?\s+(?P<y>\d{{4}})\b",
    re.IGNORECASE,
)
_FILE_MONTH_RE = re.compile(r"(?P<m>[A-Za-z]{3,9})[\s_-]*(?P<y>\d{4}|\d{2})(?!\d)")
_HEADER_MONTH_RE = re.compile(
    r"average\s+of\s+(?P<m>[A-Za-z]{3,9})\.?\s*[-_ ]\s*(?P<y>\d{4}|\d{2})\b", re.IGNORECASE
)
# NBS names the item column "Item Label", "Item Labels", "Items Label" or "Row Labels"
_ITEM_HEADER_RE = re.compile(r"^(items?|row)\s+labels?$", re.IGNORECASE)
_STATE_PRICE_RE = re.compile(r"^(?P<state>.*?)\s*\(\s*(?P<price>[-\d.,]+)\s*\)\s*$")

# Item labels NBS writes differently between the two sheets of the same release.
ITEM_ALIASES = {"Smoked fish": "Smoked fish (Mackerel)"}

ZONE_NAMES = {
    "north central": "North Central",
    "north east": "North East",
    "north west": "North West",
    "south east": "South East",
    "south south": "South South",
    "south west": "South West",
}


# --------------------------------------------------------------------------- helpers


def _month(name: str, year: str) -> pd.Timestamp | None:
    m = nbs._MONTH3.get(name.strip().lower()[:3])
    if m is None:
        return None
    y = int(year)
    y = y + 2000 if y < 100 else y
    return pd.Timestamp(year=y, month=m, day=1)


def _clean_item(label) -> str:
    s = re.sub(r"\s+", " ", nbs._text(label)).strip().rstrip(",").strip()
    return ITEM_ALIASES.get(s, s)


def _state_price(cell) -> tuple[str | None, float]:
    s = nbs._text(cell)
    m = _STATE_PRICE_RE.match(s)
    if not m:
        return (s or None), float("nan")
    state = m.group("state").strip()
    state = nbs._STATE_NAMES.get(state.lower(), state)
    return state, pd.to_numeric(m.group("price").replace(",", ""), errors="coerce")


# --------------------------------------------------------------------------- releases


def _months_from_title(title: str, filename: str) -> list[pd.Timestamp]:
    t = _TITLE_MONTHS_RE.search(title)
    if t:
        first = _month(t.group("m1"), t.group("y"))
        if t.group("m2"):
            last = _month(t.group("m2"), t.group("y"))
            return (
                list(pd.date_range(first, last, freq="MS"))
                if first and last and last >= first
                else [first]
            )
        return [first] if first else []
    # Some titles have no year ("March Tables"): fall back to the file name (e.g. "..._Mar_25.xlsx")
    for m in _FILE_MONTH_RE.finditer(filename):
        ts = _month(m.group("m"), m.group("y"))
        if ts is not None:
            return [ts]
    return []


@with_source("food_prices", title="NBS Selected Food Price Watch releases")
def food_releases() -> pd.DataFrame:
    """List NBS Selected Food Price Watch releases that include Excel tables.

    Returns
    -------
    pandas.DataFrame
        ``months, title, extension, filename, url, resource_id``, newest first. ``months``
        is the list of months a release covers (one release covers August and September 2025).
    """
    html = get_text(CATALOG_URL, check=nbs._check_catalog)
    rows = []
    for m in nbs._BLOCK_RE.finditer(html):
        title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group("title"))).strip()
        ext = m.group("ext").lower()
        if "food price" not in title.lower() or ext not in ("zip", "xlsx", "xls"):
            continue
        rows.append(
            {
                "months": _months_from_title(title, m.group("fname")),
                "title": title,
                "extension": ext,
                "filename": m.group("fname"),
                "url": m.group("href"),
                "resource_id": int(m.group("id")),
            }
        )
    if not rows:
        raise NaijaDataError(
            f"No Food Price Watch releases found on {CATALOG_URL}. The NBS page layout may have "
            "changed; please open an issue at https://github.com/datarayx/naijastats/issues"
        )
    return pd.DataFrame(rows).sort_values("resource_id", ascending=False).reset_index(drop=True)


# --------------------------------------------------------------------------- parsing


def _excels(content: bytes, filename: str) -> list[tuple[bytes, str]]:
    """All Excel files in a release (a ZIP may hold more than one month)."""
    if filename.lower().endswith((".xlsx", ".xls")):
        return [(content, filename)]
    if zipfile.is_zipfile(io.BytesIO(content)):
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            names = [
                n
                for n in z.namelist()
                if n.lower().endswith((".xlsx", ".xls")) and "__macosx" not in n.lower()
            ]
            if not names:
                raise NaijaDataError(f"No Excel tables found inside {filename}")
            return [(z.read(n), n) for n in sorted(names)]
    raise NaijaDataError(f"{filename} is not a ZIP or Excel file")


def _header_row(raw: pd.DataFrame) -> int | None:
    for i in range(min(len(raw), 10)):
        if any(_ITEM_HEADER_RE.match(nbs._text(v)) for v in raw.iloc[i]):
            return i
    return None


class _MissingPrices(NaijaDataError):
    def __init__(self, month: pd.Timestamp):
        self.month = month
        super().__init__(f"No usable prices in the Food Price Watch table for {month:%Y-%m}")


def _parse_national(raw: pd.DataFrame) -> pd.DataFrame:
    h = _header_row(raw)
    if h is None:
        raise NaijaDataError(
            "Food Price Watch table layout not recognised (no 'Item Label' header)"
        )
    head = [nbs._text(v) for v in raw.iloc[h]]
    item_col = next(j for j, v in enumerate(head) if _ITEM_HEADER_RE.match(v))
    avg_cols = []
    for j, v in enumerate(head):
        m = _HEADER_MONTH_RE.search(v)
        if m:
            ts = _month(m.group("m"), m.group("y"))
            if ts is not None:
                avg_cols.append((ts, j))
    if not avg_cols:
        raise NaijaDataError(
            "Food Price Watch table layout not recognised (no 'Average of <month>' columns)"
        )
    month, price_col = max(avg_cols)

    def col(name):
        return next((j for j, v in enumerate(head) if v.lower() == name), None)

    mom_col, yoy_col, hi_col, lo_col = col("mom"), col("yoy"), col("highest"), col("lowest")
    records = []
    for i in range(h + 1, len(raw)):
        item = _clean_item(raw.iloc[i, item_col])
        if not item:
            continue
        price = pd.to_numeric(raw.iloc[i, price_col], errors="coerce")
        if pd.isna(price):
            continue
        hi_state, hi_price = (
            _state_price(raw.iloc[i, hi_col]) if hi_col is not None else (None, float("nan"))
        )
        lo_state, lo_price = (
            _state_price(raw.iloc[i, lo_col]) if lo_col is not None else (None, float("nan"))
        )
        records.append(
            {
                "date": month,
                "item": item,
                "price": price,
                "mom_pct": pd.to_numeric(raw.iloc[i, mom_col], errors="coerce")
                if mom_col is not None
                else float("nan"),
                "yoy_pct": pd.to_numeric(raw.iloc[i, yoy_col], errors="coerce")
                if yoy_col is not None
                else float("nan"),
                "highest_state": hi_state,
                "highest_price": hi_price,
                "lowest_state": lo_state,
                "lowest_price": lo_price,
            }
        )
    if not records:
        raise _MissingPrices(month)
    return pd.DataFrame(records)


def _parse_zone(raw: pd.DataFrame, month: pd.Timestamp) -> pd.DataFrame:
    h = _header_row(raw)
    if h is None:
        raise NaijaDataError("Food Price Watch zone table layout not recognised")
    head = [nbs._text(v) for v in raw.iloc[h]]
    item_col = next(j for j, v in enumerate(head) if _ITEM_HEADER_RE.match(v))
    zone_cols = [(ZONE_NAMES[v.lower()], j) for j, v in enumerate(head) if v.lower() in ZONE_NAMES]
    records = []
    for i in range(h + 1, len(raw)):
        item = _clean_item(raw.iloc[i, item_col])
        if not item:
            continue
        for zone, j in zone_cols:
            price = pd.to_numeric(raw.iloc[i, j], errors="coerce")
            if not pd.isna(price):
                records.append({"date": month, "item": item, "zone": zone, "price": price})
    return pd.DataFrame(records, columns=["date", "item", "zone", "price"])


def _parse_excel(excel: bytes, name: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    engine = "calamine" if name.lower().endswith(".xls") else "openpyxl"
    try:
        book = pd.ExcelFile(io.BytesIO(excel), engine=engine)
    except Exception as exc:
        raise NaijaDataError(f"Could not open {name}: {exc}") from exc
    national = zone_raw = None
    for sheet in book.sheet_names:
        raw = pd.read_excel(book, sheet_name=sheet, header=None, dtype=object)
        h = _header_row(raw)
        if h is None:
            continue
        head = " ".join(nbs._text(v).lower() for v in raw.iloc[h])
        if "average of" in head and national is None:
            national = _parse_national(raw)
        elif "north central" in head and zone_raw is None:
            zone_raw = raw
    if national is None:
        raise NaijaDataError(f"No national Food Price Watch table found in {name}")
    month = national["date"].iloc[0]
    zone = (
        _parse_zone(zone_raw, month)
        if zone_raw is not None
        else pd.DataFrame(columns=["date", "item", "zone", "price"])
    )
    return national, zone


# --------------------------------------------------------------------------- public API


def _live_food(level: str, start, end, keys: list[str]) -> pd.DataFrame:
    """Download and parse the Food Price Watch releases covering the requested months."""
    releases = food_releases()

    lo, hi = bounds(start, end)
    lo = pd.Timestamp.min if lo is None else lo
    hi = pd.Timestamp.max if hi is None else hi

    def wanted(months):
        # releases whose month can't be read from the title are opened to check
        return not months or any(lo <= m <= hi for m in months)

    if start is None and end is None:
        targets = [releases.iloc[0]]
    else:
        sel = releases[releases["months"].apply(wanted)]
        targets = [r for _, r in sel.iterrows()]

    # A ZIP may cover several months. Skip only the workbook with missing prices.
    parts = []
    missing = {}
    for release in targets:
        content = nbs._download(release["url"])
        for excel, name in _excels(content, release["filename"]):
            try:
                national, zone = _parse_excel(excel, name)
            except _MissingPrices as exc:
                if lo <= exc.month <= hi:
                    missing[exc.month] = exc
                continue
            part = national if level == "national" else zone
            parts.append(part.assign(_rid=release["resource_id"]))

    cause = next(
        iter(missing.values()),
        NaijaDataError("No NBS Food Price Watch releases in that date range"),
    )
    if not parts:
        raise cause
    df = pd.concat(parts, ignore_index=True)
    if not df.empty or missing:
        df = nbs._filter_months(df, None, start, end, cause)
    for month in sorted(missing.keys() - set(df["date"])):
        warnings.warn(str(missing[month]), stacklevel=4)
    # if a month appears in more than one release, keep the newest release's figures
    df = df.sort_values("_rid", ascending=False).drop_duplicates(keys)
    titles = releases.set_index("resource_id")["title"]
    used_release(*titles[df["_rid"].unique()])
    return df.drop(columns="_rid")


@with_source("food_prices")
def food_prices(item=None, start=None, end=None, level: str = "national") -> pd.DataFrame:
    """Average food prices from the NBS Selected Food Price Watch.

    Parameters
    ----------
    item : str or list of str, optional
        Case-insensitive text to match in item names, e.g. ``"rice"`` matches every rice item.
        See :func:`food_items`. Default: all items.
    start, end : str, optional
        Month range, e.g. ``"2025-06"``. Default: the latest month only. Each release is a
        separate NBS file (about 5 MB), so long ranges take a while on the first call.
    level : {"national", "zone"}
        ``"national"``: average price, month-on-month and year-on-year change, and the highest-
        and lowest-priced state for each item. ``"zone"``: average price in each of the six
        geopolitical zones.

    Returns
    -------
    pandas.DataFrame
        National: ``date, item, price, mom_pct, yoy_pct, highest_state, highest_price,
        lowest_state, lowest_price``. Zone: ``date, item, zone, price``. Prices are in naira
        for the quantity NBS states for each item.
    """
    if level not in LEVELS:
        raise ValueError(f"level must be one of {LEVELS}")
    keys = ["date", "item"] + (["zone"] if level == "zone" else [])
    try:
        df = _live_food(level, start, end, keys)
    except NaijaDataError as exc:  # NBS down or unreadable: use the nightly backup
        backup = _mirror.load("food_national" if level == "national" else "food_zone", exc)
        df = nbs._filter_months(backup, None, start, end, exc)

    if item is not None:
        terms = [item] if isinstance(item, str) else list(item)
        mask = pd.Series(False, index=df.index)
        for t in terms:
            mask |= df["item"].str.contains(str(t), case=False, regex=False)
        df = df[mask]
    return df.sort_values(keys).reset_index(drop=True)


@with_source("food_prices")
def food_items() -> pd.DataFrame:
    """Food items in the latest NBS Food Price Watch, with their latest national price."""
    df = food_prices()
    return df[["item", "price", "date"]].sort_values("item").reset_index(drop=True)
