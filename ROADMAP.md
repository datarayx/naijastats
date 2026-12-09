# Roadmap

## v0.1 (this release)
- [x] CBN official exchange rates (recent window), long and wide formats
- [x] World Bank indicators for Nigeria with friendly aliases and peer-country comparison
- [x] States / FCT / geopolitical zones reference table
- [x] Offline test suite, CI on Python 3.10–3.13

## v0.2: National Bureau of Statistics (NBS)
- [ ] CPI and headline / food / core inflation (national and by state)
- [ ] Selected Food Prices Watch (item × state × month)
- [ ] GDP by sector (quarterly)
- [ ] Labour force statistics

## v0.3: More CBN series and caching
- [ ] Historical exchange-rate archive
- [ ] Monetary policy rate, money supply, interbank rates
- [ ] Local disk cache (`ns.set_cache_dir(...)`) for offline and classroom use

## v0.4: Health and household surveys (headline indicators)
- [ ] NDHS / MICS state-level indicators
- [ ] Links to microdata loaders (e.g. LSMS_Library, pdhs) rather than duplicating them

## Teaching
- [ ] `naijastats.datasets`: cleaned, documented teaching datasets with exercises
- [ ] Example notebooks: inflation and exchange-rate pass-through, state comparisons

## Publication
- [ ] Documentation site
- [ ] Release on PyPI
- [ ] Software paper for the Journal of Open Source Software (JOSS)
