"""Synthetic NBS GDP files with the layout of the real 2019-base releases (catalog 147)."""

from __future__ import annotations

import io
import zipfile

from openpyxl import Workbook

BASE = "https://microdata.nigerianstat.gov.ng/index.php/catalog/147/download/"

# label as NBS writes it -> value in N million for the first period (grows 1% a period)
LEAVES = [
    ("       1. Crop Production", 10_000_000),
    ("       2. Livestock", 3_000_000),
    ("       5. Crude Petroleum and Natural Gas", 4_000_000),
    ("       10. Cement", 1_000_000),
    ("24. CONSTRUCTION", 4_000_000),
    ("25.  TRADE", 13_000_000),
    ("          33. Telecommunications & Information Services", 5_000_000),
]
GROUPS = ["AGRICULTURE", "MINING AND QUARRYING", "MANUFACTURING", "INFORMATION AND COMMUNICATION"]
TAXES = 1_000_000


def _values(n_periods, offset, real):
    scale = 0.6 if real else 1.0
    rows = []
    for label, v in LEAVES:
        rows.append((label, [v * scale * 1.01 ** (k + offset) for k in range(n_periods)]))
    basic = [sum(r[1][k] for r in rows) for k in range(n_periods)]
    taxes = [TAXES * scale] * n_periods
    return rows, basic, taxes


def _sheet(ws, header_rows, n_periods, offset, telecom_label=None, annual_only=False):
    """header_rows: list of rows placed under the title (years row, optional quarters row)."""
    for real in (False, True):
        title = (
            "Gross Domestic Product At 2019 Constant Basic Prices (=N=Million)"
            if real
            else "Gross Domestic Product At  Current Basic Prices (=N=Million)"
        )
        if annual_only:  # the rebasing file puts the years on the title row
            ws.append([title, *header_rows[0][1:]])
        else:
            ws.append([title])
            ws.append([])
            for h in header_rows:
                ws.append(h)
        ws.append(["ACTIVITY SECTOR"])
        rows, basic, taxes = _values(n_periods, offset, real)
        for group in GROUPS:
            ws.append([group, "", ""])  # headings carry no values
        for label, vals in rows:
            if telecom_label and "Telecommunications" in label:
                label = telecom_label
            ws.append([label, *vals])
        ws.append([])
        name = "GDP at 2019 constant basic price" if real else "GDP  Current Basic Price"
        ws.append([name, *basic])
        ws.append(["Net Indirect Taxes on Products", *taxes])
        market = "GDP Constant Market  Price" if real else "GDP  Current Market  Price"
        ws.append([market, *[b + t for b, t in zip(basic, taxes)]])
        ws.append([])
    # a deflator block that must be ignored
    ws.append(["Implicit Price Deflators ", *[150.0] * n_periods])
    ws.append(["       1. Crop Production", *[999.0] * n_periods])


def _quarterly_header(years_quarters):
    """[(2024, ['Q1','Q2','Q3','Q4','Total']), (2025, [...])] -> two header rows."""
    yrow, qrow = [None], [None]
    for year, qs in years_quarters:
        for k, q in enumerate(qs):
            yrow.append(str(year) if k == 0 else None)
            qrow.append(q)
    return [yrow, qrow]


def _save(wb):
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def rebasing_tables():
    """Annual 2019-2024 (the 'GDP Rebasing 2025 Tables' file)."""
    wb = Workbook()
    ws = wb.active
    ws.title = "GDP_Current%"
    _sheet(ws, [[None, "2019", "2020", "2021", "2022", "2023", "2024"]], 6, 0, annual_only=True)
    return _save(wb)


FULL = ["Q1", "Q2", "Q3", "Q4", "Total"]


def q1_2025_tables():
    """Q1 2023 - Q1 2025 ('GDP Q1 2025 Tables'); labels telecoms as just 'Telecommunications'."""
    wb = Workbook()
    ws = wb.active
    ws.title = "GDP_Curr_K_dfl_%Distrn"
    header = _quarterly_header([(2023, FULL), (2024, FULL), (2025, ["Q1"])])
    _sheet(ws, header, 11, 100, telecom_label="          33. Telecommunications")
    return _save(wb)


def q3_2026_release():
    """Q1 2024 - Q3 2026 inside a ZIP with the PDF report."""
    wb = Workbook()
    ws = wb.active
    ws.title = "GDP_Curr_K_dfl_%Distrn"
    header = _quarterly_header([(2024, FULL), (2025, FULL), (2026, ["Q1", "Q2", "Q3"])])
    _sheet(ws, header, 13, 0)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("Q3_2026_GDP_Report.pdf", b"%PDF-1.4")
        z.writestr("Q3_2026_GDP.xlsx", _save(wb))
    return buf.getvalue()


def _block(rid, title, fname, ext):
    return (
        f'<div class="resource-left-colx row"><span class="resource-info" id="{rid}"> {title} </span>'
        f'<a href="{BASE}{rid}" data-filename="{fname}" data-extension="{ext}">Download</a></div>'
    )


RELEASES_HTML = "".join(
    [
        _block(
            1442, "Nigerian Gross Domestic Product Report Q3 2026", "Q3_2026_GDP_Report.zip", "zip"
        ),
        _block(
            1433, "Nigerian Gross Domestic Product Report Q2 2026", "Q2_2026_GDP_Report.zip", "zip"
        ),
        _block(
            1258, "Nigerian Gross Domestic Product Report Q1 2025", "Q1_2025_GDP Report.pdf", "pdf"
        ),
        _block(
            1256, "Rebasing Nigerian Gross Domestic Product Report 2025", "GDP_Rebasing.pdf", "pdf"
        ),
        _block(1259, "GDP Q1 2025 Tables", "Q1_2025_GDP_Estimates.xlsx", "xlsx"),
        _block(1257, "GDP Rebasing 2025 Tables", "2019-2024_rebased_figures.xlsx", "xlsx"),
        _block(1158, "Nigerian Gross Domestic Product Q4 2024 Tables", "Q4_GDP_2024.xlsx", "xlsx"),
        _block(
            1073, "GDP Expenditure and Income Approach (Q1, Q2 2024) Tables", "GDP_Exp.xlsx", "xlsx"
        ),
    ]
)


def files():
    return {
        BASE + "1442": q3_2026_release(),
        BASE + "1259": q1_2025_tables(),
        BASE + "1257": rebasing_tables(),
    }
