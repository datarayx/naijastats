"""Synthetic NBS Selected Food Price Watch files shaped like the real releases."""

from __future__ import annotations

import io
import zipfile

from openpyxl import Workbook

BASE = "https://microdata.nigerianstat.gov.ng/index.php/catalog/162/download/"


def _block(rid: int, title: str, fname: str, ext: str) -> str:
    return (
        '<div class="resource-left-colx row"><div class="col-md-8 col-lg-9">'
        f'<span class="resource-info" title="Click to view information" id="{rid}">'
        '<i class="far fa-plus-square icon-expand"></i>'
        f' {title} </span></div><div class="col-md-4 col-lg-3">'
        f'<a target="_blank" href="{BASE}{rid}" title="{fname}" data-filename="{fname}" '
        f'data-dctype="Table [tbl]" data-isurl="0" data-extension="{ext}" data-sid="162" '
        'class="download btn">Download</a></div></div>'
    )


RELEASES_HTML = (
    "<html><body>"
    + "".join(
        [
            _block(
                1427, "Selected Food Price Watch May 2026", "Selected_Food_Report_May 26.zip", "zip"
            ),
            _block(
                1415,
                "Selected Food Price Watch April 2026",
                "Selected_Food_Report_April_2026.zip",
                "zip",
            ),
            _block(
                1310,
                "Selected Food Price Watch August-September 2025",
                "SELECTED_FOOD_PRICES_AUG_SEPT_2025.zip",
                "zip",
            ),
            _block(
                1239,
                "Selected Food Price Watch February Tables",
                "selected_food_table_Feb_25.xlsx",
                "xlsx",
            ),
            _block(
                1240,
                "Selected Food Price Watch March Tables",
                "selected_food_table_Mar_25.xlsx",
                "xlsx",
            ),
            _block(
                1228,
                "Selected Food Price Watch January 2025",
                "Selected_Food_Report_Jan25.pdf",
                "pdf",
            ),
            _block(
                1230,
                "Selected Food Price Watch January 2025 Tables",
                "Selected_food_table_Jan25.xlsx",
                "xlsx",
            ),
        ]
    )
    + "</body></html>"
)

ZONES = ["NORTH CENTRAL", "NORTH EAST", "NORTH WEST", "SOUTH EAST", "SOUTH SOUTH", "SOUTH WEST"]


def make_food_xlsx(
    month: str,
    prev: str,
    year_ago: str,
    scale: float = 1.0,
    sheet_label: str | None = None,
    item_header: str = "Item Label",
    zone_header: str = "Item Label",
) -> bytes:
    """month/prev/year_ago like 'May-26'. Prices are scaled so each month differs."""
    wb = Workbook()
    ws = wb.active
    ws.title = f"Selected Food {sheet_label or month}"
    ws.append(
        [
            item_header,
            f"Average of {year_ago}",
            f"Average of {prev}",
            f"Average of {month}",
            "MoM",
            "YoY",
            "Highest",
            "Lowest",
            "",
        ]
    )
    ws.append(
        [
            "Agric hen eggs, ",
            "219.64",
            "254.70",
            f"{248.22 * scale:.2f}",
            "-2.54",
            "13.01",
            "Enugu (325.88)",
            "Yobe (213.13)",
        ]
    )
    ws.append(
        [
            "Beans Brown",
            "976.58",
            "2501.32",
            f"{2458.53 * scale:.2f}",
            "-1.71",
            "151.75",
            "Abia (3,230.87)",
            "Abuja (1575.36)",
        ]
    )
    ws.append(
        [
            "Smoked fish (Mackerel)",
            "",
            "4000",
            f"{4100 * scale:.2f}",
            "2.5",
            "",
            "Lagos (5200)",
            "Kano (3100)",
            None,
            None,
            "",
        ]
    )
    ws.append(["Tomatoes, fresh ", "500", "800", "", "", "", "", ""])  # no current price: dropped
    ws.append([None, None, None])
    ws.append(["", "", ""])
    z = wb.create_sheet("Zone All item")
    z.append([zone_header, *ZONES])
    z.append(["Agric hen eggs, ", "254.72", "233.09", "239.77", "268.85", "248.41", "248.22"])
    z.append(["Beans Brown", "2580.80", "2434.87", "1836.71", "2999.59", "2690.45", "2382.22"])
    z.append(["Smoked fish", "4000", "", "3900", "4300", "4200", "4100"])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def make_zip(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
        z.writestr("Selected_Food_Report.pdf", b"%PDF-1.4")
        z.writestr("__MACOSX/._x.xlsx", b"junk")
    return buf.getvalue()


def release_files() -> dict[str, bytes]:
    return {
        BASE + "1427": make_zip(
            {
                "selected food table May 26.xlsx": make_food_xlsx(
                    "May-26", "April-26", "May-25", 1.02
                )
            }
        ),
        BASE + "1415": make_zip(
            {
                "selected food table April 26.xlsx": make_food_xlsx(
                    "April-26", "March-26", "April-25", 1.0
                )
            }
        ),
        BASE + "1310": make_zip(
            {
                "selected food table August-25.xlsx": make_food_xlsx(
                    "August-25", "July-25", "August-24", 0.9
                ),
                "selected food table september-25.xlsx": make_food_xlsx(
                    "September-25", "August-25", "September-24", 0.95
                ),
            }
        ),
        # the real March 2025 file has a sheet named "Dec 2024": the month comes from the header
        BASE + "1240": make_food_xlsx("Mar-25", "Feb-25", "Mar-24", 0.8, sheet_label="Dec 2024"),
        BASE + "1239": make_food_xlsx(
            "Feb-25", "Jan-25", "feb-24", 0.75, item_header="Item Labels"
        ),
        BASE + "1230": make_food_xlsx(
            "Jan-25", "Dec-24", "Jan-24", 0.7, item_header="Items Label", zone_header="Row Labels"
        ),
    }
