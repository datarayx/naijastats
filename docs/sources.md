# Sources

Where every dataset in naijastats comes from. This page is generated from the code
(`src/naijastats/sources.py`); the same table is available in Python with `ns.sources()`.

| Function | Dataset | Publisher | Frequency | Licence / terms | Status |
|---|---|---|---|---|---|
| `exchange_rates()` | [Official exchange rates (buying, central, selling)](https://www.cbn.gov.ng/rates/ExchRateByCurrency.html) | Central Bank of Nigeria (CBN) | Daily (business days) | Public information published by CBN; cite CBN as the source | ✅ ready |
| `indicator()` | [World Development Indicators and other World Bank series](https://data.worldbank.org/country/nigeria) | World Bank | Annual (most series) | CC BY 4.0 (World Bank open data terms) | ✅ ready |
| `states()` | [36 states + FCT: capitals, geopolitical zones, ISO 3166-2 codes](https://www.iso.org/obp/ui/#iso:code:3166:NG) | Constitution of the Federal Republic of Nigeria (1999); ISO 3166-2:NG | Static | Facts; MIT with the package | ✅ ready |
| `inflation()` | [CPI and inflation (headline, food, core), national and by state](https://nigerianstat.gov.ng/elibrary) | National Bureau of Statistics (NBS) | Monthly | Public NBS publications; cite NBS | 🛠 planned |
| `food_prices()` | [Selected Food Prices Watch (item × state × month)](https://nigerianstat.gov.ng/elibrary) | National Bureau of Statistics (NBS) | Monthly | Public NBS publications; cite NBS | 🛠 planned |

## Details

### `exchange_rates()`

- **Dataset:** Official exchange rates (buying, central, selling)
- **Publisher:** Central Bank of Nigeria (CBN)
- **Web page:** <https://www.cbn.gov.ng/rates/ExchRateByCurrency.html>
- **Retrieved from:** https://www.cbn.gov.ng/api/GetAllExchangeRatesGRAPH
- **Coverage:** Recent window published by CBN (about the last 6 weeks)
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

- **Dataset:** CPI and inflation (headline, food, core), national and by state
- **Publisher:** National Bureau of Statistics (NBS)
- **Web page:** <https://nigerianstat.gov.ng/elibrary>
- **Retrieved from:** Monthly Excel/PDF releases (parser planned)
- **Coverage:** Planned for v0.2
- **How it's fetched:** Planned

### `food_prices()`

- **Dataset:** Selected Food Prices Watch (item × state × month)
- **Publisher:** National Bureau of Statistics (NBS)
- **Web page:** <https://nigerianstat.gov.ng/elibrary>
- **Retrieved from:** Monthly Excel releases (parser planned)
- **Coverage:** Planned for v0.2
- **How it's fetched:** Planned

## Our data policy

- Values come straight from the publisher; nothing is estimated or filled in.
- Anything not yet supported is marked *planned*, never approximated.
- Found a problem with the data? [Open an issue](https://github.com/datarayx/naijastats/issues) with a link to the source.
