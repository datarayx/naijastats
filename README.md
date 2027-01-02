<p align="center">
  <img src="https://raw.githubusercontent.com/datarayx/naijastats/main/docs/assets/banner.png" alt="naijastats: official Nigerian statistics from NBS, CBN and the World Bank as tidy pandas DataFrames" width="100%">
</p>

# naijastats

**Official Nigerian statistics as tidy pandas DataFrames, with every number traceable to its source.**

[![PyPI](https://img.shields.io/pypi/v/naijastats.svg)](https://pypi.org/project/naijastats/)
[![CI](https://github.com/datarayx/naijastats/actions/workflows/ci.yml/badge.svg)](https://github.com/datarayx/naijastats/actions/workflows/ci.yml)
[![Docs](https://img.shields.io/badge/docs-datarayx.github.io%2Fnaijastats-blue)](https://datarayx.github.io/naijastats/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25109568.svg)](https://doi.org/10.5281/zenodo.25109568)

> **Status: stable.** Since 1.0, the functions, options and columns in the
> [function reference](https://datarayx.github.io/naijastats/reference/) will keep working
> until 2.0. Changes are listed in the [changelog](CHANGELOG.md). Data are fetched live from the publishers, so values match what
> they currently publish.

**Website and docs:** https://datarayx.github.io/naijastats/ · **Example gallery:** [charts with code](https://datarayx.github.io/naijastats/gallery/)

```bash
pip install naijastats
```

```python
import naijastats as ns

ns.inflation(measure="headline")  # NBS monthly inflation, from Jan 2023
ns.state_inflation()  # inflation in all 36 states + FCT
ns.food_prices(item="rice")  # NBS average food prices, national and by zone
ns.exchange_rates("USD")  # CBN official rates: buying, central, selling
ns.exchange_rates(["USD", "GBP", "EUR"], wide=True)
ns.exchange_rates("USD", start="2001-12-10")  # full CBN archive, daily since 2001
ns.nfem_rates()  # CBN official market rate with high/low, deals and turnover
ns.interest_rates("mpr")  # Monetary Policy Rate, monthly
ns.money_supply(["m1", "m2", "m3"])  # money supply, millions of naira
ns.gdp(["agriculture", "industry", "services"], wide=True)  # GDP by sector (NBS, 2019 base)
ns.crude_oil()  # Bonny Light price, oil production and exports, monthly from 2006
ns.dhs("stunting", level="state")  # DHS survey indicators, by state
ns.unicef("under5_mortality", level="state")  # UNICEF: MICS and UN estimates
ns.faac(item="total_net")  # what each state received from FAAC last month
ns.jobs("state")  # unemployment in every state (also ns.poverty, ns.population)
ns.reserves(frequency="monthly")  # CBN external reserves, US$ billions
ns.to_usd(ns.deflate(ns.faac(item="total_net")))  # real terms and dollars, in one line
ns.datasets.load("states")  # bundled teaching datasets: offline, fixed
ns.world_bank("inflation", start=2000)  # World Bank series for Nigeria
ns.world_bank("gdp_growth", country="GHA")  # ...or any peer country
ns.states(zone="South South")  # states, capitals, zones, ISO codes (offline)
ns.sources()  # where every dataset comes from
ns.set_cache_dir()  # optional: keep downloads on disk for offline and classroom use
```

## Why

Nigerian research and reporting often run on numbers copied by hand from PDFs, press releases and old
spreadsheets: slow, error-prone, and impossible to trace back to the publisher. naijastats aims to be
the reproducible alternative:

- **Every dataset has a source.** Publisher, URL, licence and retrieval method are recorded in code
  (`ns.sources()`) and on the [Sources page](https://datarayx.github.io/naijastats/sources/). Each table
  carries its own: `df.attrs` names the publisher, web address, release and day of download.
- **Nothing is guessed.** Values come straight from the publisher. Anything not yet supported is marked
  *planned* rather than approximated.
- **Analysis-ready.** Long, tidy tables with real dates and numbers, ready for pandas or
  export to Excel, Stata and R.
- **Tested in CI** on Python 3.10–3.14, Linux, Windows and Mac, plus daily live checks against the real CBN, NBS and World Bank sources.

## Don't code? Use the explorer

The **[NaijaStats website](https://naijastats.com)** puts the same data in
your browser: pick a dataset and a state, see a chart, switch to real terms or US dollars, and
download a CSV. Refreshed every night.

## Coverage

| Dataset | Function | Source | Frequency / span | Status |
|---|---|---|---|---|
| Official exchange rates (buying / central / selling) | `exchange_rates()` | Central Bank of Nigeria | Daily, from Dec 2001 | ✅ ready |
| Any table on the NaijaStats website, including treasury bills, phone lines and petrol prices | `load_table()`, `catalog()` | CBN, NCC, NMDPRA, OAGF and others | Daily or monthly | ✅ ready |
| World Bank indicators for Nigeria (and peers) | `world_bank()` | World Bank | Annual, 1960 onward | ✅ ready |
| States + FCT, capitals, zones, ISO codes | `states()`, `zones()` | Constitution; ISO 3166-2:NG | Static, 37 units | ✅ ready |
| CPI and inflation (headline, food, core) | `inflation()` | National Bureau of Statistics | Monthly, Jan 2023 onward | ✅ ready |
| Inflation by state (36 states + FCT) | `state_inflation()` | National Bureau of Statistics | Monthly, from 2025 | ✅ ready |
| Food prices: ~42 items, national and by zone | `food_prices()` | National Bureau of Statistics | Monthly, from late 2024 | ✅ ready |
| Official market rate (NFEM): rate, high/low/close, deals, turnover | `nfem_rates()` | Central Bank of Nigeria | Daily, from Dec 2024 | ✅ ready |
| Money supply (M1, M2, M3) and credit aggregates | `money_supply()` | Central Bank of Nigeria | Monthly from 1993, annual 1960–1992 | ✅ ready |
| MPR, Treasury bill, deposit and lending rates | `interest_rates()` | Central Bank of Nigeria | Monthly from 2006 | ✅ ready |
| Interbank rates (OBB, call, term) | `interbank_rates()` | Central Bank of Nigeria | Daily from 2001 | ✅ ready |
| GDP by sector (57 activities and groups), real and nominal | `gdp()` | NBS (2019 base); CBN (2010 base) | 2019 base: annual from 2019, quarterly from 2023. 2010 base: 1981–2024 | ✅ ready |
| Crude oil: Bonny Light price, production, exports | `crude_oil()` | Central Bank of Nigeria | Monthly from 2006, daily price from 2009 | ✅ ready |
| External reserves: gross, liquid, blocked | `reserves()` | Central Bank of Nigeria | Daily from April 2006 | ✅ ready |
| FAAC allocations to the 36 states, FCT and 774 councils | `faac()` | OAGF, via National Bureau of Statistics | Monthly, from July 2024 | ✅ ready |
| Health and household survey indicators: mortality, nutrition, vaccination, fertility | `dhs()` | The DHS Program (NPC, NMEP) | DHS 1990–2025, MIS 2010–2021; national, zones, states | ✅ ready |
| Child indicators from MICS and UN estimates: child labour, early childhood, vaccination, water and sanitation; under-5 mortality and learning by state | `unicef()` | UNICEF (NBS for MICS; UN IGME, WHO, JMP) | National series; states: mortality 2000–2021, learning 2021 | ✅ ready |

See the [roadmap](ROADMAP.md) and the [open issues](https://github.com/datarayx/naijastats/issues).

## Using the data responsibly

The data belong to their publishers. When you use naijastats in a paper, report or article, **cite the
original source** (for example, *Central Bank of Nigeria* or *World Bank, World Development Indicators*)
and, if helpful, cite naijastats as the tool used to retrieve it ([CITATION.cff](CITATION.cff)).
World Bank data are CC BY 4.0. CBN and NBS data are public publications of those agencies.
For state CPI, NBS advises comparing inflation *rates* across states, not index levels.


## Contributing

Newcomers are welcome, including first-time open-source contributors. Read
[CONTRIBUTING.md](CONTRIBUTING.md), then pick an issue labelled
[**good first issue**](https://github.com/datarayx/naijastats/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22).
Need a dataset that isn't here? [Request it](https://github.com/datarayx/naijastats/issues/new?template=data_request.md).

## Contact

- Bugs, data problems and dataset requests: [GitHub issues](https://github.com/datarayx/naijastats/issues)
- Security issues: report privately (see [SECURITY.md](SECURITY.md))
- Email: datarayx.insight@gmail.com

## Licence

Code: MIT. Data remain under their publishers' terms (see `ns.sources()`).

---

Created and maintained by **Dr Kenneth Apeh** and **[Datarayx Insight](https://datarayx.tech)**, Abuja, Nigeria.
