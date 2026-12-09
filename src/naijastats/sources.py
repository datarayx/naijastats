"""Provenance registry: where every dataset in naijastats comes from.

Every public function in naijastats is listed here with its publisher, URL,
licence/terms and status, so users can cite the original source and check
what is (and isn't) covered. Shown in code via ``ns.sources()``.
"""

from __future__ import annotations

import pandas as pd

# function -> metadata
SOURCES: dict[str, dict[str, str]] = {
    "exchange_rates": {
        "dataset": "Official exchange rates (buying, central, selling)",
        "publisher": "Central Bank of Nigeria (CBN)",
        "url": "https://www.cbn.gov.ng/rates/ExchRateByCurrency.html",
        "endpoint": "https://www.cbn.gov.ng/api/GetAllExchangeRatesGRAPH",
        "frequency": "Daily (business days)",
        "coverage": "Recent window published by CBN (about the last 6 weeks)",
        "terms": "Public information published by CBN; cite CBN as the source",
        "retrieval": "Live on each call",
        "status": "ready",
    },
    "indicator": {
        "dataset": "World Development Indicators and other World Bank series",
        "publisher": "World Bank",
        "url": "https://data.worldbank.org/country/nigeria",
        "endpoint": "https://api.worldbank.org/v2/",
        "frequency": "Annual (most series)",
        "coverage": "1960 onward, varies by series; any country",
        "terms": "CC BY 4.0 (World Bank open data terms)",
        "retrieval": "Live on each call",
        "status": "ready",
    },
    "states": {
        "dataset": "36 states + FCT: capitals, geopolitical zones, ISO 3166-2 codes",
        "publisher": "Constitution of the Federal Republic of Nigeria (1999); ISO 3166-2:NG",
        "url": "https://www.iso.org/obp/ui/#iso:code:3166:NG",
        "endpoint": "Bundled in the package (works offline)",
        "frequency": "Static",
        "coverage": "37 units, 6 zones",
        "terms": "Facts; MIT with the package",
        "retrieval": "Bundled",
        "status": "ready",
    },
    "inflation": {
        "dataset": "CPI and inflation (headline, food, core), national and by state",
        "publisher": "National Bureau of Statistics (NBS)",
        "url": "https://nigerianstat.gov.ng/elibrary",
        "endpoint": "Monthly Excel/PDF releases (parser planned)",
        "frequency": "Monthly",
        "coverage": "Planned for v0.2",
        "terms": "Public NBS publications; cite NBS",
        "retrieval": "Planned",
        "status": "planned",
    },
    "food_prices": {
        "dataset": "Selected Food Prices Watch (item × state × month)",
        "publisher": "National Bureau of Statistics (NBS)",
        "url": "https://nigerianstat.gov.ng/elibrary",
        "endpoint": "Monthly Excel releases (parser planned)",
        "frequency": "Monthly",
        "coverage": "Planned for v0.2",
        "terms": "Public NBS publications; cite NBS",
        "retrieval": "Planned",
        "status": "planned",
    },
}


def sources(status: str | None = None) -> pd.DataFrame:
    """Table of every dataset, its publisher, URL, licence and status.

    Parameters
    ----------
    status : {"ready", "planned"}, optional
        Filter by status.
    """
    df = pd.DataFrame.from_dict(SOURCES, orient="index").rename_axis("function").reset_index()
    if status is not None:
        df = df[df["status"] == status].reset_index(drop=True)
    return df
