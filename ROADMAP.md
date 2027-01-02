# Roadmap

## v0.1
- [x] CBN official exchange rates (recent window), long and wide formats
- [x] World Bank indicators for Nigeria with friendly aliases and peer-country comparison
- [x] States / FCT / geopolitical zones reference table
- [x] Offline test suite, CI on Python 3.10–3.13

## v0.2: NBS inflation
- [x] CPI and headline / food / core inflation (national and by state)

## v0.3: NBS food prices
- [x] Selected Food Price Watch (item × month, national and six zones, highest/lowest state)
- [x] Daily live data check that opens an issue when a source changes its format

## v0.4: More CBN series and caching
- [x] Historical exchange-rate archive (daily from December 2001, with a `suspect` flag)
- [x] NFEM official market rate: high/low/close, deals and turnover
- [x] Monetary policy rate, money supply, interbank rates
- [x] Local disk cache (`ns.set_cache_dir(...)`) for offline and classroom use

## v0.5: More NBS series
- [x] GDP by sector, 2010 base (annual 1981–2024, quarterly 2010–2024, via CBN)
- [x] GDP on NBS's 2019 base (rebased 2025): annual from 2019, quarterly from Q1 2023
- [ ] Labour force statistics: deferred. NBS publishes the Labour Force Survey only as PDF reports
  (latest Q2 2024), with no Excel tables; `ns.world_bank("unemployment")` gives the ILO modelled rate

## v0.6: Crude oil
- [x] Bonny Light price, oil production and exports (CBN), monthly from 2006, daily price from 2009

## v0.7: Health and household surveys (headline indicators)
- [x] DHS and MIS indicators via the DHS Program API: national, zones, states (`ns.dhs()`)
- [x] MICS and UN estimates via the UNICEF Data Warehouse: national series; state child mortality
  2000–2021 and foundational learning 2021 (`ns.unicef()`). Full MICS state tables need the
  microdata (registration), so they are not included

## v0.10: Reliability and state finances
- [x] Nightly backup of the NBS tables, used with a warning when NBS is down
- [x] FAAC allocations to the 36 states, FCT and 774 local government councils (`ns.faac()`)
- [x] CBN external reserves, daily from 2006 (`ns.reserves()`)
- [ ] State debt (DMO): deferred. Recent DMO state debt reports are published as PDF only

## v0.11: Analysis helpers
- [x] Real terms (`deflate`), rebasing, growth rates, naira/dollar conversion
- [x] State-name cleaning and joins by state (`state_name`, `merge_states`)
- [x] FAAC added to the nightly NBS backup

## v1.0: Stable names
- [x] Clearer, consistent names; old ones work until 2.0
- [x] A function reference with every option and column
- [x] Source details on every table
- [x] Tests on Windows, Mac and Python 3.10 to 3.14, and before each release

## Next
- [x] A web page for people who don't code: [NaijaStats website](https://naijastats.com)
- [x] Its own address: naijastats.com

## Teaching
- [x] `naijastats.datasets`: cleaned, documented teaching datasets with exercises (six, offline)
- [x] Example notebooks: inflation and exchange-rate pass-through, Nigeria vs peers, state comparisons

## Publication
- [x] Documentation site
- [x] Release on PyPI
- [ ] conda-forge (submitted)
- [ ] Software paper for the Journal of Open Source Software (JOSS): draft on the `joss-paper`
  branch. JOSS needs six months of public history, so submit after 8 June 2027, with evidence of
  research use
