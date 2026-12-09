"""Build small NBS-shaped CPI workbooks for offline tests.

Layouts mirror the real NBS files (captured 2026-12-09 from the October 2026, January 2026,
March 2026 and July 2025 releases); numbers for Sep/Oct 2026 are the real published values.
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import openpyxl
import pandas as pd

DATA = Path(__file__).parent / "data"
RELEASES_HTML = (DATA / "nbs_related_materials.html").read_text(encoding="utf-8")

# Table 1 sub-columns per measure block (same order as NBS)
SUB = [
    "Monthly",
    "12-Month Average",
    "Month-on change (%)",
    "Year-on change (%)",
    "12-Month average change (%)",
]
BLOCKS = [
    "All Items Index",
    "All Items less Farm Produce",
    "Food ",
    "All Items less Farm Produce and Energy\n(CORE)",
]

# (year cell, month label, [headline 5], [less farm 5], [food 5], [core 5])
TABLE1_ROWS = [
    (
        2023,
        "Jan",
        [66.7716, 66.7716, None, None, None],
        [72.0384, 72.0384, None, None, None],
        [62.8554, 62.8554, None, None, None],
        [71.6295, 71.6295, None, None, None],
    ),
    (
        None,
        "Feb",
        [67.9125, 67.3420, 1.7087, None, None],
        [72.8052, 72.4218, 1.0645, None, None],
        [64.0518, 63.4536, 1.9033, None, None],
        [72.2871, 71.9583, 0.9180, None, None],
    ),
    (
        2026,
        "September",
        [146.38, 136.93, 0.0561, 14.63, 15.80],
        [144.11, 136.63, 1.44, 12.78, 15.91],
        [152.28, 136.72, -1.55, 19.59, 15.72],
        [145.18, 137.49, 1.11, 12.95, 16.54],
    ),
    (
        None,
        "October",
        [147.02, 138.44, 0.43, 14.06, 15.40],
        [143.60, 137.81, -0.35, 10.91, 15.11],
        [151.13, 138.74, -0.75, 19.13, 15.98],
        [144.41, 138.66, -0.53, 10.78, 15.67],
    ),
]

# Table 5: (state, [last-year food, all], [prev food, all], [current food, all], [annual f, a], [monthly f, a])
TABLE5_ROWS = [
    (
        "Abia",
        [127.2761, 130.4836],
        [154.1306, 149.0456],
        [158.1078, 158.0033],
        [24.2243, 21.0905],
        [2.5805, 6.0100],
    ),
    (
        "Abuja",
        [127.8720, 128.0104],
        [142.4822, 143.5311],
        [147.9425, 149.0280],
        [15.6958, 16.4187],
        [3.8323, 3.8298],
    ),
    (
        "Lagos",
        [127.4202, 130.1684],
        [178.0303, 153.0795],
        [167.4676, 150.3979],
        [31.4294, 15.5411],
        [-5.9331, -1.7518],
    ),
]
TABLE5_DATES = [45931, 46266, 46296]  # Excel serials: 2025-10-01, 2026-09-01, 2026-10-01


def _table1_rows(extra_top_row: bool) -> list[list]:
    rows: list[list] = []
    if extra_top_row:  # January 2026 file has the title one row lower
        rows.append([None])
    rows.append(["Table 1 Composite Consumer Price Index (Base: 2024 = 100)"])
    head = ["", ""]
    sub = ["", ""]
    for b in BLOCKS:
        head += [b, "", "", "", ""]
        sub += SUB
    rows += [
        head,
        sub,
        [None, "Weights", 100, None, None, None, None, 73.41, None, None, None, None, 27.98],
    ]
    for year, month, *blocks in TABLE1_ROWS:
        r = [year, month]
        for vals in blocks:
            r += vals
        rows.append(r)
    rows += [[None], [None]]
    return rows


def _table5_rows(dates_as_datetime: bool) -> list[list]:
    import datetime as dt

    def d(serial):
        base = pd.Timestamp("1899-12-30").to_pydatetime()  # Excel's day zero
        return base + dt.timedelta(days=serial) if dates_as_datetime else serial

    rows = [
        ["Table 5 Combined Urban And Rural State Consumer Price Index"],
        [None, "                  (Base Period:  2024 = 100)"],
        [
            None,
            "",
            d(TABLE5_DATES[0]),
            "",
            d(TABLE5_DATES[1]),
            "",
            d(TABLE5_DATES[2]),
            "",
            "Annual Change",
            "",
            "Monthly Change",
            "",
        ],
        [
            None,
            "State",
            "Food ",
            "All Items",
            "Food ",
            "All Items",
            "Food ",
            "All Items",
            "Food",
            "All Items",
            "Food",
            "All Items",
        ],
    ]
    for name, *groups in TABLE5_ROWS:
        r = [None, name]
        for g in groups:
            r += g
        rows.append(r)
    note = (
        "      Note:   Indices may not be used for inter-state price comparison because "
        "market baskets differ state to state"
    )
    rows.append([None, note])
    return rows


def make_xlsx(extra_top_row: bool = False, dates_as_datetime: bool = False) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Table1"
    for r in _table1_rows(extra_top_row):
        ws.append(r)
    wb.create_sheet("Table1 (2)").append(
        ["Table 1 Composite Consumer Price Index (Base September 1985 = 100)"]
    )
    ws5 = wb.create_sheet("Table-5")
    for r in _table5_rows(dates_as_datetime):
        ws5.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def make_xls() -> bytes:
    """Legacy .xls (as in the March 2026 release)."""
    import xlwt

    book = xlwt.Workbook()
    for name, rows in (("Table1", _table1_rows(False)), ("Table-5", _table5_rows(False))):
        sh = book.add_sheet(name)
        for i, r in enumerate(rows):
            for j, v in enumerate(r):
                if v is not None and v != "":
                    sh.write(i, j, v)
    buf = io.BytesIO()
    book.save(buf)
    return buf.getvalue()


def make_zip(excel: bytes, excel_name: str, folder: str = "") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        if folder:
            z.writestr(folder + "/", b"")
        z.writestr(folder + ("/" if folder else "") + "CPI_REPORT.pdf", b"%PDF-1.4 placeholder")
        z.writestr(folder + ("/" if folder else "") + excel_name, excel)
        z.writestr("__MACOSX/._" + excel_name, b"junk")
    return buf.getvalue()
