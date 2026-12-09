# naijastats

**Official Nigerian statistics as tidy pandas DataFrames, with every number traceable to its source.**

[![PyPI](https://img.shields.io/pypi/v/naijastats.svg)](https://pypi.org/project/naijastats/)
[![CI](https://github.com/datarayx/naijastats/actions/workflows/ci.yml/badge.svg)](https://github.com/datarayx/naijastats/actions/workflows/ci.yml)
[![Docs](https://img.shields.io/badge/docs-datarayx.github.io%2Fnaijastats-blue)](https://datarayx.github.io/naijastats/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **Status: alpha (v0.1).** Function names may still change before v1.0. Breaking changes are listed
> in the [changelog](CHANGELOG.md). Data are fetched live from the publishers, so values match what
> they currently publish.

**Website and docs:** https://datarayx.github.io/naijastats/ · **Example gallery:** [charts with code](https://datarayx.github.io/naijastats/gallery/)

```bash
pip install naijastats
```

```python
import naijastats as ns

ns.exchange_rates("USD")                       # CBN official rates: buying, central, selling
ns.exchange_rates(["USD", "GBP", "EUR"], wide=True)
ns.indicator("inflation", start=2000)          # World Bank series for Nigeria
ns.indicator("gdp_growth", country="GHA")      # ...or any peer country
ns.states(zone="South South")                  # states, capitals, zones, ISO codes (offline)
ns.sources()                                   # where every dataset comes from
```

## Why

Nigerian research and reporting often run on numbers copied by hand from PDFs, press releases and old
spreadsheets: slow, error-prone, and impossible to trace back to the publisher. naijastats aims to be
the reproducible alternative:

- **Every dataset has a source.** Publisher, URL, licence and retrieval method are recorded in code
  (`ns.sources()`) and on the [Sources page](https://datarayx.github.io/naijastats/sources/).
- **Nothing is guessed.** Values come straight from the publisher. Anything not yet supported is marked
  *planned* rather than approximated.
- **Analysis-ready.** Long, tidy tables with real dates and numbers, ready for pandas, statsmodels,
  pyfixest or export to Excel, Stata and R.
- **Tested in CI** on Python 3.10–3.13, plus daily live checks against the real CBN and World Bank APIs.

## Coverage

| Dataset | Function | Source | Frequency / span | Status |
|---|---|---|---|---|
| Official exchange rates (buying / central / selling) | `exchange_rates()` | Central Bank of Nigeria | Daily, recent window (~6 weeks) | ✅ ready |
| World Bank indicators for Nigeria (and peers) | `indicator()` | World Bank | Annual, 1960 onward | ✅ ready |
| States + FCT, capitals, zones, ISO codes | `states()`, `zones()` | Constitution; ISO 3166-2:NG | Static, 37 units | ✅ ready |
| CPI and inflation, national and by state | `inflation()` | National Bureau of Statistics | Monthly | 🛠 planned (v0.2) |
| Selected Food Prices Watch | `food_prices()` | National Bureau of Statistics | Monthly | 🛠 planned (v0.2) |
| Historical CBN exchange-rate archive, MPR, money supply | – | Central Bank of Nigeria | Daily / monthly | 🛠 planned (v0.3) |

See the [roadmap](ROADMAP.md) and the [open issues](https://github.com/datarayx/naijastats/issues).

## Using the data responsibly

The data belong to their publishers. When you use naijastats in a paper, report or article, **cite the
original source** (for example, *Central Bank of Nigeria* or *World Bank, World Development Indicators*)
and, if helpful, cite naijastats as the tool used to retrieve it ([CITATION.cff](CITATION.cff)).
World Bank data are CC BY 4.0. CBN and NBS data are public publications of those agencies.

## Related projects

- [naija-data](https://pypi.org/project/naija-data/): Nigerian reference data such as LGAs, wards,
  constituencies, banks and phone/NUBAN helpers. naijastats focuses on statistical time series; use both together.
- [wbgapi](https://pypi.org/project/wbgapi/): full-featured client for the World Bank API.
- [LSMS_Library](https://github.com/ligon/LSMS_Library) and [pdhs](https://pypi.org/project/pdhs/):
  household-survey microdata (LSMS, DHS).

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
