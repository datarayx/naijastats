# World Bank indicators

Annual series from the **World Bank Indicators API**, for Nigeria by default or any other country.

```python
ns.world_bank(indicator, start=None, end=None, country="NGA")
```

| Argument | Meaning |
|---|---|
| `indicator` | A friendly name (below) or **any** World Bank indicator code, e.g. `"SP.POP.TOTL"`. |
| `start`, `end` | Year bounds, inclusive. |
| `country` | ISO3 code, e.g. `"GHA"`, `"KEN"`, `"ZAF"`, `"EGY"`. Default `"NGA"`. |

## Output

| column | type | description |
|---|---|---|
| `year` | int | year |
| `value` | float | the indicator value (missing years are dropped) |
| `indicator` | str | the World Bank's full indicator name |
| `code` | str | World Bank indicator code |
| `country` | str | ISO3 country code |

## Built-in names

Run `ns.world_bank_indicators()` for the current list.

| indicator | code | label |
|---|---|---|
| `inflation` | FP.CPI.TOTL.ZG | Inflation, consumer prices (annual %) |
| `gdp` | NY.GDP.MKTP.CD | GDP (current US$) |
| `gdp_growth` | NY.GDP.MKTP.KD.ZG | GDP growth (annual %) |
| `gdp_per_capita` | NY.GDP.PCAP.CD | GDP per capita (current US$) |
| `population` | SP.POP.TOTL | Population, total |
| `unemployment` | SL.UEM.TOTL.ZS | Unemployment (% of labour force, modelled ILO) |
| `poverty_headcount` | SI.POV.DDAY | Poverty headcount at international poverty line (%) |
| `life_expectancy` | SP.DYN.LE00.IN | Life expectancy at birth (years) |
| `under5_mortality` | SH.DYN.MORT | Under-5 mortality rate (per 1,000 live births) |
| `official_exchange_rate` | PA.NUS.FCRF | Official exchange rate (₦ per US$, period average) |

Want more names? It's a [good first issue](https://github.com/datarayx/naijastats/issues/4).

## Finding other codes

Search [data.worldbank.org](https://data.worldbank.org/indicator); the code is the last part of an
indicator's URL (for example `.../indicator/SP.DYN.LE00.IN`).

**Source:** World Bank, World Development Indicators and related databases. Licence: CC BY 4.0.
