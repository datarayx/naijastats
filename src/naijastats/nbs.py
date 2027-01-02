"""National Bureau of Statistics (NBS): Consumer Price Index and inflation.

Source: the NBS Microdata Catalog, "Consumer Price Index and Inflation" (NGA-NBS-CPI),
https://microdata.nigerianstat.gov.ng/index.php/catalog/154/related-materials

Each monthly release is published as a ZIP (PDF report + Excel tables) or, for some early
2025 months, as a standalone Excel file. naijastats reads the Excel tables directly:

* Table 1  - national composite CPI (base 2024 = 100): headline, food, core and
  "all items less farm produce", with month-on-month and year-on-year changes. The latest
  release carries the full monthly history from January 2023, so one download is enough.
* Table 5  - CPI by state (36 states + FCT): food and all-items index, annual and monthly
  change, for the release month only. State history therefore needs one release per month.
"""

from __future__ import annotations

import calendar
import io
import re
import zipfile

import pandas as pd

from naijastats import _mirror
from naijastats._dates import between
from naijastats._http import NaijaDataError, get_bytes, get_text
from naijastats._provenance import remembered, used_release, with_source

CATALOG_URL = "https://microdata.nigerianstat.gov.ng/index.php/catalog/154/related-materials"

# NBS rebased the CPI to 2024 = 100 from the January 2025 release. Earlier releases use the
# old 2009 base and are excluded so the two bases are never mixed.
REBASE_START = pd.Timestamp("2025-01-01")

MEASURES = ("headline", "food", "core", "all_less_farm")
STATE_MEASURES = ("headline", "food")

_MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}
_MONTH3 = {m[:3]: i for m, i in _MONTHS.items()}
_TITLE_RE = re.compile(
    r"\b(" + "|".join(calendar.month_name[1:]) + r")\s+(\d{4})\s+CPI\s+(Report|Tables)\b",
    re.IGNORECASE,
)
_BLOCK_RE = re.compile(
    r'class="resource-info"[^>]*\bid="(?P<id>\d+)"[^>]*>(?P<title>.*?)</span>.*?'
    r'<a[^>]*href="(?P<href>[^"]+/download/\d+)"[^>]*data-filename="(?P<fname>[^"]*)"'
    r'[^>]*data-extension="(?P<ext>[^"]*)"',
    re.DOTALL | re.IGNORECASE,
)
_EXCEL_EXT = ("xlsx", "xls")


# --------------------------------------------------------------------------- releases


def _check_catalog(html: str) -> None:
    """Refuse a page that is not an NBS catalogue listing, such as a maintenance notice."""
    if not _BLOCK_RE.search(html):
        raise NaijaDataError("The NBS catalogue page did not list any files")


def _parse_releases(html: str) -> pd.DataFrame:
    rows = []
    for m in _BLOCK_RE.finditer(html):
        title = re.sub(r"<[^>]+>", " ", m.group("title"))
        title = re.sub(r"\s+", " ", title).strip()
        t = _TITLE_RE.search(title)
        if not t:
            continue
        month = pd.Timestamp(year=int(t.group(2)), month=_MONTHS[t.group(1).lower()], day=1)
        rows.append(
            {
                "month": month,
                "title": title,
                "kind": t.group(3).lower(),
                "extension": m.group("ext").lower(),
                "filename": m.group("fname"),
                "url": m.group("href"),
                "resource_id": int(m.group("id")),
            }
        )
    cols = ["month", "title", "kind", "extension", "filename", "url", "resource_id"]
    df = pd.DataFrame(rows, columns=cols)
    if df.empty:
        raise NaijaDataError(
            f"No CPI releases found on {CATALOG_URL}. The NBS page layout may have changed; "
            "please open an issue at https://github.com/datarayx/naijastats/issues"
        )
    return df.sort_values(["month", "resource_id"], ascending=[False, False]).reset_index(drop=True)


@with_source("inflation", title="NBS consumer price index releases")
def cpi_releases(with_tables_only: bool = True) -> pd.DataFrame:
    """List NBS monthly CPI releases available on the NBS Microdata Catalog.

    Parameters
    ----------
    with_tables_only : bool, default True
        Keep only releases on the 2024 = 100 base (from January 2025) that contain Excel
        tables (ZIP or XLSX/XLS), one row per month. Set to False to list every CPI document,
        including PDF-only reports and older releases on the 2009 base.

    Returns
    -------
    pandas.DataFrame
        ``month, title, kind, extension, filename, url, resource_id``, newest first.
    """
    df = _parse_releases(get_text(CATALOG_URL, check=_check_catalog))
    if not with_tables_only:
        return df
    usable = df[df["extension"].isin(("zip", *_EXCEL_EXT)) & (df["month"] >= REBASE_START)].copy()
    # Prefer the ZIP "Report" (it bundles the tables); fall back to a standalone "Tables" file.
    usable["rank"] = (usable["extension"] != "zip").astype(int)
    usable = usable.sort_values(["month", "rank"], ascending=[False, True])
    return usable.drop_duplicates("month").drop(columns="rank").reset_index(drop=True)


