"""Federation Account (FAAC) allocations to Nigeria's states and local governments.

Source: National Bureau of Statistics, "Federation Account Allocation Committee (FAAC)
Disbursement", catalog 156 (https://microdata.nigerianstat.gov.ng/index.php/catalog/156),
which republishes the monthly disbursement workbooks of the Office of the Accountant-General
of the Federation (OAGF). One Excel workbook per month, from the allocation shared in August
2024. Each has a table of the 36 states (and, in some months, the FCT) and a table of the 774
local government councils.

The columns change from month to month: one-off items such as augmentations, exchange gain,
the Electronic Money Transfer Levy (EMTL) or solid-mineral revenue appear only in the months
they were shared. naijastats therefore returns a long table, one row per state (or council),
month and item, with the column label exactly as OAGF printed it in ``label`` and a stable
short name in ``item``. Values are naira, as published.
"""

from __future__ import annotations

import io
import re

import pandas as pd

from naijastats import _mirror, nbs
from naijastats._dates import bounds
from naijastats._http import NaijaDataError, get_text
from naijastats._provenance import used_release, with_source
from naijastats.states import states as _states
from naijastats.tools import state_name

CATALOG_URL = "https://microdata.nigerianstat.gov.ng/index.php/catalog/156/related-materials"
LEVELS = ("state", "lgc")

# OAGF column label (regex, case-insensitive) -> stable item name. First match wins.
ITEM_PATTERNS: list[tuple[str, str]] = [
    (r"total\s+gross\s+(amount|allocation)", "total_gross"),
    (r"total\s+net\s+(amount|allocation)|^total\s+allocation$", "total_net"),
    (r"^gross\s+total", "statutory_gross"),
    (r"net\s+statutory", "statutory_net"),
    (r"13\s*%\s*derivation\s+(on|of)\s+exchange", "exchange_gain_derivation"),
    (r"total\s+exchange\s+gain", "exchange_gain_total"),
    (r"exchange\s+gain", "exchange_gain"),
    (r"13\s*%\s*derivation\s+of\s+(soild|solid)", "solid_minerals_derivation"),
    (r"total\s+share\s+of\s+allocation\s+to\s+state", "solid_minerals_total"),
    (r"solid\s+mineral", "solid_minerals"),
    (r"13\s*%\s*share\s+of\s+derivation", "derivation"),
    (r"^statutory\s+allocation", "statutory"),
    (r"external\s+debt", "deduction_external_debt"),
    (r"contractual\s+obligation|ispo", "deduction_ispo"),
    (r"other\s+deductions?", "deduction_other"),
    (r"^deductions?$", "deduction"),
    (r"gross\s+vat", "vat_gross"),
    (r"vat\s+deduction", "vat_deduction"),
    (r"net\s+vat", "vat_net"),
    (r"value\s+added\s+tax|^vat$", "vat"),
    (r"total\s+share\s+of\s+ecology", "ecology_gross"),
    (r"transfer.*ecology", "ecology_transfer"),
    (r"net\s+share\s+of\s+ecology", "ecology_net"),
    (r"electronic\s+money|emtl", "emtl"),
    (r"augmentation|distribution\s+of\s+.*non[-\s]?oil", "augmentation"),
]
_SKIP = re.compile(
    r"^(s/?n|beneficiar|states?$|no\.?\s+of\s+lgcs|local\s+government)", re.IGNORECASE
)
_FORMULA = re.compile(r"^[\d\s=+\-()]*$|^\s*\d+[a-z]?\s*=")
_TITLE_RE = re.compile(
    r"month\s+of\s+(?P<m>[A-Za-z]+),?\s*(?P<y>\d{4})\s+shared\s+in\s+(?P<sm>[A-Za-z]+)\s*,?\s*(?P<sy>\d{4})",
    re.IGNORECASE,
)
COLUMNS = {
    "state": ["date", "shared", "state", "item", "label", "value"],
    "lgc": ["date", "shared", "state", "lgc", "item", "label", "value"],
}

# --------------------------------------------------------------------------- helpers


def _t(x) -> str:
    return (
        ""
        if x is None or (isinstance(x, float) and pd.isna(x))
        else re.sub(r"\s+", " ", str(x)).strip()
    )


def _item(label: str) -> str:
    for pattern, name in ITEM_PATTERNS:
        if re.search(pattern, label, re.IGNORECASE):
            return name
    return re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")[:60] or "unnamed"


def _items(labels: dict[int, str]) -> dict[int, str]:
    """Item name for each column; a repeated name gets a suffix so no column is lost."""
    out, seen = {}, {}
    for c, label in labels.items():
        name = _item(label)
        seen[name] = seen.get(name, 0) + 1
        out[c] = name if seen[name] == 1 else f"{name}_{seen[name]}"
    return out


