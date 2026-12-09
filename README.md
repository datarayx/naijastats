# naijastats

**Nigerian statistics in one line of Python.**

`naijastats` pulls official Nigerian economic and social data into tidy
[pandas](https://pandas.pydata.org) DataFrames, so researchers, students,
analysts and journalists can spend their time on analysis instead of
copying numbers out of PDFs and websites.

[![CI](https://github.com/datarayx/naijastats/actions/workflows/ci.yml/badge.svg)](https://github.com/datarayx/naijastats/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> Status: **alpha (v0.1)**. The API may change. Feedback and contributions are very welcome.

## Install

```bash
pip install naijastats        # once published to PyPI
# or, from source:
pip install git+https://github.com/datarayx/naijastats
```

## Quick start

```python
import naijastats as ns

# 1. Official CBN exchange rates (naira per unit of foreign currency)
fx = ns.exchange_rates(currency="USD")                 # long format
fx_wide = ns.exchange_rates(["USD", "GBP", "EUR"], wide=True)

# 2. World Bank indicators for Nigeria, by friendly name or any WB code
cpi = ns.indicator("inflation", start=2000)
pop = ns.indicator("SP.POP.TOTL")
ghana = ns.indicator("gdp_growth", country="GHA")      # compare with peers
ns.list_indicators()                                   # built-in aliases

# 3. Reference data (offline): 36 states + FCT, capitals, zones, ISO codes
ns.states()
ns.states(zone="South South")
ns.zones()
```

## Data sources

| Function | Source | Coverage |
|---|---|---|
| `exchange_rates()` | Central Bank of Nigeria public rate feed | Recent daily official rates (buying / central / selling) |
| `indicator()` | World Bank Indicators API | Annual series, 1960 onward, any country |
| `states()`, `zones()` | Bundled reference table | 36 states + FCT, 6 geopolitical zones |

All data belong to their publishers. Please cite the original source
(CBN, World Bank) as well as this package when you use them.

## Roadmap

Planned next (see [ROADMAP.md](ROADMAP.md) and the issue tracker):

- **NBS**: CPI and inflation by state, food prices (Selected Food Prices Watch), GDP by sector, labour-force statistics
- **CBN**: long historical exchange-rate archive, monetary policy rate, money supply, interest rates
- **NDHS / MICS**: headline state-level indicators
- Local caching for offline work and classrooms
- Cleaned **teaching datasets** with exercises for statistics and econometrics courses

## Related projects

- [naija-data](https://pypi.org/project/naija-data/): Nigerian reference data such as LGAs, wards,
  banks and phone/NUBAN helpers. `naijastats` focuses on statistical time series; use both together.
- [wbgapi](https://pypi.org/project/wbgapi/): full-featured client for the World Bank API.
- [LSMS_Library](https://github.com/ligon/LSMS_Library) and [pdhs](https://pypi.org/project/pdhs/):
  household-survey microdata (LSMS, DHS).

## Contributing

This project is built in the open and newcomers are welcome, including
first-time open-source contributors. Read [CONTRIBUTING.md](CONTRIBUTING.md),
then pick an issue labelled **good first issue**.

## Citation

If you use `naijastats` in research, please cite it (see [CITATION.cff](CITATION.cff)).

## About

Maintained by **Dr Kenneth Apeh** and **[Datarayx Insight](https://datarayx.tech)**, Abuja, Nigeria.
Released under the MIT License.