# --------------------------------------------------------------------------- download + read


@remembered(maxsize=32)
def _download(url: str) -> bytes:
    return get_bytes(url)


def _excel_from_release(content: bytes, filename: str) -> tuple[bytes, str]:
    """Return (excel_bytes, excel_filename) from a release file (ZIP or Excel)."""
    # Check the name first: an .xlsx file is itself a ZIP container internally.
    if filename.lower().endswith((".xlsx", ".xls")):
        return content, filename
    if zipfile.is_zipfile(io.BytesIO(content)):
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            names = [
                n
                for n in z.namelist()
                if n.lower().endswith((".xlsx", ".xls")) and "__macosx" not in n.lower()
            ]
            if not names:
                raise NaijaDataError(f"No Excel tables found inside {filename}")
            return z.read(names[0]), names[0]
    raise NaijaDataError(f"{filename} is not a ZIP or Excel file")


def _read_sheet(excel: bytes, excel_name: str, pattern: str) -> pd.DataFrame:
    # Legacy .xls: calamine (pandas has deprecated xlrd). Modern .xlsx: openpyxl.
    engine = "calamine" if excel_name.lower().endswith(".xls") else "openpyxl"
    try:
        book = pd.ExcelFile(io.BytesIO(excel), engine=engine)
    except Exception as exc:
        raise NaijaDataError(f"Could not open {excel_name}: {exc}") from exc
    regex = re.compile(pattern, re.IGNORECASE)
    sheet = next((s for s in book.sheet_names if regex.fullmatch(s.strip())), None)
    if sheet is None:
        raise NaijaDataError(
            f"Sheet matching {pattern!r} not found in {excel_name} (sheets: {book.sheet_names})"
        )
    return pd.read_excel(book, sheet_name=sheet, header=None, dtype=object)


# --------------------------------------------------------------------------- parsers


def _text(x) -> str:
    return "" if x is None or (isinstance(x, float) and pd.isna(x)) else str(x).strip()


def _measure_for(label: str) -> str | None:
    s = label.lower()
    if "core" in s or "farm produce and energy" in s:
        return "core"
    if "less farm produce" in s:
        return "all_less_farm"
    if s.startswith("food"):
        return "food"
    if s.startswith("all items"):
        return "headline"
    return None


def _field_for(label: str) -> str | None:
    s = label.lower()
    if s.startswith("monthly"):
        return "cpi"
    if s.startswith(("12-month average change", "12 month average change")):
        return "avg12m_pct"
    if s.startswith(("12-month average", "12 month average")):
        return "cpi_12m_avg"
    if s.startswith("month-on"):
        return "mom_pct"
    if s.startswith("year-on"):
        return "yoy_pct"
    return None


def _month_number(cell) -> int | None:
    s = _text(cell).lower().rstrip(".")
    return _MONTH3.get(s[:3]) if len(s) >= 3 else None


def _parse_table1(raw: pd.DataFrame) -> pd.DataFrame:
    """National composite CPI (Table 1) -> long tidy frame."""
    header_row = next(
        (
            i
            for i in range(min(len(raw), 15))
            if any("all items index" in _text(v).lower() for v in raw.iloc[i])
        ),
        None,
    )
    if header_row is None or header_row + 1 >= len(raw):
        raise NaijaDataError(
            "Could not find the header of NBS Table 1 (expected 'All Items Index')"
        )
    head, sub = raw.iloc[header_row], raw.iloc[header_row + 1]

    starts = [(j, _measure_for(_text(v))) for j, v in enumerate(head) if _text(v)]
    starts = [(j, m) for j, m in starts if m]
    columns: dict[tuple[str, str], int] = {}
    for k, (j, measure) in enumerate(starts):
        stop = starts[k + 1][0] if k + 1 < len(starts) else len(head)
        for c in range(j, stop):
            field = _field_for(_text(sub.iloc[c]))
            if field and (measure, field) not in columns:
                columns[(measure, field)] = c
    if not any(f == "yoy_pct" for _, f in columns):
        raise NaijaDataError("NBS Table 1 layout not recognised (no year-on-year columns)")

    records, year, started, blanks = [], None, False, 0
    for i in range(header_row + 2, len(raw)):
        row = raw.iloc[i]
        y, mth = _text(row.iloc[0]), row.iloc[1]
        if re.fullmatch(r"\d{4}(\.0)?", y):
            year = int(float(y))
        month = _month_number(mth)
        if month is None or year is None:
            if started and not y and not _text(mth):
                blanks += 1
                if blanks >= 3:
                    break  # end of the data block (single spacer rows are tolerated)
            continue
        started, blanks = True, 0
        date = pd.Timestamp(year=year, month=month, day=1)
        for measure in MEASURES:
            rec = {"date": date, "measure": measure}
            for field in ("cpi", "cpi_12m_avg", "mom_pct", "yoy_pct", "avg12m_pct"):
                c = columns.get((measure, field))
                rec[field] = (
                    pd.to_numeric(row.iloc[c], errors="coerce") if c is not None else float("nan")
                )
            if not pd.isna(rec["cpi"]):
                records.append(rec)
    df = pd.DataFrame(records)
    if df.empty:
        raise NaijaDataError("No data rows found in NBS Table 1")
    return df.sort_values(["measure", "date"]).reset_index(drop=True)


