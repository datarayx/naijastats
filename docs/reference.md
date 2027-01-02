# Function reference

Every function in naijastats, with its options and columns. In Python, `help(ns.inflation)` explains
each option and gives examples.

**These names are stable.** Functions, options and columns on this page will keep working in every
version before naijastats 2.0. New ones may be added. If a name changes, the old one still works until
2.0, with a warning that gives the new name.

This covers the names, not the figures. Publishers revise their figures, and the series, items and
files they offer can change. Anything whose name starts with an underscore, such as `naijastats._http`,
is internal and can change at any time.

The names below assume `import naijastats as ns`.

## Prices and inflation

| Function and options | What it gives | Columns |
|---|---|---|
| `ns.inflation(measure, start, end)` | National CPI and inflation | `date`, `measure`, `cpi`, `cpi_12m_avg`, `mom_pct`, `yoy_pct`, `avg12m_pct` |
| `ns.state_inflation(month, start, end, measure)` | CPI and inflation in each state | `date`, `state`, `measure`, `cpi`, `yoy_pct`, `mom_pct` |
| `ns.food_prices(item, start, end, level)` | Average food prices | `date`, `item`, `price`, `mom_pct`, `yoy_pct`, `highest_state`, `highest_price`, `lowest_state`, `lowest_price` |
| `ns.food_items()` | The food items you can ask for, with the latest price | `item`, `price`, `date` |
| `ns.cpi_releases(with_tables_only)` | The CPI files NBS has published | `month`, `title`, `kind`, `extension`, `filename`, `url`, `resource_id` |
| `ns.food_releases()` | The food price files NBS has published | `months`, `title`, `extension`, `filename`, `url`, `resource_id` |

`ns.food_prices(level="zone")` returns `date`, `item`, `zone`, `price`.

## Exchange rates, money and the economy

| Function and options | What it gives | Columns |
|---|---|---|
| `ns.exchange_rates(currency, start, end, wide, rate)` | Official CBN rates, naira per unit of foreign currency | `date`, `currency`, `buying`, `central`, `selling`, `suspect` |
| `ns.nfem_rates(start, end)` | Daily dollar rates in the official market | `date`, `nfem_rate`, `high`, `low`, `close`, `simple_avg`, `interbank_turnover_usd`, `interbank_deals`, `total_turnover_usd`, `total_deals` |
| `ns.money_supply(series, start, end, frequency, wide)` | Money supply and credit, in millions of naira | `date`, `series`, `value` |
| `ns.money_supply_series()` | The series `money_supply()` has | `series` |
| `ns.interest_rates(series, start, end, wide)` | Monthly interest rates | `date`, `series`, `value` |
| `ns.interest_rate_series()` | The series `interest_rates()` has | `series` |
| `ns.interbank_rates(rate, start, end, wide)` | Daily rates between banks | `date`, `rate`, `value`, `low`, `high`, `suspect` |
| `ns.reserves(start, end, frequency)` | External reserves, in US dollars | `date`, `gross`, `liquid`, `blocked`, `suspect` |
| `ns.crude_oil(start, end, frequency)` | Crude oil price, production and exports | `date`, `price`, `production`, `exports` |
| `ns.gdp(sector, prices, frequency, start, end, wide, base)` | GDP by sector, in billions of naira | `date`, `sector`, `parent`, `value` |
| `ns.gdp_sectors()` | The sectors `gdp()` has | `sector`, `parent`, `level` |
| `ns.gdp_releases()` | The GDP files NBS has published | `title`, `kind`, `quarter`, `filename`, `url`, `resource_id` |

`ns.crude_oil(frequency="daily")` returns `date`, `price`, `suspect`.

`wide=True` gives one column for each currency, series, rate or sector, with `date` as the index.

## States and people

| Function and options | What it gives | Columns |
|---|---|---|
| `ns.faac(state, level, item, start, end, wide)` | Federation Account allocations | `date`, `shared`, `state`, `item`, `label`, `value` |
| `ns.faac_releases()` | The FAAC files NBS has published | `title`, `extension`, `filename`, `url`, `resource_id` |
| `ns.jobs(level, state, sex)` | Unemployment and other job figures | `date`, `participation_rate`, `employment_ratio`, `unemployment_rate`, `youth_unemployment_rate`, `urban_unemployment_rate`, `rural_unemployment_rate`, `underemployment_rate`, `self_employed_rate`, `informal_rate` |
| `ns.poverty(state)` | People who lack several basics at once, by state | `year`, `state`, `headcount_pct`, `headcount_low`, `headcount_high`, `intensity_pct`, `mpi`, `poor_millions` |
| `ns.population(state, sex)` | Projected population of each state | `year`, `state`, `sex`, `population` |
| `ns.states(zone)` | The 36 states and the FCT | `state`, `capital`, `zone`, `iso_code` |
| `ns.zones()` | The six geopolitical zones | `zone`, `n_states` |

`ns.faac(level="lgc")` adds `lgc` after `state`. `ns.faac(wide=True)` gives one column for each item.

`ns.jobs(level="state")` returns `year`, `state`, `sex`, `labour_force`, `employed`, `unemployed`, `unemployment_rate`, `underemployment_rate`, `youth_unemployment_rate`, `youth_neet_rate`, `informal_rate`, `self_employed_rate`.

