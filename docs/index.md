![naijastats: official Nigerian statistics from NBS, CBN and the World Bank as tidy pandas DataFrames](assets/banner.png)

# naijastats

**Official Nigerian statistics as tidy pandas DataFrames, with every number traceable to its source.**

```bash
pip install naijastats
```

```python
import naijastats as ns

ns.inflation(measure="headline")  # NBS monthly inflation
ns.state_inflation()  # inflation in all 36 states + FCT
ns.exchange_rates("USD")  # CBN official rates
ns.world_bank("inflation", start=2000)  # World Bank series for Nigeria
ns.states(zone="South South")  # states, capitals, zones (offline)
ns.sources()  # where every dataset comes from
```

![The naira against the US dollar, 2000–2025](assets/naira-usd.png)

*Made with three lines of naijastats. [See the code](gallery/naira-usd.md).*

## Why naijastats?

Nigerian research and reporting often run on numbers copied by hand from PDFs, press releases and old
spreadsheets. That is slow, error-prone and hard to check. naijastats fetches the numbers straight from
the publishers and returns them ready for analysis.

- **Every dataset has a source.** See the [Sources](sources.md) page or run `ns.sources()`.
- **Nothing is guessed.** Values come from the publisher; unsupported data are marked *planned*.
- **Analysis-ready.** Long, tidy tables with real dates and numbers, for pandas or
  export to Excel, Stata and R.
- **Tested daily** against the real CBN, NBS and World Bank sources.

## Who it's for

- **Researchers and students** writing papers and theses on the Nigerian economy
- **Lecturers** who want real Nigerian data for statistics and econometrics classes
- **Analysts and journalists** who need up-to-date, citable figures
- **Developers** building dashboards on Nigerian indicators

## What's covered

| Dataset | Function | Source | Status |
|---|---|---|---|
| Official exchange rates, daily from 2001 | `exchange_rates()` | Central Bank of Nigeria | ✅ ready |
| Official market rate (NFEM) | `nfem_rates()` | Central Bank of Nigeria | ✅ ready |
| Money supply and credit | `money_supply()` | Central Bank of Nigeria | ✅ ready |
| MPR and interest rates | `interest_rates()` | Central Bank of Nigeria | ✅ ready |
| Interbank rates | `interbank_rates()` | Central Bank of Nigeria | ✅ ready |
| GDP by sector | `gdp()` | NBS (2019 base), CBN (2010 base) | ✅ ready |
| Crude oil price, production, exports | `crude_oil()` | Central Bank of Nigeria | ✅ ready |
| Health and household surveys (DHS) | `dhs()` | The DHS Program | ✅ ready |
| Child indicators: MICS and UN estimates, state child mortality and learning | `unicef()` | UNICEF | ✅ ready |
| World Bank indicators | `world_bank()` | World Bank | ✅ ready |
| States, capitals, zones | `states()`, `zones()` | Constitution; ISO 3166-2:NG | ✅ ready |
| CPI and inflation (headline, food, core) | `inflation()` | National Bureau of Statistics | ✅ ready |
| Inflation by state | `state_inflation()` | National Bureau of Statistics | ✅ ready |
| Food prices: ~42 items, national and by zone | `food_prices()` | National Bureau of Statistics | ✅ ready |

!!! note "Status: stable"
    Since 1.0, the functions, options and columns in the [function reference](reference.md) will keep
    working until 2.0. Every change is listed in the
    [changelog](https://github.com/datarayx/naijastats/blob/main/CHANGELOG.md).
    [Request a dataset](https://github.com/datarayx/naijastats/issues/new?template=data_request.md)
    or [help build it](contributing.md).

---

Created and maintained by **Dr Kenneth Apeh** and **[Datarayx Insight](https://datarayx.tech)**, Abuja, Nigeria.

!!! tip "Don't code?"
    The [NaijaStats website](https://naijastats.com) puts the same data
    in your browser: pick a dataset and a state, see a chart, and download a CSV.
