# Sources

Where every dataset in naijastats comes from. This page is generated from the code
(`src/naijastats/sources.py`); the same table is available in Python with `ns.sources()`.

| Function | Dataset | Publisher | Frequency | Licence / terms | Status |
|---|---|---|---|---|---|
| `exchange_rates()` | [Official exchange rates (buying, central, selling)](https://www.cbn.gov.ng/rates/ExchRateByCurrency.html) | Central Bank of Nigeria (CBN) | Daily (business days) | Public information published by CBN; cite CBN as the source | ✅ ready |
| `nfem_rates()` | [NFEM official market rate (N/US$): weighted average, high, low, close, deals, turnover](https://www.cbn.gov.ng/rates/ExchRateByCurrency.html) | Central Bank of Nigeria (CBN) | Daily (business days) | Public information published by CBN; cite CBN as the source | ✅ ready |
| `money_supply()` | [Money supply (M1, M2, M3), base money and credit aggregates](https://www.cbn.gov.ng/rates/mnycredit.html) | Central Bank of Nigeria (CBN) | Monthly (annual before 1993) | Public information published by CBN; cite CBN as the source | ✅ ready |
| `interest_rates()` | [Monetary Policy Rate, Treasury bill, deposit and lending rates](https://www.cbn.gov.ng/rates/mnymktind.html) | Central Bank of Nigeria (CBN) | Monthly | Public information published by CBN; cite CBN as the source | ✅ ready |
| `interbank_rates()` | [Interbank rates: open buy-back (OBB), call and term rates](https://www.cbn.gov.ng/rates/interbankrates.html) | Central Bank of Nigeria (CBN) | Daily (business days) | Public information published by CBN; cite CBN as the source | ✅ ready |
| `gdp()` | [GDP by economic activity (57 sectors), real and nominal; 2019 base (NBS) and 2010 base (CBN)](https://microdata.nigerianstat.gov.ng/index.php/catalog/147) | National Bureau of Statistics (NBS); Central Bank of Nigeria (CBN) for the 2010 base | Annual and quarterly | Public NBS and CBN publications; cite NBS (and CBN for the 2010 base) | ✅ ready |
| `crude_oil()` | [Crude oil: Bonny Light price (US$/barrel), Nigeria's production and exports (mbpd)](https://www.cbn.gov.ng/rates/crudeoil.html) | Central Bank of Nigeria (CBN) | Monthly; daily (price) | Public information published by CBN; cite CBN as the source | ✅ ready |
| `dhs()` | [Demographic and Health Survey indicators: mortality, nutrition, fertility, vaccination, maternal care, water, electricity](https://api.dhsprogram.com) | The DHS Program (ICF), with the National Population Commission (NPC) and NMEP | Survey rounds (DHS 1990-2025, MIS 2010-2021) | Cite: The DHS Program Indicator Data API, The Demographic and Health Surveys (DHS) Program. ICF. Originally funded by USAID. Available from api.dhsprogram.com | ✅ ready |
| `indicator()` | [World Development Indicators and other World Bank series](https://data.worldbank.org/country/nigeria) | World Bank | Annual (most series) | CC BY 4.0 (World Bank open data terms) | ✅ ready |
| `states()` | [36 states + FCT: capitals, geopolitical zones, ISO 3166-2 codes](https://www.iso.org/obp/ui/#iso:code:3166:NG) | Constitution of the Federal Republic of Nigeria (1999); ISO 3166-2:NG | Static | Facts; MIT with the package | ✅ ready |
| `inflation()` | [National CPI and inflation: headline, food, core, all items less farm produce](https://microdata.nigerianstat.gov.ng/index.php/catalog/154) | National Bureau of Statistics (NBS) | Monthly | Public NBS publications; cite NBS | ✅ ready |
| `state_inflation()` | [CPI and inflation by state (36 states + FCT): headline and food](https://microdata.nigerianstat.gov.ng/index.php/catalog/154) | National Bureau of Statistics (NBS) | Monthly | Public NBS publications; cite NBS | ✅ ready |
| `food_prices()` | [Selected Food Price Watch: average prices of ~42 food items, national and by zone](https://microdata.nigerianstat.gov.ng/index.php/catalog/162) | National Bureau of Statistics (NBS) | Monthly | Public NBS publications; cite NBS | ✅ ready |

## Details

### `exchange_rates()`

- **Dataset:** Official exchange rates (buying, central, selling)
- **Publisher:** Central Bank of Nigeria (CBN)
- **Web page:** <https://www.cbn.gov.ng/rates/ExchRateByCurrency.html>
- **Retrieved from:** https://www.cbn.gov.ng/api/GetAllExchangeRatesGRAPH (recent); .../GetAllExchangeRates (archive)
- **Coverage:** December 2001 to date (archive); latest few weeks without a start date
- **How it's fetched:** Live on each call

### `nfem_rates()`

- **Dataset:** NFEM official market rate (N/US$): weighted average, high, low, close, deals, turnover
- **Publisher:** Central Bank of Nigeria (CBN)
- **Web page:** <https://www.cbn.gov.ng/rates/ExchRateByCurrency.html>
- **Retrieved from:** https://www.cbn.gov.ng/api/GetAllNFEM_Rates
- **Coverage:** December 2024 to date; deals and turnover from March 2026
- **How it's fetched:** Live on each call

### `money_supply()`

- **Dataset:** Money supply (M1, M2, M3), base money and credit aggregates
- **Publisher:** Central Bank of Nigeria (CBN)
- **Web page:** <https://www.cbn.gov.ng/rates/mnycredit.html>
- **Retrieved from:** https://www.cbn.gov.ng/api/GetAllMoneyAndCreditStats
- **Coverage:** Monthly from January 1993; annual 1960-1992; millions of naira
- **How it's fetched:** Live on each call

### `interest_rates()`

- **Dataset:** Monetary Policy Rate, Treasury bill, deposit and lending rates
- **Publisher:** Central Bank of Nigeria (CBN)
- **Web page:** <https://www.cbn.gov.ng/rates/mnymktind.html>
- **Retrieved from:** https://www.cbn.gov.ng/api/GetAllMoneyMarketIndicators
- **Coverage:** January 2006 to date (MPR from December 2006); percent per year
- **How it's fetched:** Live on each call

### `interbank_rates()`

- **Dataset:** Interbank rates: open buy-back (OBB), call and term rates
- **Publisher:** Central Bank of Nigeria (CBN)
- **Web page:** <https://www.cbn.gov.ng/rates/interbankrates.html>
- **Retrieved from:** https://www.cbn.gov.ng/api/GetAllInterbankRates
- **Coverage:** August 2001 to date (term rates end between 2017 and 2025); percent
- **How it's fetched:** Live on each call

### `gdp()`

- **Dataset:** GDP by economic activity (57 sectors), real and nominal; 2019 base (NBS) and 2010 base (CBN)
- **Publisher:** National Bureau of Statistics (NBS); Central Bank of Nigeria (CBN) for the 2010 base
- **Web page:** <https://microdata.nigerianstat.gov.ng/index.php/catalog/147>
- **Retrieved from:** NBS GDP release Excel tables (2019 base); https://www.cbn.gov.ng/api/GetAllRealGDP (2010 base)
- **Coverage:** 2019 base: annual from 2019, quarterly from Q1 2023. 2010 base: annual 1981-2024, quarterly 2010-2024. Billions of naira
- **How it's fetched:** Downloaded on each call (NBS files cached for the session)

### `crude_oil()`

- **Dataset:** Crude oil: Bonny Light price (US$/barrel), Nigeria's production and exports (mbpd)
- **Publisher:** Central Bank of Nigeria (CBN)
- **Web page:** <https://www.cbn.gov.ng/rates/crudeoil.html>
- **Retrieved from:** https://www.cbn.gov.ng/api/GetAllCrudeOilPrices (monthly); .../GetAllDailyCrude (daily)
- **Coverage:** Monthly from January 2006; daily price from October 2009
- **How it's fetched:** Live on each call

### `dhs()`

- **Dataset:** Demographic and Health Survey indicators: mortality, nutrition, fertility, vaccination, maternal care, water, electricity
- **Publisher:** The DHS Program (ICF), with the National Population Commission (NPC) and NMEP
- **Web page:** <https://api.dhsprogram.com>
- **Retrieved from:** https://api.dhsprogram.com/rest/dhs/data
- **Coverage:** National; six zones from 2003; 36 states and FCT from 2013
- **How it's fetched:** Live on each call

### `indicator()`

- **Dataset:** World Development Indicators and other World Bank series
- **Publisher:** World Bank
- **Web page:** <https://data.worldbank.org/country/nigeria>
- **Retrieved from:** https://api.worldbank.org/v2/
- **Coverage:** 1960 onward, varies by series; any country
- **How it's fetched:** Live on each call

### `states()`

- **Dataset:** 36 states + FCT: capitals, geopolitical zones, ISO 3166-2 codes
- **Publisher:** Constitution of the Federal Republic of Nigeria (1999); ISO 3166-2:NG
- **Web page:** <https://www.iso.org/obp/ui/#iso:code:3166:NG>
- **Retrieved from:** Bundled in the package (works offline)
- **Coverage:** 37 units, 6 zones
- **How it's fetched:** Bundled

### `inflation()`

- **Dataset:** National CPI and inflation: headline, food, core, all items less farm produce
- **Publisher:** National Bureau of Statistics (NBS)
- **Web page:** <https://microdata.nigerianstat.gov.ng/index.php/catalog/154>
- **Retrieved from:** Monthly CPI release (Excel Table 1) on the NBS Microdata Catalog
- **Coverage:** January 2023 onward (base 2024 = 100), from the latest release
- **How it's fetched:** Downloaded from NBS on each call (cached for the session)

### `state_inflation()`

- **Dataset:** CPI and inflation by state (36 states + FCT): headline and food
- **Publisher:** National Bureau of Statistics (NBS)
- **Web page:** <https://microdata.nigerianstat.gov.ng/index.php/catalog/154>
- **Retrieved from:** Monthly CPI release (Excel Table 5) on the NBS Microdata Catalog
- **Coverage:** One month per NBS release; Excel tables published from February 2025
- **How it's fetched:** Downloaded from NBS on each call (cached for the session)

### `food_prices()`

- **Dataset:** Selected Food Price Watch: average prices of ~42 food items, national and by zone
- **Publisher:** National Bureau of Statistics (NBS)
- **Web page:** <https://microdata.nigerianstat.gov.ng/index.php/catalog/162>
- **Retrieved from:** Monthly Food Price Watch release (Excel tables) on the NBS Microdata Catalog
- **Coverage:** Releases with Excel tables, from late 2024; national, six zones, highest/lowest state
- **How it's fetched:** Downloaded from NBS on each call (cached for the session)

## Our data policy

- Values come straight from the publisher; nothing is estimated or filled in.
- Anything not yet supported is marked *planned*, never approximated.
- Found a problem with the data? [Open an issue](https://github.com/datarayx/naijastats/issues) with a link to the source.