## Health, children and world data

| Function and options | What it gives | Columns |
|---|---|---|
| `ns.dhs(indicator, level, survey, start, end)` | Demographic and Health Survey figures | `survey`, `year`, `level`, `indicator`, `label`, `value`, `ci_low`, `ci_high`, `denominator` |
| `ns.dhs_indicators(search, all_indicators)` | The indicators `dhs()` has | `indicator`, `code` |
| `ns.unicef(indicator, level, sex, start, end)` | Child and women's indicators | `year`, `period`, `level`, `indicator`, `label`, `sex`, `age`, `value`, `ci_low`, `ci_high`, `unit`, `source` |
| `ns.unicef_indicators(search, all_indicators)` | The indicators `unicef()` has | `indicator`, `code`, `state_level` |
| `ns.world_bank(indicator, start, end, country)` | A World Bank series, by year | `year`, `value`, `indicator`, `code`, `country` |
| `ns.world_bank_indicators()` | The World Bank series with short names | `indicator`, `code`, `label` |

With `level="state"`, `ns.dhs()` and `ns.unicef()` add `state`. With `level="zone"`, `ns.dhs()` adds `zone`.

`all_indicators=True` lists everything the publisher has, with other columns: `ns.dhs_indicators()` gives
`code`, `label`, `definition`, `topic`, and `ns.unicef_indicators()` gives `code`, `label`, `latest_year`,
`latest_value`, `unit`, `source`.

## Tables from the NaijaStats website

| Function and options | What it gives | Columns |
|---|---|---|
| `ns.load_table(name)` | One ready-made table | Differ by table |
| `ns.catalog()` | The tables `load_table()` can open | `name`, `title`, `publisher`, `frequency`, `first`, `latest`, `rows`, `source_url` |

## Working with tables

| Function and options | What it gives | Columns |
|---|---|---|
| `ns.to_usd(data, value, date, currency, rate, frequency, fx, name)` | Naira amounts in dollars, or another currency | Your table, with one column added |
| `ns.to_naira(data, value, date, currency, rate, frequency, fx, name)` | Dollar amounts, or another currency, in naira | Your table, with one column added |
| `ns.deflate(data, value, date, base, measure, cpi, frequency, name)` | Naira amounts in real terms | Your table, with one column added |
| `ns.rebase(data, value, date, base, by, name)` | A series with the base period set to 100 | Your table, with one column added |
| `ns.growth(data, value, date, kind, by, name)` | Percentage growth | Your table, with one column added |
| `ns.state_name(names, errors)` | State names in their official spelling | Names, in the form you gave them |
| `ns.merge_states(left, right, on, left_on, right_on, how, **kwargs)` | Two tables joined by state | Columns of both tables |

`ns.to_usd()`, `ns.to_naira()`, `ns.deflate()`, `ns.rebase()` and `ns.growth()` also take a Series with a
date index, and then return a Series.

## Sources and saved downloads

| Function and options | What it gives | Columns |
|---|---|---|
| `ns.sources(status)` | Every dataset, its publisher and terms | `function`, `dataset`, `publisher`, `url`, `endpoint`, `frequency`, `coverage`, `terms`, `retrieval`, `status` |
| `ns.set_cache_dir(path, max_age_hours)` | Saves downloads on disk, for working offline | The folder in use |
| `ns.cache_info()` | What is saved on disk | `url`, `fetched`, `size_mb`, `age_hours` |
| `ns.clear_cache()` | Deletes the saved downloads | The number of files deleted |

`ns.SOURCES` holds the same details as `ns.sources()`, as a dictionary, and `ns.INDICATORS` holds the
World Bank short names. `ns.__version__` is the version you have. Each table also names its source in
`df.attrs` (see [Getting started](getting-started.md#check-where-the-data-come-from)).

## Teaching datasets

| Function | What it gives |
|---|---|
| `ns.datasets.list_datasets()` | The datasets that come with the package |
| `ns.datasets.load(name)` | One dataset |
| `ns.datasets.info(name)` | Its title, sources and columns, as a dictionary |
| `ns.datasets.describe(name)` | The same, as text to read |

See [Teaching datasets](teaching.md) for what each one contains.

## Errors and warnings

| Name | When you see it |
|---|---|
| `ns.NaijaDataError` | A source could not be reached, or sent something unexpected |
| `ns.StaleCacheWarning` | A source was down, so an older saved download was used |
| `ns.MirrorDataWarning` | NBS was down, so the nightly backup was used. It is a kind of `StaleCacheWarning` |

A wrong option, such as an unknown state or series, raises Python's `ValueError`.

## Old names

These still work, with a warning, and will be removed in 2.0.

| Old | New |
|---|---|
| `ns.indicator(name=...)` | `ns.world_bank(indicator=...)` |
| `ns.list_indicators()` | `ns.world_bank_indicators()` |
| `ns.load()` | `ns.load_table()` |
| `ns.exchange_rates(value=...)` | `rate=` |
| `ns.to_usd(how="yearly")`, `ns.to_naira(how="yearly")` | `frequency="annual"` |
| `ns.deflate(period="year")`, `"quarter"`, `"month"` | `frequency="annual"`, `"quarterly"`, `"monthly"` |
| `ns.jobs(sex=None)`, `ns.population(sex=None)` | `sex="all"` |