def _to_month(cell) -> pd.Timestamp | None:
    if isinstance(cell, pd.Timestamp) or hasattr(cell, "year"):
        ts = pd.Timestamp(cell)
        return pd.Timestamp(year=ts.year, month=ts.month, day=1)
    s = _text(cell)
    if re.fullmatch(r"\d{5}(\.0+)?", s):  # Excel serial date
        ts = pd.Timestamp("1899-12-30") + pd.Timedelta(days=int(float(s)))
        return pd.Timestamp(year=ts.year, month=ts.month, day=1)
    return None


_STATE_NAMES = {
    "abuja": "Federal Capital Territory",
    "fct": "Federal Capital Territory",
    "fct abuja": "Federal Capital Territory",
}


def _parse_table5(raw: pd.DataFrame) -> pd.DataFrame:
    """State CPI (Table 5) -> long tidy frame for the release month."""
    hdr = next(
        (
            i
            for i in range(min(len(raw), 15))
            if any(_text(v).lower() == "state" for v in raw.iloc[i])
        ),
        None,
    )
    if hdr is None or hdr == 0:
        raise NaijaDataError("Could not find the 'State' header in NBS Table 5")
    dates_row, labels = raw.iloc[hdr - 1], raw.iloc[hdr]
    state_col = next(j for j, v in enumerate(labels) if _text(v).lower() == "state")

    annual_col = next((j for j, v in enumerate(dates_row) if "annual" in _text(v).lower()), None)
    monthly_col = next((j for j, v in enumerate(dates_row) if "monthly" in _text(v).lower()), None)
    date_cols = [(j, _to_month(v)) for j, v in enumerate(dates_row) if _to_month(v) is not None]
    if not date_cols or annual_col is None or monthly_col is None:
        raise NaijaDataError("NBS Table 5 layout not recognised (dates or change columns missing)")
    cur_col, cur_month = max(date_cols, key=lambda t: t[1])

    def pair(start: int) -> dict[str, int]:
        """Map 'food'/'headline' to columns within a two-column group starting at `start`."""
        out = {}
        for c in (start, start + 1):
            lab = _text(labels.iloc[c]).lower()
            out[
                "food"
                if lab.startswith("food")
                else "headline"
                if lab.startswith("all items")
                else lab
            ] = c
        return out

    idx_cols, yoy_cols, mom_cols = pair(cur_col), pair(annual_col), pair(monthly_col)
    records = []
    for i in range(hdr + 1, len(raw)):
        name = _text(raw.iloc[i, state_col])
        if not name:
            if records:
                break
            continue
        if name.lower().startswith("note"):
            break
        state = _STATE_NAMES.get(name.lower(), name)
        for measure in STATE_MEASURES:
            records.append(
                {
                    "date": cur_month,
                    "state": state,
                    "measure": measure,
                    "cpi": pd.to_numeric(raw.iloc[i, idx_cols[measure]], errors="coerce"),
                    "yoy_pct": pd.to_numeric(raw.iloc[i, yoy_cols[measure]], errors="coerce"),
                    "mom_pct": pd.to_numeric(raw.iloc[i, mom_cols[measure]], errors="coerce"),
                }
            )
    if not records:
        raise NaijaDataError("No state rows found in NBS Table 5")
    return pd.DataFrame(records)


# --------------------------------------------------------------------------- public API


