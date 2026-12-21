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
        "endpoint": "https://www.cbn.gov.ng/api/GetAllExchangeRatesGRAPH (recent); .../GetAllExchangeRates (archive)",
        "frequency": "Daily (business days)",
        "coverage": "December 2001 to date (archive); latest few weeks without a start date",
        "terms": "Public information published by CBN; cite CBN as the source",
        "retrieval": "Live on each call",
        "status": "ready",
    },
    "nfem_rates": {
        "dataset": "NFEM official market rate (N/US$): weighted average, high, low, close, deals, turnover",
        "publisher": "Central Bank of Nigeria (CBN)",
        "url": "https://www.cbn.gov.ng/rates/ExchRateByCurrency.html",
        "endpoint": "https://www.cbn.gov.ng/api/GetAllNFEM_Rates",
        "frequency": "Daily (business days)",
        "coverage": "December 2024 to date; deals and turnover from March 2026",
        "terms": "Public information published by CBN; cite CBN as the source",
        "retrieval": "Live on each call",
        "status": "ready",
    },
    "faac": {
        "dataset": "Federation Account (FAAC) allocations to state governments and the 774 local government councils",
        "publisher": "Office of the Accountant General of the Federation, via the National Bureau of Statistics (NBS)",
        "url": "https://microdata.nigerianstat.gov.ng/index.php/catalog/156/related-materials",
        "endpoint": "NBS catalog 156: one Excel workbook per month (Tables III and IV)",
        "frequency": "Monthly",
        "coverage": "Revenue months from July 2024 (no September 2024)",
        "terms": "Public NBS publication; cite OAGF / NBS as the source",
        "retrieval": "Live on each call (cached on disk if set_cache_dir is used)",
        "status": "ready",
    },
    "money_supply": {
        "dataset": "Money supply (M1, M2, M3), base money and credit aggregates",
        "publisher": "Central Bank of Nigeria (CBN)",
        "url": "https://www.cbn.gov.ng/rates/mnycredit.html",
        "endpoint": "https://www.cbn.gov.ng/api/GetAllMoneyAndCreditStats",
        "frequency": "Monthly (annual before 1993)",
        "coverage": "Monthly from January 1993; annual 1960-1992; millions of naira",
        "terms": "Public information published by CBN; cite CBN as the source",
        "retrieval": "Live on each call",
        "status": "ready",
    },
    "interest_rates": {
        "dataset": "Monetary Policy Rate, Treasury bill, deposit and lending rates",
        "publisher": "Central Bank of Nigeria (CBN)",
        "url": "https://www.cbn.gov.ng/rates/mnymktind.html",
        "endpoint": "https://www.cbn.gov.ng/api/GetAllMoneyMarketIndicators",
        "frequency": "Monthly",
        "coverage": "January 2006 to date (MPR from December 2006); percent per year",
        "terms": "Public information published by CBN; cite CBN as the source",
        "retrieval": "Live on each call",
        "status": "ready",
    },
    "interbank_rates": {
        "dataset": "Interbank rates: open buy-back (OBB), call and term rates",
        "publisher": "Central Bank of Nigeria (CBN)",
        "url": "https://www.cbn.gov.ng/rates/interbankrates.html",
        "endpoint": "https://www.cbn.gov.ng/api/GetAllInterbankRates",
        "frequency": "Daily (business days)",
        "coverage": "August 2001 to date (term rates end between 2017 and 2025); percent",
        "terms": "Public information published by CBN; cite CBN as the source",
        "retrieval": "Live on each call",
        "status": "ready",
    },
    "gdp": {
        "dataset": "GDP by economic activity (57 sectors), real and nominal; 2019 base (NBS) and 2010 base (CBN)",
        "publisher": "National Bureau of Statistics (NBS); Central Bank of Nigeria (CBN) for the 2010 base",
        "url": "https://microdata.nigerianstat.gov.ng/index.php/catalog/147",
        "endpoint": "NBS GDP release Excel tables (2019 base); https://www.cbn.gov.ng/api/GetAllRealGDP (2010 base)",
        "frequency": "Annual and quarterly",
        "coverage": "2019 base: annual from 2019, quarterly from Q1 2023. 2010 base: annual 1981-2024, quarterly 2010-2024. Billions of naira",
        "terms": "Public NBS and CBN publications; cite NBS (and CBN for the 2010 base)",
        "retrieval": "Downloaded on each call (NBS files cached for the session)",
        "status": "ready",
    },
    "crude_oil": {
        "dataset": "Crude oil: Bonny Light price (US$/barrel), Nigeria's production and exports (mbpd)",
        "publisher": "Central Bank of Nigeria (CBN)",
        "url": "https://www.cbn.gov.ng/rates/crudeoil.html",
        "endpoint": "https://www.cbn.gov.ng/api/GetAllCrudeOilPrices (monthly); .../GetAllDailyCrude (daily)",
        "frequency": "Monthly; daily (price)",
        "coverage": "Monthly from January 2006; daily price from October 2009",
        "terms": "Public information published by CBN; cite CBN as the source",
        "retrieval": "Live on each call",
        "status": "ready",
    },
    "dhs": {
        "dataset": "Demographic and Health Survey indicators: mortality, nutrition, fertility, vaccination, maternal care, water, electricity",
        "publisher": "The DHS Program (ICF), with the National Population Commission (NPC) and NMEP",
        "url": "https://api.dhsprogram.com",
        "endpoint": "https://api.dhsprogram.com/rest/dhs/data",
        "frequency": "Survey rounds (DHS 1990-2025, MIS 2010-2021)",
        "coverage": "National; six zones from 2003; 36 states and FCT from 2013",
        "terms": "Cite: The DHS Program Indicator Data API, The Demographic and Health Surveys (DHS) Program. ICF. Originally funded by USAID. Available from api.dhsprogram.com",
        "retrieval": "Live on each call",
        "status": "ready",
    },
    "unicef": {
        "dataset": "UNICEF Data Warehouse: MICS results and UN estimates of child mortality, vaccination, nutrition, WASH; state child mortality and learning",
        "publisher": "UNICEF (with NBS for MICS; UN IGME, WHO/UNICEF, JMP, UN DESA estimates)",
        "url": "https://data.unicef.org/country/nga/",
        "endpoint": "https://sdmx.data.unicef.org/ws/public/sdmxapi/rest/data",
        "frequency": "Yearly estimates; survey rounds (MICS 2007-2021, DHS)",
        "coverage": "National, varies by series (1960 onward for mortality); states: under-5 and neonatal mortality 2000-2021, foundational learning 2021",
        "terms": "CC BY 3.0 IGO; cite UNICEF Data Warehouse (data.unicef.org) and the original source",
        "retrieval": "Live on each call",
        "status": "ready",
    },
    "reserves": {
        "dataset": "External reserves: gross, liquid and blocked, daily",
        "publisher": "Central Bank of Nigeria (CBN)",
        "url": "https://www.cbn.gov.ng/intops/reserve.html",
        "endpoint": "https://www.cbn.gov.ng/api/GetAllReserves",
        "frequency": "Daily (business days)",
        "coverage": "April 2006 to date",
        "terms": "Public CBN statistics; cite Central Bank of Nigeria",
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
        "dataset": "National CPI and inflation: headline, food, core, all items less farm produce",
        "publisher": "National Bureau of Statistics (NBS)",
        "url": "https://microdata.nigerianstat.gov.ng/index.php/catalog/154",
        "endpoint": "Monthly CPI release (Excel Table 1) on the NBS Microdata Catalog",
        "frequency": "Monthly",
        "coverage": "January 2023 onward (base 2024 = 100), from the latest release",
        "terms": "Public NBS publications; cite NBS",
        "retrieval": "Downloaded from NBS on each call (cached for the session)",
        "status": "ready",
    },
    "state_inflation": {
        "dataset": "CPI and inflation by state (36 states + FCT): headline and food",
        "publisher": "National Bureau of Statistics (NBS)",
        "url": "https://microdata.nigerianstat.gov.ng/index.php/catalog/154",
        "endpoint": "Monthly CPI release (Excel Table 5) on the NBS Microdata Catalog",
        "frequency": "Monthly",
        "coverage": "One month per NBS release; Excel tables published from February 2025",
        "terms": "Public NBS publications; cite NBS",
        "retrieval": "Downloaded from NBS on each call (cached for the session)",
        "status": "ready",
    },
    "food_prices": {
        "dataset": "Selected Food Price Watch: average prices of ~42 food items, national and by zone",
        "publisher": "National Bureau of Statistics (NBS)",
        "url": "https://microdata.nigerianstat.gov.ng/index.php/catalog/162",
        "endpoint": "Monthly Food Price Watch release (Excel tables) on the NBS Microdata Catalog",
        "frequency": "Monthly",
        "coverage": "Releases with Excel tables, from late 2024; national, six zones, highest/lowest state",
        "terms": "Public NBS publications; cite NBS",
        "retrieval": "Downloaded from NBS on each call (cached for the session)",
        "status": "ready",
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