def _state_lookup() -> dict[str, str]:
    names = {re.sub(r"[^A-Z]", "", s.upper()): s for s in _states()["state"]}
    names.update(
        {
            "NASSARAWA": "Nasarawa",
            "FCTABUJA": "Federal Capital Territory",
            "FCT": "Federal Capital Territory",
            "ABUJA": "Federal Capital Territory",
        }
    )
    return names


def _state_name(label: str, lookup: dict[str, str]) -> str:
    """Official state name, or the label as printed (title case) if it is not a state."""
    key = re.sub(r"[^A-Z]", "", re.sub(r"\bSTATE$", "", label.upper().strip()))
    return lookup.get(key, label.title())


def _month(name: str, year: str) -> pd.Timestamp:
    return pd.Timestamp(year=int(year), month=nbs._MONTH3[name[:3].lower()], day=1)


def _months(raw: pd.DataFrame) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Revenue month and the month it was shared in, from the sheet title."""
    for v in raw.iloc[:10].to_numpy().ravel():
        m = _TITLE_RE.search(_t(v))
        if m:
            return _month(m["m"], m["y"]), _month(m["sm"], m["sy"])
    raise NaijaDataError(
        "FAAC table title not recognised (no 'for the month of ... shared in ...')"
    )


def _sheet(book: pd.ExcelFile, kind: str) -> str:
    want = r"state" if kind == "state" else r"\blgcs?\b|\blg\b"
    for s in book.sheet_names:
        if re.search(want, s, re.IGNORECASE) and re.search(r"detail", s, re.IGNORECASE):
            return s
    raise NaijaDataError(f"No {kind} sheet found in FAAC workbook (sheets: {book.sheet_names})")


def _number(v) -> float:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    s = _t(v).replace(",", "")
    if s in ("", "-", "–"):
        return float("nan")
    try:
        return float(s)
    except ValueError:
        return float("nan")


# --------------------------------------------------------------------------- parsers


def _parse_states(raw: pd.DataFrame) -> pd.DataFrame:
    """Table III: one row per state, columns labelled over up to four header rows."""
    month, shared = _months(raw)
    hits = [
        (r, c)
        for r in range(len(raw))
        for c in range(raw.shape[1])
        if _t(raw.iat[r, c]).upper() == "ABIA"
    ]
    if not hits:
        raise NaijaDataError("FAAC state table not found (no ABIA row)")
    first, name_col = hits[0]
    header = raw.iloc[max(0, first - 4) : first]
    labels = {}
    for c in range(name_col + 1, raw.shape[1]):
        parts = [_t(v) for v in header.iloc[:, c]]
        parts = [p for p in parts if p and p != "₦" and not _FORMULA.match(p)]
        label = " | ".join(parts)
        if label and not _SKIP.match(parts[-1]):
            labels[c] = label
    items = _items(labels)
    if "total_net" not in items.values():
        raise NaijaDataError(
            "FAAC state table layout not recognised (no 'Total Net Amount' column)"
        )
    lookup = _state_lookup()
    records = []
    for r in range(first, len(raw)):
        name = _t(raw.iat[r, name_col])
        if not name:
            continue
        if name.lower().startswith("total"):
            break
        state = _state_name(name, lookup)
        for c, label in labels.items():
            value = _number(raw.iat[r, c])
            if pd.notna(value):
                records.append((month, shared, state, items[c], label, value))
    return pd.DataFrame(records, columns=COLUMNS["state"])


def _state_label(label: str, lookup: dict[str, str]) -> str | None:
    """State named in a council-table cell; "EDO TOTAL" names Edo, a bare "Total" names none."""
    text = re.sub(r"\btotal\b", "", label, flags=re.IGNORECASE).strip()
    if not text:
        return None
    return _state_name(text, lookup)


def _serial_column(raw: pd.DataFrame, hr: int, lgc_col: int, state_col: int) -> int:
    """The council-number column: the numeric column next to the council names, in this block."""
    names = raw.iloc[hr + 1 :, lgc_col].map(_t)
    rows = raw.iloc[hr + 1 :][names.ne("") & ~names.str.contains("total", case=False)]
    for c in range(lgc_col - 1, max(state_col - 2, -1), -1):
        if c == state_col:
            continue
        if not rows.empty and rows.iloc[:, c].map(_number).notna().mean() > 0.6:
            return c
    raise NaijaDataError("FAAC council table: no council-number column found")


def _parse_lgcs(raw: pd.DataFrame) -> pd.DataFrame:
    """Table IV: 774 councils in two side-by-side blocks; the state is named once per group."""
    month, shared = _months(raw)
    hr = next(
        (
            r
            for r in range(min(15, len(raw)))
            if any(
                re.fullmatch(r"local government councils?", _t(v), re.IGNORECASE)
                for v in raw.iloc[r]
            )
        ),
        None,
    )
    if hr is None:
        raise NaijaDataError(
            "FAAC council table layout not recognised (no 'Local Government Councils' header)"
        )
    head = [_t(v) for v in raw.iloc[hr]]
    lgc_cols = [
        c
        for c, v in enumerate(head)
        if re.fullmatch(r"local government councils?", v, re.IGNORECASE)
    ]
    lookup = _state_lookup()
    rows = []  # (group, council, {col: value}, values-labels)
    group, group_states = -1, {}
    for i, lc in enumerate(lgc_cols):
        state_col = max(c for c in range(lc) if re.fullmatch(r"states?", head[c], re.IGNORECASE))
        serial_col = _serial_column(raw, hr, lc, state_col)
        stop = lgc_cols[i + 1] - 2 if i + 1 < len(lgc_cols) else raw.shape[1]
        values = {}
        for c in range(lc + 1, stop):
            if not head[c]:
                if values:
                    break
                continue
            if re.fullmatch(r"s/?n", head[c], re.IGNORECASE):
                break
            values[c] = head[c]
        items = _items(values)
        for r in range(hr + 1, len(raw)):
            name = _t(raw.iat[r, lc])
            if not name or "total" in name.lower() or name == "₦":
                continue
            # council numbers restart at 1 for each state, which marks where a state begins
            # (the state's name is not always on its first row); a block that starts part-way
            # through a state carries on the previous group
            if _number(raw.iat[r, serial_col]) == 1 or group < 0:
                group += 1
            label = _t(raw.iat[r, state_col])
            if label and group not in group_states:
                state = _state_label(label, lookup)
                if state:
                    group_states[group] = state
            vals = {(items[c], lab): _number(raw.iat[r, c]) for c, lab in values.items()}
            rows.append((group, name.title(), vals))
    missing = sorted({g for g, _, _ in rows} - set(group_states))
    if missing:
        raise NaijaDataError(
            f"FAAC council table: could not tell the state of {len(missing)} group(s)"
        )
    records = [
        (month, shared, group_states[g], council, item, label, value)
        for g, council, vals in rows
        for (item, label), value in vals.items()
        if pd.notna(value)
    ]
    df = pd.DataFrame(records, columns=COLUMNS["lgc"])
    if df.empty:
        raise NaijaDataError("No council rows found in the FAAC council table")
    return df


# --------------------------------------------------------------------------- releases


@with_source("faac", title="FAAC disbursement files published by NBS")
def faac_releases() -> pd.DataFrame:
    """List the FAAC disbursement files NBS publishes with Excel tables.

    Returns
    -------
    pandas.DataFrame
        ``title, extension, filename, url, resource_id``, newest first. A ZIP release can hold
        several months.
    """
    html = get_text(CATALOG_URL, check=nbs._check_catalog)
    rows = []
    for m in nbs._BLOCK_RE.finditer(html):
        title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group("title"))).strip()
        ext = m.group("ext").lower()
        if "faac" not in title.lower() or ext not in ("zip", "xlsx", "xls"):
            continue
        rows.append(
            {
                "title": title,
                "extension": ext,
                "filename": m.group("fname"),
                "url": m.group("href"),
                "resource_id": int(m.group("id")),
            }
        )
    if not rows:
        raise NaijaDataError(
            f"No FAAC releases found on {CATALOG_URL}. The NBS page layout may have changed; "
            "please open an issue at https://github.com/datarayx/naijastats/issues"
        )
    return pd.DataFrame(rows).sort_values("resource_id", ascending=False).reset_index(drop=True)


def _load_release(release: pd.Series, level: str) -> pd.DataFrame:
    from naijastats.food import _excels

    content = nbs._download(release["url"])
    parts = []
    for data, name in _excels(content, release["filename"]):
        # legacy .xls: calamine (pandas has deprecated xlrd); .xlsx: openpyxl
        engine = "calamine" if name.lower().endswith(".xls") else "openpyxl"
        try:
            book = pd.ExcelFile(io.BytesIO(data), engine=engine)
        except Exception as exc:
            raise NaijaDataError(f"Could not open {name}: {exc}") from exc
        state_raw = pd.read_excel(book, sheet_name=_sheet(book, "state"), header=None, dtype=object)
        if level == "state":
            df = _parse_states(state_raw)
        else:
            raw = pd.read_excel(book, sheet_name=_sheet(book, "lgc"), header=None, dtype=object)
            # The council sheet's title is occasionally a month out (October 2024 file); the
            # state table's title matches the file name, so it dates the whole workbook.
            month, shared = _months(state_raw)
            df = _parse_lgcs(raw).assign(date=month, shared=shared)
        parts.append(df.assign(_rid=release["resource_id"]))
    return pd.concat(parts, ignore_index=True)


# --------------------------------------------------------------------------- public


@with_source("faac")
def faac(
    state=None,
    level: str = "state",
    item=None,
    start=None,
    end=None,
    wide: bool = False,
) -> pd.DataFrame:
    """Monthly Federation Account (FAAC) allocations to states or local government councils.

    Parameters
    ----------
    state : str or list of str, optional
        State name(s) as in ``ns.states()``. Default: all.
    level : {"state", "lgc"}
        ``"state"``: the state governments (Table III). ``"lgc"``: the 774 local government
        councils (Table IV).
    item : str or list of str, optional
        Item name(s), e.g. ``"total_net"``, ``"statutory_net"``, ``"vat_net"``. See Notes.
        Default: all items.
    start, end : str, optional
        Inclusive bounds on the revenue month, e.g. ``"2025-01"``. Default: the latest month
        only. Each release is a separate NBS file (2-14 MB), so long ranges take a while on the
        first call.
    wide : bool, default False
        One column per item instead of the long format.

    Returns
    -------
    pandas.DataFrame
        ``date, shared, state, [lgc,] item, label, value``. ``date`` is the month the revenue
        was earned (its first day); ``shared`` is the month FAAC shared it (the following month).
        ``label`` is the column heading exactly as published; ``value`` is in naira.

    Notes
    -----
    Main items (state level): ``statutory`` (gross statutory allocation), ``derivation`` (13%
    derivation, net), ``statutory_gross``, ``deduction_external_debt``, ``deduction_ispo``,
    ``deduction_other``, ``statutory_net``, ``vat_gross``, ``vat_deduction``, ``vat_net``,
    ``ecology_gross``, ``ecology_transfer``, ``ecology_net``, ``total_gross`` and
    ``total_net`` (what the state received). Items that appear only in some months include
    ``augmentation``, ``exchange_gain``, ``emtl`` and ``solid_minerals``. Council level:
    ``statutory_net``, ``deduction``, ``vat``, ``ecology_*``, ``total_net`` and the same
    occasional items.

    The FCT is listed with the states only in some months; in others it is shared through its
    six area councils (``level="lgc"``). A few months include a row named "Soku" (the disputed
    Soku oil field allocation); it is kept as published, so filter it out when summing states.
    """
    if level not in LEVELS:
        raise ValueError(f"level must be one of {LEVELS}")
    latest_only = start is None and end is None
    known_states = {s.lower() for s in _states()["state"]} | {"soku"}
    lo, hi = bounds(start, end)
    lo = pd.Timestamp.min if lo is None else lo
    hi = pd.Timestamp.max if hi is None else hi
    titles = {}  # release number -> title
    try:
        parts = []
        for _, rel in faac_releases().iterrows():
            titles[rel["resource_id"]] = rel["title"]
            part = _load_release(rel, level)
            parts.append(part)
            if latest_only or part["date"].max() < lo:
                break  # releases are newest first
        df = pd.concat(parts, ignore_index=True)
    except NaijaDataError as exc:  # NBS down or unreadable: use the nightly backup
        df = _mirror.load(f"faac_{level}", exc).assign(_rid=0)
        titles = {}
    keys = [c for c in COLUMNS[level] if c not in ("label", "value")]
    df = df.sort_values("_rid", ascending=False).drop_duplicates(keys)
    if latest_only:
        df = df[df["date"] == df["date"].max()]
    else:
        df = df[(df["date"] >= lo) & (df["date"] <= hi)]
    used_release(*(titles[r] for r in df["_rid"].unique() if r in titles))
    df = df.drop(columns="_rid")
    if state is not None:
        wanted = [state] if isinstance(state, str) else list(state)
        wanted = [state_name(w) for w in wanted]
        unknown = sorted(
            {w for w in wanted if w.lower() not in known_states | set(df["state"].str.lower())}
        )
        if unknown:
            raise ValueError(f"Unknown state {unknown}. ns.states() lists them all.")
        df = df[df["state"].str.lower().isin([w.lower() for w in wanted])]
    if item is not None:
        items = [item] if isinstance(item, str) else list(item)
        known = {name for _, name in ITEM_PATTERNS} | set(df["item"])
        unknown = sorted(set(items) - known)
        if unknown:
            raise ValueError(f"Unknown item {unknown}. Choose from: {', '.join(sorted(known))}")
        df = df[df["item"].isin(items)]
    df = df.sort_values(keys).reset_index(drop=True)
    df.attrs["frequency"] = "monthly"  # read by to_usd() and deflate()
    if wide:
        index = [c for c in keys if c != "item"]
        df = (
            df.pivot_table(index=index, columns="item", values="value", aggfunc="first")
            .reset_index()
            .rename_axis(columns=None)
        )
        df.attrs["frequency"] = "monthly"
        return df
    return df[COLUMNS[level]]