def _release_for(month, releases: pd.DataFrame) -> pd.Series:
    if month is None:
        return releases.iloc[0]
    target = pd.Timestamp(month).to_period("M").to_timestamp()
    hit = releases[releases["month"] == target]
    if hit.empty:
        have = ", ".join(releases["month"].dt.strftime("%Y-%m").head(6))
        raise NaijaDataError(
            f"No NBS CPI release with tables for {target:%B %Y}. Latest: {have} ..."
        )
    return hit.iloc[0]


def _load(release: pd.Series, sheet_pattern: str) -> pd.DataFrame:
    used_release(release["title"])
    excel, name = _excel_from_release(_download(release["url"]), release["filename"])
    return _read_sheet(excel, name, sheet_pattern)


def _check_measure(measure, allowed):
    if measure is None:
        return list(allowed)
    wanted = [measure] if isinstance(measure, str) else list(measure)
    bad = [m for m in wanted if m not in allowed]
    if bad:
        raise ValueError(f"Unknown measure(s) {bad}. Choose from: {', '.join(allowed)}")
    return wanted


def _filter_months(df: pd.DataFrame, month, start, end, cause: Exception) -> pd.DataFrame:
    """Select months from a backed-up table the way the live function would."""
    if start is None and end is None:
        target = (
            pd.Timestamp(month).to_period("M").to_timestamp()
            if month is not None
            else df["date"].max()
        )
        out = df[df["date"] == target]
    else:
        out = between(df, start, end)
    if out.empty:  # the backup doesn't have what was asked for
        raise cause
    return out


@with_source("inflation")
def inflation(measure=None, start=None, end=None) -> pd.DataFrame:
    """National CPI and inflation from the latest NBS release (base 2024 = 100).

    Parameters
    ----------
    measure : str or list of str, optional
        ``"headline"`` (all items), ``"food"``, ``"core"`` (all items less farm produce
        and energy) or ``"all_less_farm"``. Default: all four.
    start, end : str, optional
        Inclusive month bounds, e.g. ``"2025-01"``.

    Returns
    -------
    pandas.DataFrame
        ``date, measure, cpi, cpi_12m_avg, mom_pct, yoy_pct, avg12m_pct``; one row per
        month per measure, from January 2023 (NBS back-cast on the 2024 base).
    """
    wanted = _check_measure(measure, MEASURES)
    try:
        df = _parse_table1(_load(_release_for(None, cpi_releases()), r"Table ?1"))
    except NaijaDataError as exc:  # NBS down or unreadable: use the nightly backup
        df = _mirror.load("inflation", exc)
    df = df[df["measure"].isin(wanted)]
    df = between(df, start, end)
    return df.reset_index(drop=True)


@with_source("state_inflation")
def state_inflation(month=None, start=None, end=None, measure=None) -> pd.DataFrame:
    """CPI and inflation by state (36 states + FCT) from NBS Table 5.

    Parameters
    ----------
    month : str, optional
        One release month, e.g. ``"2026-10"``. Default: the latest release.
    start, end : str, optional
        A range of months instead of a single ``month``. Each month is a separate NBS file
        (about 2-3 MB), so long ranges take a while on the first call.
    measure : {"headline", "food"} or list, optional
        Default: both.

    Returns
    -------
    pandas.DataFrame
        ``date, state, measure, cpi, yoy_pct, mom_pct``. FCT is named
        "Federal Capital Territory" so it joins cleanly with ``ns.states()``.

    Note
    ----
    NBS warns that state indices should not be used for inter-state *price level*
    comparisons, because market baskets differ from state to state. Inflation rates
    (``yoy_pct``, ``mom_pct``) can be compared.
    """
    wanted = _check_measure(measure, STATE_MEASURES)
    if month is not None and (start is not None or end is not None):
        raise ValueError("Use either month= or start=/end=, not both")
    try:
        releases = cpi_releases()
        if start is None and end is None:
            targets = [_release_for(month, releases)]
        else:
            sel = between(releases, start, end, column="month")
            if sel.empty:
                raise ValueError("No NBS CPI releases with tables in that date range")
            targets = [r for _, r in sel.sort_values("month").iterrows()]
        frames = [_parse_table5(_load(r, r"Table[ -]?5")) for r in targets]
        df = pd.concat(frames, ignore_index=True)
    except NaijaDataError as exc:  # NBS down or unreadable: use the nightly backup
        df = _filter_months(_mirror.load("state_inflation", exc), month, start, end, exc)
    except ValueError as exc:
        raise NaijaDataError(str(exc)) from exc
    df = df[df["measure"].isin(wanted)]
    return df.sort_values(["date", "state", "measure"]).reset_index(drop=True)
